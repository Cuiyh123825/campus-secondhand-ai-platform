package com.campusmarket.service;

import com.campusmarket.common.BizException;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.OrderDtos;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
public class NotificationService {

    private final JdbcTemplate jdbcTemplate;

    public NotificationService(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public void notify(Long userId, String type, String title, String content,
                       String relatedType, Long relatedId) {
        jdbcTemplate.update("INSERT INTO notification (user_id, type, title, content, related_type, related_id) "
                        + "VALUES (?, ?, ?, ?, ?, ?)",
                userId, type, title, content, relatedType, relatedId);
    }

    public PageResult<OrderDtos.NotificationItem> list(Long userId, int page, int size) {
        validatePage(page, size);
        long total = count("SELECT COUNT(*) FROM notification WHERE user_id = ?", userId);
        List<OrderDtos.NotificationItem> records = jdbcTemplate.query(
                "SELECT id, type, title, content, related_type, related_id, read_at, created_at "
                        + "FROM notification WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                (rs, rowNum) -> new OrderDtos.NotificationItem(
                        rs.getLong("id"), rs.getString("type"), rs.getString("title"),
                        rs.getString("content"), rs.getString("related_type"),
                        rs.getObject("related_id", Long.class), rs.getTimestamp("read_at") != null,
                        toLocal(rs.getTimestamp("read_at")), toLocal(rs.getTimestamp("created_at"))),
                userId, size, (long) (page - 1) * size);
        return new PageResult<>(records, total, page, size);
    }

    public long unreadCount(Long userId) {
        return count("SELECT COUNT(*) FROM notification WHERE user_id = ? AND read_at IS NULL", userId);
    }

    public void markRead(Long id, Long userId) {
        int updated = jdbcTemplate.update(
                "UPDATE notification SET read_at = NOW() WHERE id = ? AND user_id = ? AND read_at IS NULL",
                id, userId);
        if (updated == 0) {
            long exists = count("SELECT COUNT(*) FROM notification WHERE id = ? AND user_id = ?", id, userId);
            if (exists == 0) {
                throw BizException.notFound("通知不存在");
            }
        }
    }

    public void markAllRead(Long userId) {
        jdbcTemplate.update("UPDATE notification SET read_at = NOW() WHERE user_id = ? AND read_at IS NULL", userId);
    }

    private long count(String sql, Object... args) {
        Long value = jdbcTemplate.queryForObject(sql, Long.class, args);
        return value == null ? 0L : value;
    }

    private void validatePage(int page, int size) {
        if (page < 1 || size < 1 || size > 50) {
            throw BizException.badRequest("分页参数不正确");
        }
    }

    private LocalDateTime toLocal(Timestamp timestamp) {
        return timestamp == null ? null : timestamp.toLocalDateTime();
    }
}
