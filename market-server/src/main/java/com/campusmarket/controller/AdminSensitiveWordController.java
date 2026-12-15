package com.campusmarket.controller;

import com.campusmarket.common.RequireAdmin;
import com.campusmarket.common.Result;
import com.campusmarket.dto.AdminDtos;
import com.campusmarket.service.SensitiveWordService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "敏感词管理")
@RequireAdmin
@RestController
@RequestMapping("/api/admin/sensitive-words")
public class AdminSensitiveWordController {

    private final SensitiveWordService sensitiveWordService;

    public AdminSensitiveWordController(SensitiveWordService sensitiveWordService) {
        this.sensitiveWordService = sensitiveWordService;
    }

    @Operation(summary = "新增敏感词并刷新")
    @PostMapping
    public Result<AdminDtos.SensitiveWordResponse> add(
            @Valid @RequestBody AdminDtos.SensitiveWordRequest request) {
        return Result.ok(sensitiveWordService.add(request.word()));
    }

    @Operation(summary = "删除敏感词并刷新")
    @DeleteMapping("/{word}")
    public Result<Void> delete(@PathVariable String word) {
        sensitiveWordService.delete(word);
        return Result.ok(null);
    }

    @Operation(summary = "手动刷新词库")
    @PostMapping("/refresh")
    public Result<AdminDtos.RefreshResponse> refresh() {
        return Result.ok(sensitiveWordService.refresh());
    }
}
