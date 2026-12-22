package com.campusmarket.security;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.RequireAdmin;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.lang.reflect.Method;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.method.HandlerMethod;

class JwtAuthInterceptorTest {

    private JwtService jwtService;
    private UserMapper userMapper;
    private JwtAuthInterceptor interceptor;
    private HttpServletRequest request;
    private HttpServletResponse response;

    @BeforeEach
    void setUp() {
        AuthContext.clear();
        jwtService = mock(JwtService.class);
        userMapper = mock(UserMapper.class);
        interceptor = new JwtAuthInterceptor(jwtService, userMapper);
        request = mock(HttpServletRequest.class);
        response = mock(HttpServletResponse.class);
    }

    @AfterEach
    void tearDown() {
        AuthContext.clear();
    }

    @Test
    void publicEndpointSkipsToken() {
        assertTrue(interceptor.preHandle(request, response, handler("open")));
        verifyNoInteractions(jwtService, userMapper);
    }

    @Test
    void protectedEndpointWithoutTokenIsUnauthorized() {
        BizException exception = assertThrows(BizException.class,
                () -> interceptor.preHandle(request, response, handler("user")));
        assertEquals(40100, exception.getCode());
    }

    @Test
    void validTokenUsesCurrentUserRowAndClearsContext() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-1");
        when(jwtService.parse("token-1")).thenReturn(new AuthUser(7L, "old-name", "USER"));
        when(userMapper.selectById(7L)).thenReturn(user(7L, "alice", "USER"));

        assertTrue(interceptor.preHandle(request, response, handler("user")));
        assertEquals(7L, AuthContext.requireUser().userId());
        assertEquals("alice", AuthContext.requireUser().username());
        assertEquals("USER", AuthContext.requireUser().role());

        interceptor.afterCompletion(request, response, handler("user"), null);
        assertThrows(BizException.class, AuthContext::requireUser);
    }

    @Test
    void tokenRoleCannotEscalateToDatabaseRole() {
        when(request.getHeader("Authorization")).thenReturn("Bearer forged-role");
        when(jwtService.parse("forged-role")).thenReturn(new AuthUser(8L, "bob", "ADMIN"));
        when(userMapper.selectById(8L)).thenReturn(user(8L, "bob", "USER"));

        BizException exception = assertThrows(BizException.class,
                () -> interceptor.preHandle(request, response, handler("admin")));
        assertEquals(40300, exception.getCode());
        assertThrows(BizException.class, AuthContext::requireUser);
    }

    @Test
    void adminEndpointAllowsCurrentDatabaseAdmin() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-3");
        when(jwtService.parse("token-3")).thenReturn(new AuthUser(9L, "root", "USER"));
        when(userMapper.selectById(9L)).thenReturn(user(9L, "root", "ADMIN"));

        assertTrue(interceptor.preHandle(request, response, handler("admin")));
        assertEquals("ADMIN", AuthContext.requireUser().role());
    }

    @Test
    void deletedUserIsRejected() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-4");
        when(jwtService.parse("token-4")).thenReturn(new AuthUser(10L, "gone", "USER"));
        when(userMapper.selectById(10L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class,
                () -> interceptor.preHandle(request, response, handler("user")));
        assertEquals(40100, exception.getCode());
    }

    private User user(Long id, String username, String role) {
        User user = new User();
        user.setId(id);
        user.setUsername(username);
        user.setNickname(username);
        user.setRole(role);
        return user;
    }

    private HandlerMethod handler(String methodName) {
        try {
            Method method = TestController.class.getDeclaredMethod(methodName);
            return new HandlerMethod(new TestController(), method);
        } catch (NoSuchMethodException ex) {
            throw new IllegalStateException(ex);
        }
    }

    static class TestController {
        @PublicEndpoint
        public void open() {
        }

        public void user() {
        }

        @RequireAdmin
        public void admin() {
        }
    }
}
