package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.FavoriteDtos;
import com.campusmarket.dto.FavoriteListRow;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.ProductFavorite;
import com.campusmarket.mapper.ProductFavoriteMapper;
import com.campusmarket.mapper.ProductMapper;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class FavoriteServiceTest {

    private ProductFavoriteMapper favoriteMapper;
    private ProductMapper productMapper;
    private ProductCacheService cacheService;
    private FavoriteService favoriteService;

    @BeforeEach
    void setUp() {
        favoriteMapper = mock(ProductFavoriteMapper.class);
        productMapper = mock(ProductMapper.class);
        cacheService = mock(ProductCacheService.class);
        favoriteService = new FavoriteService(favoriteMapper, productMapper, cacheService);
    }

    @Test
    void favoriteCreatesRecordAndEvictsDetailCache() {
        when(productMapper.selectById(3L)).thenReturn(product("ON_SALE"));
        when(favoriteMapper.selectOne(any())).thenReturn(null);
        when(favoriteMapper.insert(any(ProductFavorite.class))).thenReturn(1);
        when(favoriteMapper.selectCount(any())).thenReturn(1L);

        FavoriteDtos.FavoriteState state = favoriteService.favorite(3L, 8L);

        assertTrue(state.favorited());
        assertEquals(1L, state.favoriteCount());
        verify(favoriteMapper).insert(any(ProductFavorite.class));
        verify(cacheService).evictDetail(3L);
    }

    @Test
    void favoriteIsIdempotentForExistingRecord() {
        when(productMapper.selectById(3L)).thenReturn(product("ON_SALE"));
        when(favoriteMapper.selectOne(any())).thenReturn(new ProductFavorite());
        when(favoriteMapper.selectCount(any())).thenReturn(1L);

        FavoriteDtos.FavoriteState state = favoriteService.favorite(3L, 8L);

        assertTrue(state.favorited());
        verify(favoriteMapper, never()).insert(any(ProductFavorite.class));
    }

    @Test
    void unfavoriteAllowsOffShelfProduct() {
        when(productMapper.selectById(3L)).thenReturn(product("OFF_SHELF"));
        when(favoriteMapper.selectCount(any())).thenReturn(0L);

        FavoriteDtos.FavoriteState state = favoriteService.unfavorite(3L, 8L);

        assertFalse(state.favorited());
        verify(favoriteMapper).delete(any());
        verify(cacheService).evictDetail(3L);
    }

    @Test
    void favoritesPageMapsJoinedRows() {
        FavoriteListRow row = new FavoriteListRow();
        row.setId(3L);
        row.setTitle("台灯");
        row.setPrice(new BigDecimal("20.00"));
        row.setItemCondition("GOOD");
        row.setCategoryId(1L);
        row.setCategoryName("生活");
        row.setStatus("ON_SALE");
        row.setCreatedAt(LocalDateTime.now());
        row.setFavoritedAt(LocalDateTime.now());
        Page<FavoriteListRow> page = new Page<>(1, 10);
        page.setRecords(List.of(row));
        page.setTotal(1);
        when(favoriteMapper.selectFavoritePage(any(), eq(8L))).thenReturn(page);

        PageResult<FavoriteDtos.FavoriteItem> result = favoriteService.getFavorites(8L, 1, 10);

        assertEquals(1L, result.total());
        assertEquals("台灯", result.records().get(0).title());
        assertEquals("GOOD", result.records().get(0).condition());
    }

    private Product product(String status) {
        Product product = new Product();
        product.setId(3L);
        product.setUserId(2L);
        product.setTitle("台灯");
        product.setDescription("九成新");
        product.setPrice(new BigDecimal("20.00"));
        product.setCategoryId(1L);
        product.setItemCondition("GOOD");
        product.setStatus(status);
        product.setDeleted(0);
        return product;
    }
}
