package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ProductDtos;
import com.campusmarket.entity.Category;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.ProductFavorite;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.CategoryMapper;
import com.campusmarket.mapper.ProductFavoriteMapper;
import com.campusmarket.mapper.ProductMapper;
import com.campusmarket.mapper.UserMapper;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;

@Service
public class ProductService {

    private static final Set<String> CONDITIONS = Set.of("NEW", "LIKE_NEW", "GOOD", "FAIR");
    private static final Set<String> STATUSES = Set.of("ON_SALE", "OFF_SHELF");
    private static final Set<String> ALL_STATUSES = Set.of("ON_SALE", "OFF_SHELF", "RESERVED", "SOLD");
    private static final Set<String> SORTS = Set.of("latest", "price_asc", "price_desc");

    private final ProductMapper productMapper;
    private final CategoryMapper categoryMapper;
    private final UserMapper userMapper;
    private final ProductFavoriteMapper favoriteMapper;
    private final ProductCacheService cacheService;
    private final DfaFilter dfaFilter;

    public ProductService(ProductMapper productMapper, CategoryMapper categoryMapper,
                          UserMapper userMapper, ProductFavoriteMapper favoriteMapper,
                          ProductCacheService cacheService, DfaFilter dfaFilter) {
        this.productMapper = productMapper;
        this.categoryMapper = categoryMapper;
        this.userMapper = userMapper;
        this.favoriteMapper = favoriteMapper;
        this.cacheService = cacheService;
        this.dfaFilter = dfaFilter;
    }

    public PageResult<ProductDtos.ProductSummary> listPublic(int page, int size, Long categoryId,
                                                               String keyword, String sort) {
        validatePage(page, size);
        String normalizedSort = normalizeSort(sort);
        String normalizedKeyword = normalizeKeyword(keyword);
        if (categoryId != null && categoryId <= 0) {
            throw BizException.badRequest("分类参数不正确");
        }
        ProductCacheService.Snapshot<PageResult<ProductDtos.ProductSummary>> snapshot =
                cacheService.getList(page, size, categoryId, normalizedKeyword, normalizedSort);
        if (snapshot.value() != null) {
            return snapshot.value();
        }
        LambdaQueryWrapper<Product> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(Product::getStatus, "ON_SALE");
        if (categoryId != null) {
            wrapper.eq(Product::getCategoryId, categoryId);
        }
        if (normalizedKeyword != null) {
            wrapper.and(w -> w.like(Product::getTitle, normalizedKeyword)
                    .or().like(Product::getDescription, normalizedKeyword));
        }
        switch (normalizedSort) {
            case "price_asc" -> wrapper.orderByAsc(Product::getPrice)
                    .orderByDesc(Product::getCreatedAt).orderByDesc(Product::getId);
            case "price_desc" -> wrapper.orderByDesc(Product::getPrice)
                    .orderByDesc(Product::getCreatedAt).orderByDesc(Product::getId);
            default -> wrapper.orderByDesc(Product::getCreatedAt).orderByDesc(Product::getId);
        }
        Page<Product> pageRequest = new Page<>(page, size);
        IPage<Product> result = productMapper.selectPage(pageRequest, wrapper);
        PageResult<ProductDtos.ProductSummary> pageResult = new PageResult<>(
                toSummaries(result.getRecords()), result.getTotal(), page, size);
        cacheService.putList(snapshot.version(), page, size, categoryId, normalizedKeyword,
                normalizedSort, pageResult);
        return pageResult;
    }

    public ProductDtos.ProductDetail getPublicDetail(Long id) {
        ProductCacheService.Snapshot<ProductDtos.ProductDetail> snapshot = cacheService.getDetail(id);
        if (snapshot.value() != null && "ON_SALE".equals(snapshot.value().status())) {
            return snapshot.value();
        }
        Product product = requireOnSale(id);
        ProductDtos.ProductDetail detail = buildDetail(product);
        cacheService.putDetail(id, snapshot.version(), detail);
        return detail;
    }

    public PageResult<ProductDtos.ProductSummary> getMyProducts(Long userId, int page, int size, String status) {
        validatePage(page, size);
        if (status != null && !status.isBlank() && !ALL_STATUSES.contains(status)) {
            throw BizException.badRequest("状态取值不正确");
        }
        LambdaQueryWrapper<Product> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(Product::getUserId, userId);
        if (status != null && !status.isBlank()) {
            wrapper.eq(Product::getStatus, status);
        }
        wrapper.orderByDesc(Product::getCreatedAt).orderByDesc(Product::getId);
        IPage<Product> result = productMapper.selectPage(new Page<>(page, size), wrapper);
        return new PageResult<>(toSummaries(result.getRecords()), result.getTotal(), page, size);
    }

