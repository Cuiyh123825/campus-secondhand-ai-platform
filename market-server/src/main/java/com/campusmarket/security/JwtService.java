package com.campusmarket.security;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.entity.User;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import javax.crypto.SecretKey;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class JwtService {

    private final SecretKey key;
    private final long expireSeconds;

    public JwtService(@Value("${market.jwt.secret}") String secret,
                      @Value("${market.jwt.expire-seconds:86400}") long expireSeconds) {
        if (secret == null || secret.isBlank()
                || secret.getBytes(StandardCharsets.UTF_8).length < 32
                || secret.contains("change-me")) {
            throw new IllegalArgumentException("JWT_SECRET must be a non-placeholder secret of at least 32 bytes");
        }
        if (expireSeconds < 0) {
            throw new IllegalArgumentException("JWT_EXPIRE_SECONDS must not be negative");
        }
        this.key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expireSeconds = expireSeconds;
    }

    public String generate(User user) {
        return generate(user.getId(), user.getUsername(), user.getRole());
    }

    public String generate(Long userId, String username, String role) {
        Instant now = Instant.now();
        return Jwts.builder()
                .subject(String.valueOf(userId))
                .claim("userId", userId)
                .claim("username", username)
                .claim("role", role)
                .issuedAt(Date.from(now))
                .expiration(Date.from(now.plusSeconds(expireSeconds)))
                .signWith(key, Jwts.SIG.HS256)
                .compact();
    }

    public AuthUser parse(String token) {
        try {
            Claims claims = Jwts.parser().verifyWith(key).build()
                    .parseSignedClaims(token).getPayload();
            Object rawUserId = claims.get("userId");
            if (!(rawUserId instanceof Number number)) {
                throw new JwtException("missing userId");
            }
            Object username = claims.get("username");
            Object role = claims.get("role");
            if (username == null || role == null) {
                throw new JwtException("missing user claims");
            }
            return new AuthUser(number.longValue(), String.valueOf(username), String.valueOf(role));
        } catch (JwtException | IllegalArgumentException ex) {
            throw BizException.unauthorized("未登录或 token 无效");
        }
    }

    public long getExpireSeconds() {
        return expireSeconds;
    }
}
