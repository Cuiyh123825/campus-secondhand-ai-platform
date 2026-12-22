package com.campusmarket.service;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.dto.ReviewDtos;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.UserMapper;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ReviewService {

    private final JdbcTemplate jdbcTemplate;
    private final UserMapper userMapper;

    public ReviewService(JdbcTemplate jdbcTemplate, UserMapper userMapper) {
        this.jdbcTemplate = jdbcTemplate;
        this.userMapper = userMapper;
    }

    public List<ReviewDtos.ReviewItem> listByOrder(Long orderId, AuthUser viewer) {
        OrderParties order = requireOrder(orderId);
        requireParticipant(order, viewer);
        return jdbcTemplate.query(
                "SELECT r.*, ru.nickname reviewer_nickname, eu.nickname reviewee_nickname "
                        + "FROM trade_review r "
                        + "LEFT JOIN `user` ru ON ru.id = r.reviewer_id "
                        + "LEFT JOIN `user` eu ON eu.id = r.reviewee_id "
                        + "WHERE r.order_id = ? ORDER BY r.created_at, r.id",
                (rs, rowNum) -> new ReviewDtos.ReviewItem(
                        rs.getLong("id"), rs.getLong("order_id"),
                        rs.getLong("reviewer_id"), rs.getString("reviewer_nickname"),
                        rs.getLong("reviewee_id"), rs.getString("reviewee_nickname"),
                        rs.getString("reviewer_role"), rs.getInt("rating"),
                        rs.getString("content"), rs.getObject("created_at", LocalDateTime.class)),
                orderId);
    }

    @Transactional
    public ReviewDtos.ReviewItem create(Long orderId, ReviewDtos.CreateReviewRequest request, AuthUser actor) {
        OrderParties order = requireOrder(orderId);
        requireParticipant(order, actor);
        if (!"COMPLETED".equals(order.status())) {
            throw BizException.conflict("只有已完成的订单可以评价");
        }
        if (request.rating() == null || request.rating() < 1 || request.rating() > 5) {
            throw BizException.badRequest("评分必须为1到5");
        }
        String content = request.content() == null ? null : request.content().trim();
        if (content != null && content.isEmpty()) {
            content = null;
        }
        if (content != null && content.length() > 500) {
            throw BizException.badRequest("评价内容不能超过500个字符");
        }
        Integer existing = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM trade_review WHERE order_id = ? AND reviewer_id = ?",
                Integer.class, orderId, actor.userId());
        if (existing != null && existing > 0) {
            throw BizException.conflict("已经评价过该订单");
        }
        boolean buyer = actor.userId().equals(order.buyerId());
        Long revieweeId = buyer ? order.sellerId() : order.buyerId();
        try {
            jdbcTemplate.update(
                    "INSERT INTO trade_review (order_id, reviewer_id, reviewee_id, reviewer_role, rating, content) "
                            + "VALUES (?, ?, ?, ?, ?, ?)",
                    orderId, actor.userId(), revieweeId, buyer ? "BUYER" : "SELLER",
                    request.rating(), content);
        } catch (DuplicateKeyException ex) {
            throw BizException.conflict("已经评价过该订单");
        }
        return jdbcTemplate.queryForObject(
                "SELECT r.*, ru.nickname reviewer_nickname, eu.nickname reviewee_nickname "
                        + "FROM trade_review r "
                        + "LEFT JOIN `user` ru ON ru.id = r.reviewer_id "
                        + "LEFT JOIN `user` eu ON eu.id = r.reviewee_id "
                        + "WHERE r.order_id = ? AND r.reviewer_id = ?",
                (rs, rowNum) -> new ReviewDtos.ReviewItem(
                        rs.getLong("id"), rs.getLong("order_id"),
                        rs.getLong("reviewer_id"), rs.getString("reviewer_nickname"),
                        rs.getLong("reviewee_id"), rs.getString("reviewee_nickname"),
                        rs.getString("reviewer_role"), rs.getInt("rating"),
                        rs.getString("content"), rs.getObject("created_at", LocalDateTime.class)),
                orderId, actor.userId());
    }

    public ReviewDtos.CreditSummary credit(Long userId) {
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw BizException.notFound("用户不存在");
        }
        Map<String, Object> stats = jdbcTemplate.queryForMap(
                "SELECT COUNT(*) review_count, "
                        + "COALESCE(AVG(rating), 0) average_rating, "
                        + "COALESCE(SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END), 0) positive_count "
                        + "FROM trade_review WHERE reviewee_id = ?",
                userId);
        long reviewCount = ((Number) stats.get("review_count")).longValue();
        long positiveCount = ((Number) stats.get("positive_count")).longValue();
        BigDecimal average = toDecimal(stats.get("average_rating")).setScale(2, RoundingMode.HALF_UP);
        BigDecimal positiveRate = reviewCount == 0
                ? BigDecimal.ZERO.setScale(1, RoundingMode.HALF_UP)
                : BigDecimal.valueOf(positiveCount)
                        .multiply(BigDecimal.valueOf(100))
                        .divide(BigDecimal.valueOf(reviewCount), 1, RoundingMode.HALF_UP);
        Long completed = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM trade_order WHERE status = 'COMPLETED' "
                        + "AND (buyer_id = ? OR seller_id = ?)",
                Long.class, userId, userId);
        return new ReviewDtos.CreditSummary(user.getId(), user.getNickname(), reviewCount, average,
                positiveCount, positiveRate, completed == null ? 0 : completed);
    }

    private OrderParties requireOrder(Long orderId) {
        List<OrderParties> rows = jdbcTemplate.query(
                "SELECT buyer_id, seller_id, status FROM trade_order WHERE id = ?",
                (rs, rowNum) -> new OrderParties(rs.getLong("buyer_id"), rs.getLong("seller_id"),
                        rs.getString("status")),
                orderId);
        if (rows.isEmpty()) {
            throw BizException.notFound("订单不存在");
        }
        return rows.get(0);
    }

    private void requireParticipant(OrderParties order, AuthUser viewer) {
        if (!viewer.userId().equals(order.buyerId()) && !viewer.userId().equals(order.sellerId())) {
            throw BizException.forbidden("只有订单参与者可以查看或评价");
        }
    }

    private BigDecimal toDecimal(Object value) {
        if (value == null) {
            return BigDecimal.ZERO;
        }
        if (value instanceof BigDecimal decimal) {
            return decimal;
        }
        return new BigDecimal(value.toString());
    }

    private record OrderParties(Long buyerId, Long sellerId, String status) {
    }
}