    public ProductDtos.ProductDetail create(ProductDtos.ProductCreateRequest request, Long userId) {
        ProductInput input = normalizeInput(request.title(), request.description(), request.price(),
                request.originalPrice(), request.categoryId(), request.condition(), request.coverImage());
        Product product = new Product();
        product.setUserId(userId);
        product.setTitle(input.title());
        product.setDescription(input.description());
        product.setPrice(input.price());
        product.setOriginalPrice(input.originalPrice());
        product.setCategoryId(input.categoryId());
        product.setItemCondition(input.condition());
        product.setCoverImage(input.coverImage());
        product.setStatus("ON_SALE");
        product.setDeleted(0);
        LocalDateTime now = LocalDateTime.now();
        product.setCreatedAt(now);
        product.setUpdatedAt(now);
        productMapper.insert(product);
        cacheService.evictList();
        return buildDetail(product);
    }

    public ProductDtos.ProductDetail update(Long id, ProductDtos.ProductUpdateRequest request, Long userId) {
        Product product = requireOwner(id, userId);
        requireMutable(product);
        ProductInput input = normalizeInput(request.title(), request.description(), request.price(),
                request.originalPrice(), request.categoryId(), request.condition(), request.coverImage());
        LocalDateTime now = LocalDateTime.now();
        LambdaUpdateWrapper<Product> wrapper = new LambdaUpdateWrapper<>();
        wrapper.eq(Product::getId, id)
                .eq(Product::getUserId, userId)
                .in(Product::getStatus, STATUSES)
                .set(Product::getTitle, input.title())
                .set(Product::getDescription, input.description())
                .set(Product::getPrice, input.price())
                .set(Product::getOriginalPrice, input.originalPrice())
                .set(Product::getCategoryId, input.categoryId())
                .set(Product::getItemCondition, input.condition())
                .set(Product::getCoverImage, input.coverImage())
                .set(Product::getUpdatedAt, now);
        if (productMapper.update(null, wrapper) == 0) {
            throw BizException.conflict("商品状态已变化，请刷新后重试");
        }
        product.setTitle(input.title());
        product.setDescription(input.description());
        product.setPrice(input.price());
        product.setOriginalPrice(input.originalPrice());
        product.setCategoryId(input.categoryId());
        product.setItemCondition(input.condition());
        product.setCoverImage(input.coverImage());
        product.setUpdatedAt(now);
        cacheService.evictDetail(id);
        cacheService.evictList();
        return buildDetail(product);
    }

    public ProductDtos.ProductDetail changeStatus(Long id, String status, Long userId) {
        if (status == null || !STATUSES.contains(status)) {
            throw BizException.badRequest("状态取值不正确");
        }
        Product product = requireOwner(id, userId);
        requireMutable(product);
        LocalDateTime now = LocalDateTime.now();
        LambdaUpdateWrapper<Product> wrapper = new LambdaUpdateWrapper<>();
        wrapper.eq(Product::getId, id)
                .eq(Product::getUserId, userId)
                .in(Product::getStatus, STATUSES)
                .set(Product::getStatus, status)
                .set(Product::getUpdatedAt, now);
        if (productMapper.update(null, wrapper) == 0) {
            throw BizException.conflict("商品状态已变化，请刷新后重试");
        }
        product.setStatus(status);
        product.setUpdatedAt(now);
        cacheService.evictDetail(id);
        cacheService.evictList();
        return buildDetail(product);
    }

    public void delete(Long id, Long userId) {
        Product product = requireOwner(id, userId);
        requireMutable(product);
        LambdaQueryWrapper<Product> wrapper = new LambdaQueryWrapper<Product>()
                .eq(Product::getId, id)
                .eq(Product::getUserId, userId)
                .in(Product::getStatus, STATUSES);
        if (productMapper.delete(wrapper) == 0) {
            throw BizException.conflict("商品状态已变化，请刷新后重试");
        }
        cacheService.evictDetail(id);
        cacheService.evictList();
    }

    private void requireMutable(Product product) {
        if ("RESERVED".equals(product.getStatus()) || "SOLD".equals(product.getStatus())) {
            throw BizException.conflict("商品已被预定或已售出，不能编辑、改状态或删除");
        }
    }

    private Product requireOnSale(Long id) {
        if (id == null) {
            throw BizException.notFound("商品不存在");
        }
        Product product = productMapper.selectById(id);
        if (product == null || !"ON_SALE".equals(product.getStatus())) {
            throw BizException.notFound("商品不存在或已下架");
        }
        return product;
    }

