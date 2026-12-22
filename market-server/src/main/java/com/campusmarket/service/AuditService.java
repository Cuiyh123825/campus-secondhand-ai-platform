package com.campusmarket.service;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ReportDtos;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
public class AuditService {

    private final JdbcTemplate jdbcTemplate;

    public AuditService(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public void log(AuthUser admin, String action, String targetType, Long targetId, String detail) {
        jdbcTemplate.update(
                "INSERT INTO admin_audit_log (admin_id, action, target_type, target_id, detail) "
                        + "VALUES (?, ?, ?, ?, ?)",
                admin.userId(), action, targetType, targetId, detail);
    }

    public PageResult<ReportDtos.AuditLogItem> list(int page, int size) {
        int safePage = Math.max(1, page);
        int safeSize = Math.min(100, Math.max(1, size));
        long total = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM admin_audit_log", Long.class);
        List<ReportDtos.AuditLogItem> rows = jdbcTemplate.query(
                "SELECT a.id, a.admin_id, u.nickname AS admin_name, a.action, a.target_type, "
                        + "a.target_id, a.detail, a.created_at "
                        + "FROM admin_audit_log a JOIN `user` u ON u.id = a.admin_id "
                        + "ORDER BY a.created_at DESC, a.id DESC LIMIT ? OFFSET ?",
                (rs, rowNum) -> new ReportDtos.AuditLogItem(
                        rs.getLong("id"), rs.getLong("admin_id"), rs.getString("admin_name"),
                        rs.getString("action"), rs.getString("target_type"),
                        (Long) rs.getObject("target_id"), rs.getString("detail"),
                        rs.getObject("created_at", LocalDateTime.class)),
                safeSize, (long) (safePage - 1) * safeSize);
        return new PageResult<>(rows, total, safePage, safeSize);
    }
}
