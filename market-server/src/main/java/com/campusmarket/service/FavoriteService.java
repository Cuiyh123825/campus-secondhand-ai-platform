package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.FavoriteDtos;
import com.campusmarket.dto.FavoriteListRow;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.ProductFavorite;
import com.campusmarket.mapper.ProductFavoriteMapper;
import com.campusmarket.mapper.ProductMapper;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;

@Service
public class FavoriteService {

    private final ProductFavoriteMapper favoriteMapper;
    private final ProductMapper productMapper;
    private final ProductCacheService cacheService;

    public FavoriteService(ProductFavoriteMapper favoriteMapper, ProductMapper productMapper,
                           ProductCacheService cacheService) {
        this.favoriteMapper = favoriteMapper;
        this.productMapper = productMapper;
        this.cacheService = cacheService;
    }

    public FavoriteDtos.FavoriteState favorite(Long productId, Long userId) {
        requireOnSale(productId);
        ProductFavorite existing = favoriteMapper.selectOne(new LambdaQueryWrapper<ProductFavorite>()
                .eq(ProductFavorite::getProductId, productId)
                .eq(ProductFavorite::getUserId, userId));
        if (existing == null) {
            ProductFavorite favorite = new ProductFavorite();
            favorite.setProductId(productId);
            favorite.setUserId(userId);
            favorite.setCreatedAt(LocalDateTime.now());
            try {
                favoriteMapper.insert(favorite);
            } catch (DuplicateKeyException ignored) {
                // 幂等：并发请求下已经存在收藏记录。
            }
        }
        long count = count(productId);
        cacheService.evictDetail(productId);
        return new FavoriteDtos.FavoriteState(true, count);
    }

    public FavoriteDtos.FavoriteState unfavorite(Long productId, Long userId) {
        requireExistingProduct(productId);
        favoriteMapper.delete(new LambdaQueryWrapper<ProductFavorite>()
                .eq(ProductFavorite::getProductId, productId)
                .eq(ProductFavorite::getUserId, userId));
        long count = count(productId);
        cacheService.evictDetail(productId);
        return new FavoriteDtos.FavoriteState(false, count);
    }

    public PageResult<FavoriteDtos.FavoriteItem> getFavorites(Long userId, int page, int size) {
        if (page < 1 || size < 1 || size > 50) {
            throw BizException.badRequest("分页参数不正确");
        }
        IPage<FavoriteListRow> result = favoriteMapper.selectFavoritePage(new Page<>(page, size), userId);
        List<FavoriteDtos.FavoriteItem> items = result.getRecords().stream()
                .map(row -> new FavoriteDtos.FavoriteItem(
                        row.getId(), row.getTitle(), row.getPrice(), row.getOriginalPrice(),
                        row.getItemCondition(), row.getCoverImage(), row.getCategoryId(),
                        row.getCategoryName(), row.getStatus(), row.getCreatedAt(), row.getFavoritedAt()))
                .toList();
        return new PageResult<>(items, result.getTotal(), page, size);
    }

    private long count(Long productId) {
        Long count = favoriteMapper.selectCount(new LambdaQueryWrapper<ProductFavorite>()
                .eq(ProductFavorite::getProductId, productId));
        return count == null ? 0L : count;
    }

    private void requireOnSale(Long productId) {
        Product product = requireExistingProduct(productId);
        if (!"ON_SALE".equals(product.getStatus())) {
            throw BizException.notFound("商品不存在或已下架");
        }
    }

    private Product requireExistingProduct(Long productId) {
        Product product = productId == null ? null : productMapper.selectById(productId);
        if (product == null) {
            throw BizException.notFound("商品不存在");
        }
        return product;
    }
}
