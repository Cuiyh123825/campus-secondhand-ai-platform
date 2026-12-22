package com.campusmarket.service;

import com.campusmarket.common.BizException;
import java.time.Duration;
import java.util.Collections;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Service;

@Service
public class RateLimitService {

    private static final Logger log = LoggerFactory.getLogger(RateLimitService.class);
    private static final DefaultRedisScript<Long> INCR_WITH_TTL = new DefaultRedisScript<>(
            "local current = redis.call('INCR', KEYS[1]); "
                    + "if current == 1 then redis.call('PEXPIRE', KEYS[1], ARGV[1]); end; "
                    + "return current;",
            Long.class);

    private final StringRedisTemplate redisTemplate;
    private final boolean enabled;
    private final Map<String, LocalWindow> localWindows = new ConcurrentHashMap<>();

    public RateLimitService(StringRedisTemplate redisTemplate,
                            @Value("${market.rate-limit.enabled:true}") boolean enabled) {
        this.redisTemplate = redisTemplate;
        this.enabled = enabled;
    }

    public void check(String key, int limit, Duration window) {
        if (!enabled) {
            return;
        }
        long retryAfter = allow(key, limit, window);
        if (retryAfter > 0) {
            throw BizException.tooManyRequests("操作过于频繁，请稍后再试");
        }
    }

    /**
     * Returns the next retry delay in seconds when rejected, or -1 when allowed.
     */
    public long allow(String key, int limit, Duration window) {
        if (!enabled) {
            return -1L;
        }
        if (key == null || key.isBlank() || limit < 1 || window == null || window.isNegative()
                || window.isZero()) {
            throw new IllegalArgumentException("rate limit arguments must be positive");
        }
        try {
            Long count = redisTemplate.execute(INCR_WITH_TTL, Collections.singletonList(key),
                    String.valueOf(window.toMillis()));
            if (count != null) {
                if (count <= limit) {
                    return -1L;
                }
                Long ttl = redisTemplate.getExpire(key);
                return ttl == null || ttl <= 0 ? Math.max(1L, window.toSeconds()) : ttl;
            }
        } catch (RuntimeException ex) {
            log.warn("Redis rate limit failed for key {}, using local fallback", key, ex);
        }
        return localAllow(key, limit, window);
    }

    private long localAllow(String key, int limit, Duration window) {
        long now = System.currentTimeMillis();
        LocalWindow current = localWindows.compute(key, (ignored, previous) -> {
            if (previous == null || now >= previous.resetAt()) {
                return new LocalWindow(1L, now + window.toMillis());
            }
            return new LocalWindow(previous.count() + 1L, previous.resetAt());
        });
        if (current.count() > limit) {
            long remaining = current.resetAt() - now;
            return Math.max(1L, (remaining + 999L) / 1000L);
        }
        if (localWindows.size() > 10_000) {
            localWindows.entrySet().removeIf(entry -> entry.getValue().resetAt() <= now);
        }
        return -1L;
    }

    private record LocalWindow(long count, long resetAt) {
    }
}
