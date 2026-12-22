package com.campusmarket.security;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.RequireAdmin;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.lang.annotation.Annotation;
import org.springframework.core.annotation.AnnotatedElementUtils;
import org.springframework.stereotype.Component;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

@Component
public class JwtAuthInterceptor implements HandlerInterceptor {

    private final JwtService jwtService;
    private final UserMapper userMapper;

    public JwtAuthInterceptor(JwtService jwtService, UserMapper userMapper) {
        this.jwtService = jwtService;
        this.userMapper = userMapper;
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (!(handler instanceof HandlerMethod handlerMethod)) {
            return true;
        }
        if (findAnnotation(handlerMethod, PublicEndpoint.class) != null) {
            return true;
        }
        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ") || header.length() <= 7) {
            throw BizException.unauthorized("未登录或 token 无效");
        }
        try {
            AuthUser tokenUser = jwtService.parse(header.substring(7));
            User current = userMapper.selectById(tokenUser.userId());
            if (current == null || Boolean.TRUE.equals(current.getDisabled())) {
                throw BizException.unauthorized("用户不存在或已被禁用");
            }
            AuthUser user = new AuthUser(current.getId(), current.getUsername(), current.getRole());
            AuthContext.set(user);
            if (findAnnotation(handlerMethod, RequireAdmin.class) != null && !user.isAdmin()) {
                throw BizException.forbidden("无权限");
            }
            return true;
        } catch (RuntimeException ex) {
            AuthContext.clear();
            throw ex;
        }
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response,
                                Object handler, Exception ex) {
        AuthContext.clear();
    }

    private <A extends Annotation> A findAnnotation(HandlerMethod handlerMethod, Class<A> type) {
        A annotation = handlerMethod.getMethodAnnotation(type);
        if (annotation != null) {
            return annotation;
        }
        return AnnotatedElementUtils.findMergedAnnotation(handlerMethod.getBeanType(), type);
    }
}
