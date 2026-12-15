package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.boot.ApplicationArguments;
import org.springframework.security.crypto.password.PasswordEncoder;

class AdminInitializerTest {

    private final ApplicationArguments args = mock(ApplicationArguments.class);

    @Test
    void placeholderPasswordSkipsBootstrap() {
        UserMapper mapper = mock(UserMapper.class);
        PasswordEncoder encoder = mock(PasswordEncoder.class);
        AdminInitializer initializer = new AdminInitializer(mapper, encoder, "admin", "change-me", "管理员");

        initializer.run(args);

        verifyNoInteractions(mapper, encoder);
    }

    @Test
    void createsAdminWhenMissing() {
        UserMapper mapper = mock(UserMapper.class);
        PasswordEncoder encoder = mock(PasswordEncoder.class);
        when(mapper.selectOne(any())).thenReturn(null);
        when(encoder.encode("secret")).thenReturn("bcrypt-hash");
        doAnswer(invocation -> {
            User user = invocation.getArgument(0);
            user.setId(1L);
            return 1;
        }).when(mapper).insert(any(User.class));
        AdminInitializer initializer = new AdminInitializer(mapper, encoder, "root", "secret", "管理员");

        initializer.run(args);

        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(mapper).insert(captor.capture());
        assertEquals("ADMIN", captor.getValue().getRole());
        assertEquals("bcrypt-hash", captor.getValue().getPasswordHash());
        assertEquals("root", captor.getValue().getUsername());
    }

    @Test
    void existingAdminIsNotReset() {
        UserMapper mapper = mock(UserMapper.class);
        PasswordEncoder encoder = mock(PasswordEncoder.class);
        User admin = new User();
        admin.setUsername("root");
        admin.setRole("ADMIN");
        when(mapper.selectOne(any())).thenReturn(admin);
        AdminInitializer initializer = new AdminInitializer(mapper, encoder, "root", "secret", "管理员");

        initializer.run(args);

        verify(mapper, never()).insert(any(User.class));
        verify(encoder, never()).encode(any());
    }

    @Test
    void normalUserWithAdminNameFailsStartup() {
        UserMapper mapper = mock(UserMapper.class);
        PasswordEncoder encoder = mock(PasswordEncoder.class);
        User user = new User();
        user.setUsername("root");
        user.setRole("USER");
        when(mapper.selectOne(any())).thenReturn(user);
        AdminInitializer initializer = new AdminInitializer(mapper, encoder, "root", "secret", "管理员");

        assertThrows(IllegalStateException.class, () -> initializer.run(args));
        verify(mapper, never()).insert(any(User.class));
    }
}
