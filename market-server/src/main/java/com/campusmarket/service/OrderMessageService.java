package com.campusmarket.service;

import com.campusmarket.common.BizException;
import com.campusmarket.common.OrderStatus;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import java.sql.PreparedStatement;
import java.sql.Statement;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.jdbc.support.KeyHolder;
import org.springframework.stereotype.Service;

@Service
public class OrderMessageService {

    private final JdbcTemplate jdbcTemplate;
    private final DfaFilter dfaFilter;
    private final UserMapper userMapper;

    public OrderMessageService(JdbcTemplate jdbcTemplate, DfaFilter dfaFilter, UserMapper userMapper) {
        this.jdbcTemplate = jdbcTemplate;
        this.dfaFilter = dfaFilter;
        this.userMapper = userMapper;
    }

    public PageResult<OrderDtos.OrderMessage> list(Long orderId, Long userId, int page, int size) {
        validatePage(page, size);
        OrderParties parties = requireParticipant(orderId, userId);
        Long total = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM trade_order_message WHERE order_id = ?", Long.class, orderId);
        List<OrderDtos.OrderMessage> records = jdbcTemplate.query(
                "SELECT m.id, m.order_id, m.sender_id, u.nickname sender_nickname, m.content, m.created_at "
                        + "FROM trade_order_message m LEFT JOIN `user` u ON u.id = m.sender_id "
                        + "WHERE m.order_id = ? ORDER BY m.created_at ASC, m.id ASC LIMIT ? OFFSET ?",
                (rs, rowNum) -> new OrderDtos.OrderMessage(
                        rs.getLong("id"), rs.getLong("order_id"), rs.getLong("sender_id"),
                        rs.getString("sender_nickname"), rs.getString("content"),
                        toLocal(rs.getTimestamp("created_at"))),
                orderId, size, (long) (page - 1) * size);
        return new PageResult<>(records, total == null ? 0L : total, page, size);
    }

    public OrderDtos.OrderMessage send(Long orderId, OrderDtos.SendMessageRequest request, Long userId) {
        OrderParties parties = requireParticipant(orderId, userId);
        if (OrderStatus.isTerminal(parties.status())) {
            throw BizException.conflict("订单已结束，不能再发送消息");
        }
        String content = request.content() == null ? "" : request.content().trim();
        if (content.isEmpty() || content.length() > 500) {
            throw BizException.badRequest("消息内容应为1-500个字符");
        }
        if (dfaFilter.contains(content)) {
            throw BizException.sensitive("内容包含敏感词");
        }
        LocalDateTime now = LocalDateTime.now();
        KeyHolder keyHolder = new GeneratedKeyHolder();
        jdbcTemplate.update(connection -> {
            PreparedStatement statement = connection.prepareStatement(
                    "INSERT INTO trade_order_message (order_id, sender_id, content, created_at) "
                            + "VALUES (?, ?, ?, ?)", Statement.RETURN_GENERATED_KEYS);
            statement.setLong(1, orderId);
            statement.setLong(2, userId);
            statement.setString(3, content);
            statement.setObject(4, now);
            return statement;
        }, keyHolder);
        Number generated = keyHolder.getKey();
        Long messageId = generated == null ? null : generated.longValue();
        User user = userMapper.selectById(userId);
        return new OrderDtos.OrderMessage(messageId, orderId, userId,
                user == null ? null : user.getNickname(), content, now);
    }

    private OrderParties requireParticipant(Long orderId, Long userId) {
        List<OrderParties> rows = jdbcTemplate.query(
                "SELECT buyer_id, seller_id, status FROM trade_order WHERE id = ?",
                (rs, rowNum) -> new OrderParties(rs.getLong("buyer_id"), rs.getLong("seller_id"),
                        rs.getString("status")), orderId);
        if (rows.isEmpty()) {
            throw BizException.notFound("订单不存在");
        }
        OrderParties parties = rows.get(0);
        if (userId == null || (!userId.equals(parties.buyerId()) && !userId.equals(parties.sellerId()))) {
            throw BizException.notFound("订单不存在");
        }
        return parties;
    }

    private void validatePage(int page, int size) {
        if (page < 1 || size < 1 || size > 50) {
            throw BizException.badRequest("分页参数不正确");
        }
    }

    private LocalDateTime toLocal(java.sql.Timestamp timestamp) {
        return timestamp == null ? null : timestamp.toLocalDateTime();
    }

    private record OrderParties(Long buyerId, Long sellerId, String status) {
    }
}
