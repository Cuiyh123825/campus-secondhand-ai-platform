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
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.lang.reflect.Method;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.method.HandlerMethod;

class JwtAuthInterceptorTest {

    private JwtService jwtService;
    private JwtAuthInterceptor interceptor;
    private HttpServletRequest request;
    private HttpServletResponse response;

    @BeforeEach
    void setUp() {
        AuthContext.clear();
        jwtService = mock(JwtService.class);
        interceptor = new JwtAuthInterceptor(jwtService);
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
        verifyNoInteractions(jwtService);
    }

    @Test
    void protectedEndpointWithoutTokenIsUnauthorized() {
        BizException exception = assertThrows(BizException.class,
                () -> interceptor.preHandle(request, response, handler("user")));
        assertEquals(40100, exception.getCode());
    }

    @Test
    void validTokenPopulatesAndClearsContext() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-1");
        when(jwtService.parse("token-1")).thenReturn(new AuthUser(7L, "alice", "USER"));

        assertTrue(interceptor.preHandle(request, response, handler("user")));
        assertEquals(7L, AuthContext.requireUser().userId());

        interceptor.afterCompletion(request, response, handler("user"), null);
        assertThrows(BizException.class, AuthContext::requireUser);
    }

    @Test
    void adminEndpointRejectsNormalUser() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-2");
        when(jwtService.parse("token-2")).thenReturn(new AuthUser(8L, "bob", "USER"));

        BizException exception = assertThrows(BizException.class,
                () -> interceptor.preHandle(request, response, handler("admin")));
        assertEquals(40300, exception.getCode());
        assertThrows(BizException.class, AuthContext::requireUser);
    }

    @Test
    void adminEndpointAllowsAdmin() {
        when(request.getHeader("Authorization")).thenReturn("Bearer token-3");
        when(jwtService.parse("token-3")).thenReturn(new AuthUser(9L, "root", "ADMIN"));

        assertTrue(interceptor.preHandle(request, response, handler("admin")));
        assertEquals("ADMIN", AuthContext.requireUser().role());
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
