package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.Result;
import com.campusmarket.dto.FavoriteDtos;
import com.campusmarket.service.FavoriteService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "收藏")
@RestController
@RequestMapping("/api")
public class FavoriteController {

    private final FavoriteService favoriteService;

    public FavoriteController(FavoriteService favoriteService) {
        this.favoriteService = favoriteService;
    }

    @Operation(summary = "收藏商品")
    @PostMapping("/products/{id}/favorite")
    public Result<FavoriteDtos.FavoriteState> favorite(@PathVariable Long id) {
        return Result.ok(favoriteService.favorite(id, AuthContext.requireUser().userId()));
    }

    @Operation(summary = "取消收藏")
    @DeleteMapping("/products/{id}/favorite")
    public Result<FavoriteDtos.FavoriteState> unfavorite(@PathVariable Long id) {
        return Result.ok(favoriteService.unfavorite(id, AuthContext.requireUser().userId()));
    }

    @Operation(summary = "我的收藏")
    @GetMapping("/favorites")
    public Result<PageResult<FavoriteDtos.FavoriteItem>> favorites(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size) {
        return Result.ok(favoriteService.getFavorites(AuthContext.requireUser().userId(), page, size));
    }
}
