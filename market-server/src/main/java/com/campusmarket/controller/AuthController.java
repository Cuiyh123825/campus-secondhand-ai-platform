package com.campusmarket.controller;

import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.AuthDtos;
import com.campusmarket.service.AuthService;
import com.campusmarket.service.RateLimitService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import java.time.Duration;
import java.util.Locale;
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
    private final RateLimitService rateLimitService;

    public AuthController(AuthService authService, RateLimitService rateLimitService) {
        this.authService = authService;
        this.rateLimitService = rateLimitService;
    }

    @PublicEndpoint
    @Operation(summary = "注册")
    @PostMapping("/register")
    public Result<AuthDtos.UserVO> register(@Valid @RequestBody AuthDtos.RegisterRequest request,
                                            HttpServletRequest httpRequest) {
        rateLimitService.check("ratelimit:auth:register:ip:" + clientIp(httpRequest), 10,
                Duration.ofHours(1));
        return Result.ok(authService.register(request));
    }

    @PublicEndpoint
    @Operation(summary = "登录")
    @PostMapping("/login")
    public Result<AuthDtos.LoginResponse> login(@Valid @RequestBody AuthDtos.LoginRequest request,
                                                HttpServletRequest httpRequest) {
        rateLimitService.check("ratelimit:auth:login:ip:" + clientIp(httpRequest), 30,
                Duration.ofMinutes(5));
        String username = request.username().trim().toLowerCase(Locale.ROOT);
        rateLimitService.check("ratelimit:auth:login:user:" + username, 10, Duration.ofMinutes(5));
        return Result.ok(authService.login(request));
    }

    private String clientIp(HttpServletRequest request) {
        // Do not trust client-controlled forwarding headers until the reverse proxy
        // strategy is configured in the deployment profile.
        return request.getRemoteAddr();
    }

    @Operation(summary = "当前用户")
    @GetMapping("/me")
    public Result<AuthDtos.UserVO> me() {
        return Result.ok(authService.me());
    }
}
