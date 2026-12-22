package com.campusmarket.common;

import java.util.Set;

public final class OrderStatus {
    public static final String PENDING_SELLER = "PENDING_SELLER";
    public static final String CONFIRMED = "CONFIRMED";
    public static final String HANDED_OVER = "HANDED_OVER";
    public static final String COMPLETED = "COMPLETED";
    public static final String CANCELLED = "CANCELLED";
    public static final String EXPIRED = "EXPIRED";

    public static final Set<String> ACTIVE = Set.of(PENDING_SELLER, CONFIRMED, HANDED_OVER);
    public static final Set<String> TERMINAL = Set.of(COMPLETED, CANCELLED, EXPIRED);

    private OrderStatus() {
    }

    public static boolean isTerminal(String status) {
        return TERMINAL.contains(status);
    }
}
