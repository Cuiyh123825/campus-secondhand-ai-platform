package com.campusmarket.security;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.entity.User;
import org.junit.jupiter.api.Test;

class JwtServiceTest {

    private static final String SECRET = "0123456789abcdef0123456789abcdef";

    @Test
    void generateAndParseKeepsUserClaims() {
        JwtService service = new JwtService(SECRET, 3600);
        User user = new User();
        user.setId(7L);
        user.setUsername("alice");
        user.setRole("USER");

        String token = service.generate(user);
        AuthUser parsed = service.parse(token);

        assertEquals(7L, parsed.userId());
        assertEquals("alice", parsed.username());
        assertEquals("USER", parsed.role());
        assertEquals(3600, service.getExpireSeconds());
    }

    @Test
    void rejectsWeakOrPlaceholderSecret() {
        assertThrows(IllegalArgumentException.class, () -> new JwtService("short", 3600));
        assertThrows(IllegalArgumentException.class,
                () -> new JwtService("change-me-012345678901234567890123456789", 3600));
    }

    @Test
    void malformedAndTamperedTokensAreUnauthorized() {
        JwtService service = new JwtService(SECRET, 3600);
        String token = service.generate(7L, "alice", "USER");

        assertThrows(BizException.class, () -> service.parse("not-a-token"));
        BizException tampered = assertThrows(BizException.class, () -> service.parse(token + "x"));
        assertEquals(40100, tampered.getCode());
    }
}
