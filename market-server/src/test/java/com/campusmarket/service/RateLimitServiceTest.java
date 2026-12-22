package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.campusmarket.common.BizException;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.core.StringRedisTemplate;

class RateLimitServiceTest {

    @Test
    void fallsBackToLocalWindowWhenRedisIsUnavailable() {
        RedisConnectionFactory factory = mock(RedisConnectionFactory.class);
        when(factory.getConnection()).thenThrow(new IllegalStateException("redis down"));
        RateLimitService service = new RateLimitService(new StringRedisTemplate(factory), true);

        assertTrue(service.allow("ratelimit:test", 1, Duration.ofMinutes(1)) < 0);
        assertTrue(service.allow("ratelimit:test", 1, Duration.ofMinutes(1)) > 0);

        BizException error = assertThrows(BizException.class,
                () -> service.check("ratelimit:test", 1, Duration.ofSeconds(30)));
        assertEquals(42900, error.getCode());
    }

    @Test
    void disabledLimitNeverBlocks() {
        RateLimitService service = new RateLimitService(mock(StringRedisTemplate.class), false);
        assertDoesNotThrow(() -> {
            for (int i = 0; i < 10; i++) {
                service.check("ratelimit:test", 1, Duration.ofMinutes(1));
            }
        });
    }
}
