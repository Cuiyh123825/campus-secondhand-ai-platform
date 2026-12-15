package com.campusmarket.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.time.LocalDateTime;

public final class AuthDtos {

    private AuthDtos() {
    }

    public record RegisterRequest(
            @NotBlank(message = "用户名不能为空")
            @Size(min = 3, max = 50, message = "用户名长度应为3-50")
            @Pattern(regexp = "[A-Za-z0-9_]+", message = "用户名只能包含字母、数字和下划线")
            String username,
            @NotBlank(message = "密码不能为空")
            @Size(min = 6, max = 50, message = "密码长度应为6-50")
            String password,
            @NotBlank(message = "昵称不能为空")
            @Size(max = 50, message = "昵称不能超过50个字符")
            String nickname) {
    }

    public record LoginRequest(
            @NotBlank(message = "用户名不能为空") String username,
            @NotBlank(message = "密码不能为空") String password) {
    }

    public record UserVO(Long id, String username, String nickname, String role, LocalDateTime createdAt) {
    }

    public record LoginResponse(String token, String tokenType, long expiresIn, UserVO user) {
    }
}
