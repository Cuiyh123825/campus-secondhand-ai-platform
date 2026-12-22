package com.campusmarket.common;

public class BizException extends RuntimeException {

    private final int code;

    public BizException(int code, String message) {
        super(message);
        this.code = code;
    }

    public int getCode() {
        return code;
    }

    public static BizException badRequest(String message) {
        return new BizException(ErrorCodes.BAD_REQUEST, message);
    }

    public static BizException sensitive(String message) {
        return new BizException(ErrorCodes.SENSITIVE_WORD, message);
    }

    public static BizException unauthorized(String message) {
        return new BizException(ErrorCodes.UNAUTHORIZED, message);
    }

    public static BizException forbidden(String message) {
        return new BizException(ErrorCodes.FORBIDDEN, message);
    }

    public static BizException notFound(String message) {
        return new BizException(ErrorCodes.NOT_FOUND, message);
    }

    public static BizException conflict(String message) {
        return new BizException(ErrorCodes.CONFLICT, message);
    }

    public static BizException tooManyRequests(String message) {
        return new BizException(ErrorCodes.TOO_MANY_REQUESTS, message);
    }

    public static BizException internal(String message) {
        return new BizException(ErrorCodes.INTERNAL_ERROR, message);
    }

    public static BizException serviceUnavailable(String message) {
        return new BizException(ErrorCodes.SERVICE_UNAVAILABLE, message);
    }
}
