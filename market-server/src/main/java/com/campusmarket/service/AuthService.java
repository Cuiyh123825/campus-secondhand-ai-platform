package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campusmarket.common.AuthContext;
import com.campusmarket.common.BizException;
import com.campusmarket.dto.AuthDtos;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import com.campusmarket.security.JwtService;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
public class AuthService {

    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(UserMapper userMapper, PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public AuthDtos.UserVO register(AuthDtos.RegisterRequest request) {
        String username = request.username().trim();
        String nickname = request.nickname().trim();
        String password = request.password();
        if (password.getBytes(StandardCharsets.UTF_8).length > 72) {
            throw BizException.badRequest("密码过长");
        }
        User existing = userMapper.selectOne(
                new LambdaQueryWrapper<User>().eq(User::getUsername, username));
        if (existing != null) {
            throw BizException.conflict("用户名已存在");
        }
        User user = new User();
        user.setUsername(username);
        user.setPasswordHash(passwordEncoder.encode(password));
        user.setNickname(nickname);
        user.setRole("USER");
        LocalDateTime now = LocalDateTime.now();
        user.setCreatedAt(now);
        user.setUpdatedAt(now);
        try {
            userMapper.insert(user);
        } catch (DuplicateKeyException ex) {
            throw BizException.conflict("用户名已存在");
        }
        return toVO(user);
    }

    public AuthDtos.LoginResponse login(AuthDtos.LoginRequest request) {
        String username = request.username().trim();
        User user = userMapper.selectOne(
                new LambdaQueryWrapper<User>().eq(User::getUsername, username));
        if (user == null || !passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw BizException.unauthorized("用户名或密码错误");
        }
        if (Boolean.TRUE.equals(user.getDisabled())) {
            throw BizException.unauthorized("账号已被禁用");
        }
        String token = jwtService.generate(user);
        return new AuthDtos.LoginResponse(token, "Bearer", jwtService.getExpireSeconds(), toVO(user));
    }

    public AuthDtos.UserVO me() {
        Long userId = AuthContext.requireUser().userId();
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw BizException.unauthorized("用户不存在");
        }
        return toVO(user);
    }

    private AuthDtos.UserVO toVO(User user) {
        return new AuthDtos.UserVO(user.getId(), user.getUsername(), user.getNickname(),
                user.getRole(), user.getCreatedAt());
    }
}
