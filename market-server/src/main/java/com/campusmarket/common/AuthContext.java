package com.campusmarket.common;

public final class AuthContext {

    private static final ThreadLocal<AuthUser> HOLDER = new ThreadLocal<>();

    private AuthContext() {
    }

    public static void set(AuthUser user) {
        HOLDER.set(user);
    }

    public static AuthUser get() {
        return HOLDER.get();
    }

    public static AuthUser requireUser() {
        AuthUser user = HOLDER.get();
        if (user == null) {
            throw BizException.unauthorized("未登录或 token 无效");
        }
        return user;
    }

    public static void clear() {
        HOLDER.remove();
    }
}
