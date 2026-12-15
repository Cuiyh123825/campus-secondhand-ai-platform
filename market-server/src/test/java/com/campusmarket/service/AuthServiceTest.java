package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.dto.AuthDtos;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import com.campusmarket.security.JwtService;
import java.time.LocalDateTime;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.security.crypto.password.PasswordEncoder;

class AuthServiceTest {

    private UserMapper userMapper;
    private PasswordEncoder passwordEncoder;
    private JwtService jwtService;
    private AuthService authService;

    @BeforeEach
    void setUp() {
        AuthContext.clear();
        userMapper = mock(UserMapper.class);
        passwordEncoder = mock(PasswordEncoder.class);
        jwtService = mock(JwtService.class);
        authService = new AuthService(userMapper, passwordEncoder, jwtService);
    }

    @AfterEach
    void tearDown() {
        AuthContext.clear();
    }

    @Test
    void registerHashesPasswordAndReturnsUser() {
        when(userMapper.selectOne(any())).thenReturn(null);
        when(passwordEncoder.encode("secret1")).thenReturn("bcrypt-hash");
        doAnswer(invocation -> {
            User user = invocation.getArgument(0);
            user.setId(11L);
            return 1;
        }).when(userMapper).insert(any(User.class));

        AuthDtos.UserVO result = authService.register(
                new AuthDtos.RegisterRequest("alice", "secret1", "Alice"));

        assertEquals(11L, result.id());
        assertEquals("USER", result.role());
        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userMapper).insert(captor.capture());
        assertEquals("bcrypt-hash", captor.getValue().getPasswordHash());
        assertEquals("alice", captor.getValue().getUsername());
    }

    @Test
    void registerRejectsDuplicateUsernameAndLongPassword() {
        when(userMapper.selectOne(any())).thenReturn(user(1L, "alice", "hash"));
        BizException duplicate = assertThrows(BizException.class,
                () -> authService.register(new AuthDtos.RegisterRequest("alice", "secret1", "Alice")));
        assertEquals(40901, duplicate.getCode());
        verify(userMapper, never()).insert(any(User.class));

        BizException tooLong = assertThrows(BizException.class,
                () -> authService.register(new AuthDtos.RegisterRequest("bob", "x".repeat(73), "Bob")));
        assertEquals(40000, tooLong.getCode());
    }

    @Test
    void loginReturnsTokenOnlyForMatchingPassword() {
        User user = user(5L, "alice", "hash");
        when(userMapper.selectOne(any())).thenReturn(user);
        when(passwordEncoder.matches("secret1", "hash")).thenReturn(true);
        when(jwtService.generate(user)).thenReturn("jwt-token");
        when(jwtService.getExpireSeconds()).thenReturn(3600L);

        AuthDtos.LoginResponse result = authService.login(
                new AuthDtos.LoginRequest("alice", "secret1"));

        assertEquals("jwt-token", result.token());
        assertEquals("Bearer", result.tokenType());
        assertEquals(3600L, result.expiresIn());
        assertEquals(5L, result.user().id());
    }

    @Test
    void loginFailsWithSameMessageForUnknownUserOrWrongPassword() {
        when(userMapper.selectOne(any())).thenReturn(null);
        BizException missing = assertThrows(BizException.class,
                () -> authService.login(new AuthDtos.LoginRequest("ghost", "secret1")));
        assertEquals(40100, missing.getCode());

        User user = user(5L, "alice", "hash");
        when(userMapper.selectOne(any())).thenReturn(user);
        when(passwordEncoder.matches("wrong", "hash")).thenReturn(false);
        BizException wrong = assertThrows(BizException.class,
                () -> authService.login(new AuthDtos.LoginRequest("alice", "wrong")));
        assertEquals(40100, wrong.getCode());
    }

    @Test
    void meUsesCurrentUserFromContext() {
        AuthContext.set(new AuthUser(5L, "alice", "USER"));
        when(userMapper.selectById(5L)).thenReturn(user(5L, "alice", "hash"));

        AuthDtos.UserVO result = authService.me();

        assertEquals("alice", result.username());
    }

    private User user(Long id, String username, String passwordHash) {
        User user = new User();
        user.setId(id);
        user.setUsername(username);
        user.setPasswordHash(passwordHash);
        user.setNickname("Alice");
        user.setRole("USER");
        user.setCreatedAt(LocalDateTime.now());
        user.setUpdatedAt(LocalDateTime.now());
        return user;
    }
}
