package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.ProductDtos;
import com.campusmarket.service.ProductService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "商品")
@RestController
@RequestMapping("/api/products")
public class ProductController {

    private final ProductService productService;

    public ProductController(ProductService productService) {
        this.productService = productService;
    }

    @PublicEndpoint
    @Operation(summary = "公开商品列表")
    @GetMapping
    public Result<PageResult<ProductDtos.ProductSummary>> list(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) Long categoryId,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String sort) {
        return Result.ok(productService.listPublic(page, size, categoryId, keyword, sort));
    }

    @PublicEndpoint
    @Operation(summary = "公开商品详情")
    @GetMapping("/{id}")
    public Result<ProductDtos.ProductDetail> detail(@PathVariable Long id) {
        return Result.ok(productService.getPublicDetail(id));
    }

    @Operation(summary = "我的发布")
    @GetMapping("/mine")
    public Result<PageResult<ProductDtos.ProductSummary>> mine(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status) {
        Long userId = AuthContext.requireUser().userId();
        return Result.ok(productService.getMyProducts(userId, page, size, status));
    }

    @Operation(summary = "发布商品")
    @PostMapping
    public Result<ProductDtos.ProductDetail> create(
            @Valid @RequestBody ProductDtos.ProductCreateRequest request) {
        return Result.ok(productService.create(request, AuthContext.requireUser().userId()));
    }

    @Operation(summary = "修改商品")
    @PutMapping("/{id}")
    public Result<ProductDtos.ProductDetail> update(@PathVariable Long id,
                                                    @Valid @RequestBody ProductDtos.ProductUpdateRequest request) {
        return Result.ok(productService.update(id, request, AuthContext.requireUser().userId()));
    }

    @Operation(summary = "商品上下架")
    @PatchMapping("/{id}/status")
    public Result<ProductDtos.ProductDetail> changeStatus(
            @PathVariable Long id,
            @Valid @RequestBody ProductDtos.ProductStatusRequest request) {
        return Result.ok(productService.changeStatus(id, request.status(),
                AuthContext.requireUser().userId()));
    }

    @Operation(summary = "删除商品")
    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        productService.delete(id, AuthContext.requireUser().userId());
        return Result.ok(null);
    }
}
