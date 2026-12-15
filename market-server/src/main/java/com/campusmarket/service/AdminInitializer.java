package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import java.time.LocalDateTime;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

@Component
public class AdminInitializer implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(AdminInitializer.class);

    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;
    private final String username;
    private final String password;
    private final String nickname;

    public AdminInitializer(UserMapper userMapper, PasswordEncoder passwordEncoder,
                            @Value("${market.admin.username:}") String username,
                            @Value("${market.admin.password:}") String password,
                            @Value("${market.admin.nickname:管理员}") String nickname) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
        this.username = username;
        this.password = password;
        this.nickname = nickname;
    }

    @Override
    public void run(ApplicationArguments args) {
        if (username == null || username.isBlank() || password == null || password.isBlank()
                || password.contains("change-me")) {
            log.warn("管理员初始化已跳过：ADMIN_USERNAME/ADMIN_PASSWORD 未配置或仍为占位值");
            return;
        }
        String normalizedUsername = username.trim();
        User existing = userMapper.selectOne(new LambdaQueryWrapper<User>()
                .eq(User::getUsername, normalizedUsername));
        if (existing != null) {
            if (!"ADMIN".equals(existing.getRole())) {
                throw new IllegalStateException("管理员用户名已被普通用户占用: " + normalizedUsername);
            }
            return;
        }
        String normalizedNickname = nickname == null || nickname.isBlank() ? normalizedUsername : nickname.trim();
        if (normalizedNickname.length() > 50) {
            throw new IllegalStateException("管理员昵称不能超过50个字符");
        }
        User admin = new User();
        admin.setUsername(normalizedUsername);
        admin.setPasswordHash(passwordEncoder.encode(password));
        admin.setNickname(normalizedNickname);
        admin.setRole("ADMIN");
        LocalDateTime now = LocalDateTime.now();
        admin.setCreatedAt(now);
        admin.setUpdatedAt(now);
        userMapper.insert(admin);
        log.info("已初始化管理员账号: {}", normalizedUsername);
    }
}
