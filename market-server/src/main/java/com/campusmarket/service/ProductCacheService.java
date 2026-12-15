package com.campusmarket.service;

import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ProductDtos;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.HexFormat;
import java.util.concurrent.ThreadLocalRandom;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.stereotype.Service;

@Service
public class ProductCacheService {

    private static final Logger log = LoggerFactory.getLogger(ProductCacheService.class);
    static final String DETAIL_KEY_PREFIX = "market:product:detail:";
    static final String LIST_VERSION_KEY = "market:product:list:version";
    static final String LIST_KEY_PREFIX = "market:product:list:v";

    private final StringRedisTemplate redisTemplate;
    private final ObjectMapper objectMapper;
    private final boolean enabled;

    public ProductCacheService(StringRedisTemplate redisTemplate, ObjectMapper objectMapper,
                               @Value("${market.cache.enabled:true}") boolean enabled) {
        this.redisTemplate = redisTemplate;
        this.objectMapper = objectMapper;
        this.enabled = enabled;
    }

    public ProductDtos.ProductDetail getDetail(Long id) {
        if (!enabled || id == null) {
            return null;
        }
        String key = detailKey(id);
        try {
            String json = redisTemplate.opsForValue().get(key);
            if (json == null) {
                return null;
            }
            return objectMapper.readValue(json, ProductDtos.ProductDetail.class);
        } catch (Exception ex) {
            log.warn("Redis read failed for {}", key, ex);
            return null;
        }
    }

    public void putDetail(ProductDtos.ProductDetail detail) {
        if (!enabled || detail == null || detail.id() == null) {
            return;
        }
        String key = detailKey(detail.id());
        try {
            String json = objectMapper.writeValueAsString(detail);
            Duration ttl = Duration.ofSeconds(600 + ThreadLocalRandom.current().nextInt(121));
            redisTemplate.opsForValue().set(key, json, ttl);
        } catch (Exception ex) {
            log.warn("Redis write failed for {}", key, ex);
        }
    }

    public void evictDetail(Long id) {
        if (!enabled || id == null) {
            return;
        }
        try {
            redisTemplate.delete(detailKey(id));
        } catch (Exception ex) {
            log.warn("Redis delete failed for product {}", id, ex);
        }
    }

    public PageResult<ProductDtos.ProductSummary> getList(int page, int size, Long categoryId,
                                                          String keyword, String sort) {
        if (!enabled) {
            return null;
        }
        try {
            long version = listVersion();
            String key = listKey(version, page, size, categoryId, keyword, sort);
            String json = redisTemplate.opsForValue().get(key);
            if (json == null) {
                return null;
            }
            return objectMapper.readValue(json, new TypeReference<PageResult<ProductDtos.ProductSummary>>() {
            });
        } catch (Exception ex) {
            log.warn("Redis list read failed", ex);
            return null;
        }
    }

    public void putList(int page, int size, Long categoryId, String keyword, String sort,
                        PageResult<ProductDtos.ProductSummary> result) {
        if (!enabled || result == null) {
            return;
        }
        try {
            long version = listVersion();
            String key = listKey(version, page, size, categoryId, keyword, sort);
            String json = objectMapper.writeValueAsString(result);
            Duration ttl = Duration.ofSeconds(300 + ThreadLocalRandom.current().nextInt(61));
            redisTemplate.opsForValue().set(key, json, ttl);
        } catch (Exception ex) {
            log.warn("Redis list write failed", ex);
        }
    }

    public void evictList() {
        if (!enabled) {
            return;
        }
        try {
            redisTemplate.opsForValue().increment(LIST_VERSION_KEY);
        } catch (Exception ex) {
            log.warn("Redis list version bump failed", ex);
        }
    }

    private long listVersion() {
        ValueOperations<String, String> ops = redisTemplate.opsForValue();
        String version = ops.get(LIST_VERSION_KEY);
        if (version == null || version.isBlank()) {
            return 0L;
        }
        try {
            return Long.parseLong(version);
        } catch (NumberFormatException ex) {
            log.warn("Invalid list cache version '{}', treating as 0", version);
            return 0L;
        }
    }

    private String detailKey(Long id) {
        return DETAIL_KEY_PREFIX + id;
    }

    private String listKey(long version, int page, int size, Long categoryId, String keyword, String sort) {
        String raw = page + "|" + size + "|" + (categoryId == null ? "" : categoryId)
                + "|" + (keyword == null ? "" : keyword) + "|" + (sort == null ? "" : sort);
        return LIST_KEY_PREFIX + version + ":" + sha256(raw);
    }

    private String sha256(String value) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            throw new IllegalStateException("SHA-256 is unavailable", ex);
        }
    }
}