    private Product requireOwner(Long id, Long userId) {
        Product product = id == null ? null : productMapper.selectById(id);
        if (product == null) {
            throw BizException.notFound("商品不存在");
        }
        if (!product.getUserId().equals(userId)) {
            throw BizException.forbidden("只能操作自己发布的商品");
        }
        return product;
    }

    private ProductInput normalizeInput(String title, String description, BigDecimal price,
                                        BigDecimal originalPrice, Long categoryId, String condition,
                                        String coverImage) {
        if (title == null || title.trim().isEmpty() || title.trim().length() > 100) {
            throw BizException.badRequest("标题长度应为1-100");
        }
        if (description == null || description.trim().isEmpty() || description.trim().length() > 5000) {
            throw BizException.badRequest("描述长度应为1-5000");
        }
        if (price == null || price.compareTo(new BigDecimal("0.01")) < 0) {
            throw BizException.badRequest("价格必须大于等于0.01");
        }
        if (originalPrice != null && originalPrice.compareTo(price) < 0) {
            throw BizException.badRequest("原价不能低于现价");
        }
        if (categoryId == null || categoryId <= 0) {
            throw BizException.badRequest("分类不能为空");
        }
        if (condition == null || !CONDITIONS.contains(condition)) {
            throw BizException.badRequest("成色取值不正确");
        }
        String normalizedCover = coverImage == null || coverImage.trim().isEmpty() ? null : coverImage.trim();
        if (normalizedCover != null && normalizedCover.length() > 500) {
            throw BizException.badRequest("封面地址不能超过500个字符");
        }
        String normalizedTitle = title.trim();
        String normalizedDescription = description.trim();
        if (dfaFilter.contains(normalizedTitle) || dfaFilter.contains(normalizedDescription)) {
            throw BizException.sensitive("内容包含敏感词");
        }
        if (categoryMapper.selectById(categoryId) == null) {
            throw BizException.badRequest("分类不存在");
        }
        return new ProductInput(normalizedTitle, normalizedDescription, price, originalPrice,
                categoryId, condition, normalizedCover);
    }

    private ProductDtos.ProductDetail buildDetail(Product product) {
        Category category = categoryMapper.selectById(product.getCategoryId());
        User seller = userMapper.selectById(product.getUserId());
        Long favoriteCount = favoriteMapper.selectCount(new LambdaQueryWrapper<ProductFavorite>()
                .eq(ProductFavorite::getProductId, product.getId()));
        return new ProductDtos.ProductDetail(
                product.getId(), product.getTitle(), product.getDescription(), product.getPrice(),
                product.getOriginalPrice(), product.getItemCondition(), product.getCoverImage(),
                product.getCategoryId(), category == null ? null : category.getName(),
                product.getStatus(), product.getCreatedAt(), product.getUpdatedAt(),
                product.getUserId(), seller == null ? null : seller.getNickname(),
                favoriteCount == null ? 0L : favoriteCount);
    }

    private List<ProductDtos.ProductSummary> toSummaries(List<Product> products) {
        if (products == null || products.isEmpty()) {
            return List.of();
        }
        Set<Long> categoryIds = products.stream().map(Product::getCategoryId)
                .filter(id -> id != null).collect(Collectors.toSet());
        Map<Long, String> categoryNames = categoryIds.isEmpty() ? Map.of()
                : categoryMapper.selectBatchIds(categoryIds).stream()
                .collect(Collectors.toMap(Category::getId, Category::getName));
        return products.stream().map(product -> new ProductDtos.ProductSummary(
                product.getId(), product.getTitle(), product.getPrice(), product.getOriginalPrice(),
                product.getItemCondition(), product.getCoverImage(), product.getCategoryId(),
                categoryNames.get(product.getCategoryId()), product.getStatus(),
                product.getCreatedAt())).toList();
    }

    private void validatePage(int page, int size) {
        if (page < 1 || size < 1 || size > 50) {
            throw BizException.badRequest("分页参数不正确");
        }
    }

    private String normalizeSort(String sort) {
        if (sort == null || sort.isBlank()) {
            return "latest";
        }
        if (!SORTS.contains(sort)) {
            throw BizException.badRequest("排序参数不正确");
        }
        return sort;
    }

    private String normalizeKeyword(String keyword) {
        if (keyword == null || keyword.isBlank()) {
            return null;
        }
        String value = keyword.trim();
        if (value.length() > 50) {
            throw BizException.badRequest("关键词不能超过50个字符");
        }
        return value;
    }

    private record ProductInput(String title, String description, BigDecimal price,
                                BigDecimal originalPrice, Long categoryId, String condition,
                                String coverImage) {
    }
}
