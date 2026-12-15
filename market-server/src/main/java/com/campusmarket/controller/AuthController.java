package com.campusmarket.controller;

import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.AuthDtos;
import com.campusmarket.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "用户认证")
@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @PublicEndpoint
    @Operation(summary = "注册")
    @PostMapping("/register")
    public Result<AuthDtos.UserVO> register(@Valid @RequestBody AuthDtos.RegisterRequest request) {
        return Result.ok(authService.register(request));
    }

    @PublicEndpoint
    @Operation(summary = "登录")
    @PostMapping("/login")
    public Result<AuthDtos.LoginResponse> login(@Valid @RequestBody AuthDtos.LoginRequest request) {
        return Result.ok(authService.login(request));
    }

    @Operation(summary = "当前用户")
    @GetMapping("/me")
    public Result<AuthDtos.UserVO> me() {
        return Result.ok(authService.me());
    }
}
