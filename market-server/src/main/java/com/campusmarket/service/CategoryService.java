package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campusmarket.dto.ProductDtos;
import com.campusmarket.entity.Category;
import com.campusmarket.mapper.CategoryMapper;
import java.util.List;
import org.springframework.stereotype.Service;

@Service
public class CategoryService {

    private final CategoryMapper categoryMapper;

    public CategoryService(CategoryMapper categoryMapper) {
        this.categoryMapper = categoryMapper;
    }

    public List<ProductDtos.CategoryVO> list() {
        return categoryMapper.selectList(new LambdaQueryWrapper<Category>()
                        .orderByAsc(Category::getSort).orderByAsc(Category::getId))
                .stream()
                .map(category -> new ProductDtos.CategoryVO(category.getId(), category.getName(),
                        category.getSort()))
                .toList();
    }
}
