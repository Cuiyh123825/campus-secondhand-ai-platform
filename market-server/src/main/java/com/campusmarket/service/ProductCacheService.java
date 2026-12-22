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
    static final String DETAIL_VERSION_KEY_PREFIX = "market:product:detail:version:";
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

    public record Snapshot<T>(T value, long version) {
    }

    public Snapshot<ProductDtos.ProductDetail> getDetail(Long id) {
        if (!enabled || id == null) {
            return new Snapshot<>(null, -1L);
        }
        try {
            long version = version(detailVersionKey(id));
            String key = detailKey(version, id);
            String json = redisTemplate.opsForValue().get(key);
            if (json == null) {
                return new Snapshot<>(null, version);
            }
            return new Snapshot<>(objectMapper.readValue(json, ProductDtos.ProductDetail.class), version);
        } catch (Exception ex) {
            log.warn("Redis detail read failed for product {}", id, ex);
            return new Snapshot<>(null, -1L);
        }
    }

    public void putDetail(Long id, long expectedVersion, ProductDtos.ProductDetail detail) {
        if (!enabled || id == null || detail == null || expectedVersion < 0) {
            return;
        }
        try {
            if (version(detailVersionKey(id)) != expectedVersion) {
                return;
            }
            String key = detailKey(expectedVersion, id);
            String json = objectMapper.writeValueAsString(detail);
            Duration ttl = Duration.ofSeconds(600 + ThreadLocalRandom.current().nextInt(121));
            redisTemplate.opsForValue().set(key, json, ttl);
        } catch (Exception ex) {
            log.warn("Redis detail write failed for product {}", id, ex);
        }
    }

    public void evictDetail(Long id) {
        if (!enabled || id == null) {
            return;
        }
        try {
            redisTemplate.opsForValue().increment(detailVersionKey(id));
        } catch (Exception ex) {
            log.warn("Redis detail version bump failed for product {}", id, ex);
        }
    }

    public Snapshot<PageResult<ProductDtos.ProductSummary>> getList(int page, int size, Long categoryId,
                                                                     String keyword, String sort) {
        if (!enabled) {
            return new Snapshot<>(null, -1L);
        }
        try {
            long version = version(LIST_VERSION_KEY);
            String key = listKey(version, page, size, categoryId, keyword, sort);
            String json = redisTemplate.opsForValue().get(key);
            if (json == null) {
                return new Snapshot<>(null, version);
            }
            return new Snapshot<>(objectMapper.readValue(json,
                    new TypeReference<PageResult<ProductDtos.ProductSummary>>() {
                    }), version);
        } catch (Exception ex) {
            log.warn("Redis list read failed", ex);
            return new Snapshot<>(null, -1L);
        }
    }

    public void putList(long expectedVersion, int page, int size, Long categoryId, String keyword,
                        String sort, PageResult<ProductDtos.ProductSummary> result) {
        if (!enabled || result == null || expectedVersion < 0) {
            return;
        }
        try {
            if (version(LIST_VERSION_KEY) != expectedVersion) {
                return;
            }
            String key = listKey(expectedVersion, page, size, categoryId, keyword, sort);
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

    private long version(String key) {
        ValueOperations<String, String> ops = redisTemplate.opsForValue();
        String value = ops.get(key);
        if (value == null || value.isBlank()) {
            return 0L;
        }
        try {
            return Long.parseLong(value);
        } catch (NumberFormatException ex) {
            log.warn("Invalid cache version '{}' at {}, treating as 0", value, key);
            return 0L;
        }
    }

    private String detailVersionKey(Long id) {
        return DETAIL_VERSION_KEY_PREFIX + id;
    }

    private String detailKey(long version, Long id) {
        return DETAIL_KEY_PREFIX + id + ":v" + version;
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
