package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ProductDtos;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

class ProductCacheServiceTest {

    private static final String VERSION_KEY = "market:product:list:version";

    private StringRedisTemplate redisTemplate;
    private ValueOperations<String, String> valueOps;
    private ObjectMapper objectMapper;
    private ProductCacheService cacheService;

    @BeforeEach
    void setUp() throws Exception {
        redisTemplate = mock(StringRedisTemplate.class);
        valueOps = mock(ValueOperations.class);
        when(redisTemplate.opsForValue()).thenReturn(valueOps);
        objectMapper = new ObjectMapper().findAndRegisterModules();
        cacheService = new ProductCacheService(redisTemplate, objectMapper, true);
    }

    @Test
    void detailRoundTripAndEviction() throws Exception {
        ProductDtos.ProductDetail detail = new ProductDtos.ProductDetail(
                7L, "自行车", "九成新", new BigDecimal("300.00"), new BigDecimal("800.00"),
                "LIKE_NEW", null, 1L, "出行", "ON_SALE",
                LocalDateTime.now(), LocalDateTime.now(), 2L, "卖家", 3L);
        when(valueOps.get("market:product:detail:7"))
                .thenReturn(objectMapper.writeValueAsString(detail));

        assertEquals(detail, cacheService.getDetail(7L));

        cacheService.putDetail(detail);
        verify(valueOps).set(eq("market:product:detail:7"), anyString(), any(Duration.class));
        cacheService.evictDetail(7L);
        verify(redisTemplate).delete("market:product:detail:7");
    }

    @Test
    void malformedDetailIsTreatedAsMiss() {
        when(valueOps.get("market:product:detail:9")).thenReturn("{broken");

        assertNull(cacheService.getDetail(9L));
    }

    @Test
    void listUsesVersionedKeyAndStoresSerializedPage() throws Exception {
        ProductDtos.ProductSummary summary = new ProductDtos.ProductSummary(
                1L, "台灯", new BigDecimal("20.00"), null, "GOOD", null,
                1L, "生活", "ON_SALE", LocalDateTime.now());
        PageResult<ProductDtos.ProductSummary> pageResult =
                new PageResult<>(List.of(summary), 1L, 1L, 10L);
        String json = objectMapper.writeValueAsString(pageResult);
        when(valueOps.get(VERSION_KEY)).thenReturn("3");
        when(valueOps.get(argThat(key -> key instanceof String s && s.startsWith("market:product:list:v3:"))))
                .thenReturn(json);

        PageResult<ProductDtos.ProductSummary> result =
                cacheService.getList(1, 10, null, null, "latest");

        assertEquals(pageResult, result);

        cacheService.putList(1, 10, null, null, "latest", pageResult);
        ArgumentCaptor<String> keyCaptor = ArgumentCaptor.forClass(String.class);
        verify(valueOps).set(keyCaptor.capture(), eq(json), any(Duration.class));
        assertTrue(keyCaptor.getValue().startsWith("market:product:list:v3:"));
    }

    @Test
    void listEvictionBumpsVersion() {
        cacheService.evictList();
        verify(valueOps).increment(VERSION_KEY);
    }

    @Test
    void disabledCacheNeverTouchesRedis() {
        ProductCacheService disabled = new ProductCacheService(redisTemplate, objectMapper, false);

        assertNull(disabled.getDetail(1L));
        assertNull(disabled.getList(1, 10, null, null, "latest"));
        disabled.putDetail(new ProductDtos.ProductDetail(1L, "t", "d", BigDecimal.ONE, null,
                "GOOD", null, 1L, "c", "ON_SALE", LocalDateTime.now(), LocalDateTime.now(),
                1L, "n", 0L));
        disabled.evictDetail(1L);
        disabled.evictList();

        verifyNoInteractions(redisTemplate);
    }
}
