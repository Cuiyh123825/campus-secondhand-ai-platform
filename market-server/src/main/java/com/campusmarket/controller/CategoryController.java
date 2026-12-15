package com.campusmarket.controller;

import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.ProductDtos;
import com.campusmarket.service.CategoryService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "分类")
@RestController
@RequestMapping("/api/categories")
public class CategoryController {

    private final CategoryService categoryService;

    public CategoryController(CategoryService categoryService) {
        this.categoryService = categoryService;
    }

    @PublicEndpoint
    @Operation(summary = "分类列表")
    @GetMapping
    public Result<List<ProductDtos.CategoryVO>> list() {
        return Result.ok(categoryService.list());
    }
}
