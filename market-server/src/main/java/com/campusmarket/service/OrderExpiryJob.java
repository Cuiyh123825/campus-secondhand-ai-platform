package com.campusmarket.service;

import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class OrderExpiryJob {

    private static final Logger log = LoggerFactory.getLogger(OrderExpiryJob.class);

    private final JdbcTemplate jdbcTemplate;
    private final OrderService orderService;

    public OrderExpiryJob(JdbcTemplate jdbcTemplate, OrderService orderService) {
        this.jdbcTemplate = jdbcTemplate;
        this.orderService = orderService;
    }

    @Scheduled(fixedDelayString = "${market.order.expire-interval-ms:60000}",
            initialDelayString = "${market.order.expire-initial-delay-ms:60000}")
    public void expireOverdueOrders() {
        List<Long> ids = jdbcTemplate.queryForList(
                "SELECT id FROM trade_order WHERE status IN ('PENDING_SELLER', 'CONFIRMED') "
                        + "AND expires_at IS NOT NULL AND expires_at <= NOW() ORDER BY id LIMIT 100",
                Long.class);
        for (Long id : ids) {
            try {
                orderService.expireOrder(id);
            } catch (RuntimeException ex) {
                log.warn("Failed to expire order {}", id, ex);
            }
        }
    }
}
