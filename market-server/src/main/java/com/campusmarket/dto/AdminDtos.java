package com.campusmarket.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public final class AdminDtos {

    private AdminDtos() {
    }

    public record SensitiveWordRequest(
            @NotBlank(message = "敏感词不能为空") @Size(max = 100, message = "敏感词不能超过100个字符") String word) {
    }

    public record SensitiveWordResponse(Long id, String word) {
    }

    public record RefreshResponse(int wordCount) {
    }
}
