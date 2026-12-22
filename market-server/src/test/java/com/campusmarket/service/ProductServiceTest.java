package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ProductDtos;
import com.campusmarket.entity.Category;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.CategoryMapper;
import com.campusmarket.mapper.ProductFavoriteMapper;
import com.campusmarket.mapper.ProductMapper;
import com.campusmarket.mapper.UserMapper;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class ProductServiceTest {

    private ProductMapper productMapper;
    private CategoryMapper categoryMapper;
    private UserMapper userMapper;
    private ProductFavoriteMapper favoriteMapper;
    private ProductCacheService cacheService;
    private DfaFilter dfaFilter;
    private ProductService productService;

    @BeforeEach
    void setUp() {
        productMapper = mock(ProductMapper.class);
        categoryMapper = mock(CategoryMapper.class);
        userMapper = mock(UserMapper.class);
        favoriteMapper = mock(ProductFavoriteMapper.class);
        cacheService = mock(ProductCacheService.class);
        dfaFilter = mock(DfaFilter.class);
        productService = new ProductService(productMapper, categoryMapper, userMapper,
                favoriteMapper, cacheService, dfaFilter);
    }

    @Test
    void listPublicReturnsCachedPageWithoutQueryingDatabase() {
        PageResult<ProductDtos.ProductSummary> cached = new PageResult<>(
                List.of(summary(1L, "台灯")), 1L, 1L, 10L);
        when(cacheService.getList(1, 10, null, null, "latest"))
                .thenReturn(new ProductCacheService.Snapshot<>(cached, 0L));

        PageResult<ProductDtos.ProductSummary> result =
                productService.listPublic(1, 10, null, null, null);

        assertEquals(cached, result);
        verifyNoInteractions(productMapper, categoryMapper, userMapper, favoriteMapper);
    }

    @Test
    void listPublicRejectsInvalidPageAndSort() {
        BizException page = assertThrows(BizException.class,
                () -> productService.listPublic(0, 10, null, null, null));
        BizException sort = assertThrows(BizException.class,
                () -> productService.listPublic(1, 10, null, null, "hot"));
        assertEquals(40000, page.getCode());
        assertEquals(40000, sort.getCode());
        verifyNoInteractions(cacheService, productMapper);
    }

    @Test
    void publicDetailBuildsSellerAndFavoriteCountThenCaches() {
        Product product = product(7L, 2L, 1L, "ON_SALE");
        when(cacheService.getDetail(7L)).thenReturn(new ProductCacheService.Snapshot<>(null, 0L));
        when(productMapper.selectById(7L)).thenReturn(product);
        when(categoryMapper.selectById(1L)).thenReturn(category(1L, "出行"));
        when(userMapper.selectById(2L)).thenReturn(user(2L, "卖家"));
        when(favoriteMapper.selectCount(any())).thenReturn(3L);

        ProductDtos.ProductDetail detail = productService.getPublicDetail(7L);

        assertEquals("卖家", detail.sellerNickname());
        assertEquals("出行", detail.categoryName());
        assertEquals(3L, detail.favoriteCount());
        verify(cacheService).putDetail(7L, 0L, detail);
    }

    @Test
    void publicDetailHidesOffShelfProduct() {
        when(cacheService.getDetail(7L)).thenReturn(new ProductCacheService.Snapshot<>(null, 0L));
        when(productMapper.selectById(7L)).thenReturn(product(7L, 2L, 1L, "OFF_SHELF"));

        BizException exception = assertThrows(BizException.class,
                () -> productService.getPublicDetail(7L));

        assertEquals(40401, exception.getCode());
        verify(cacheService, never()).putDetail(any(), anyLong(), any());
    }

    @Test
    void createRejectsSensitiveTitleBeforeInsert() {
        when(dfaFilter.contains("bad title")).thenReturn(true);
        ProductDtos.ProductCreateRequest request = new ProductDtos.ProductCreateRequest(
                "bad title", "description", new BigDecimal("10.00"), null, 1L, "GOOD", null);

        BizException exception = assertThrows(BizException.class,
                () -> productService.create(request, 2L));

        assertEquals(40001, exception.getCode());
        verify(productMapper, never()).insert(any(Product.class));
    }

    @Test
    void updateRejectsNonOwner() {
        when(productMapper.selectById(5L)).thenReturn(product(5L, 2L, 1L, "ON_SALE"));
        ProductDtos.ProductUpdateRequest request = new ProductDtos.ProductUpdateRequest(
                "title", "description", new BigDecimal("10.00"), null, 1L, "GOOD", null);

        BizException exception = assertThrows(BizException.class,
                () -> productService.update(5L, request, 3L));

        assertEquals(40300, exception.getCode());
        verify(productMapper, never()).update(any(), any());
    }

    @Test
    void deleteEvictsDetailAndListCaches() {
        when(productMapper.selectById(5L)).thenReturn(product(5L, 2L, 1L, "ON_SALE"));
        when(productMapper.delete(any(Wrapper.class))).thenReturn(1);

        productService.delete(5L, 2L);

        verify(productMapper).delete(any());
        verify(cacheService).evictDetail(5L);
        verify(cacheService).evictList();
    }

    private Product product(Long id, Long userId, Long categoryId, String status) {
        Product product = new Product();
        product.setId(id);
        product.setUserId(userId);
        product.setTitle("二手台灯");
        product.setDescription("九成新");
        product.setPrice(new BigDecimal("30.00"));
        product.setOriginalPrice(new BigDecimal("80.00"));
        product.setCategoryId(categoryId);
        product.setItemCondition("GOOD");
        product.setStatus(status);
        product.setDeleted(0);
        product.setCreatedAt(LocalDateTime.now());
        product.setUpdatedAt(LocalDateTime.now());
        return product;
    }

    private ProductDtos.ProductSummary summary(Long id, String title) {
        return new ProductDtos.ProductSummary(id, title, new BigDecimal("30.00"), null,
                "GOOD", null, 1L, "生活", "ON_SALE", LocalDateTime.now());
    }

    private Category category(Long id, String name) {
        Category category = new Category();
        category.setId(id);
        category.setName(name);
        category.setSort(1);
        return category;
    }

    private User user(Long id, String nickname) {
        User user = new User();
        user.setId(id);
        user.setNickname(nickname);
        user.setUsername("seller");
        user.setRole("USER");
        return user;
    }
}
