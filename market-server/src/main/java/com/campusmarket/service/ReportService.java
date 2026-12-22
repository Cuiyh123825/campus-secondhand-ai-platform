package com.campusmarket.service;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.ReportDtos;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ReportService {

    private static final String OPEN = "OPEN";
    private static final String RESOLVED = "RESOLVED";
    private static final String DISMISSED = "DISMISSED";

    private final JdbcTemplate jdbcTemplate;
    private final ProductCacheService cacheService;
    private final AuditService auditService;

    public ReportService(JdbcTemplate jdbcTemplate, ProductCacheService cacheService,
                         AuditService auditService) {
        this.jdbcTemplate = jdbcTemplate;
        this.cacheService = cacheService;
        this.auditService = auditService;
    }

    @Transactional
    public ReportDtos.ReportItem create(ReportDtos.CreateReportRequest request, AuthUser reporter) {
        String targetType = request.targetType().trim().toUpperCase();
        String reason = request.reason().trim();
        if (reason.isEmpty()) {
            throw BizException.badRequest("举报原因不能为空");
        }
        if ("PRODUCT".equals(targetType)) {
            Long count = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM product WHERE id = ? AND deleted = 0", Long.class,
                    request.targetId());
            if (count == null || count == 0) {
                throw BizException.notFound("商品不存在");
            }
        } else if ("USER".equals(targetType)) {
            if (reporter.userId().equals(request.targetId())) {
                throw BizException.badRequest("不能举报自己");
            }
            Long count = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM `user` WHERE id = ?", Long.class, request.targetId());
            if (count == null || count == 0) {
                throw BizException.notFound("用户不存在");
            }
        } else {
            throw BizException.badRequest("举报对象类型不正确");
        }
        Long id;
        try {
            jdbcTemplate.update(
                    "INSERT INTO trade_report (reporter_id, target_type, target_id, reason) "
                            + "VALUES (?, ?, ?, ?)",
                    reporter.userId(), targetType, request.targetId(), reason);
            id = jdbcTemplate.queryForObject(
                    "SELECT LAST_INSERT_ID()", Long.class);
        } catch (DuplicateKeyException ex) {
            throw BizException.conflict("你已举报过该对象");
        }
        return loadReport(id);
    }

    public PageResult<ReportDtos.ReportItem> list(String status, int page, int size) {
        int safePage = Math.max(1, page);
        int safeSize = Math.min(100, Math.max(1, size));
        String normalized = status == null || status.isBlank() ? null : status.trim().toUpperCase();
        if (normalized != null && !OPEN.equals(normalized) && !RESOLVED.equals(normalized)
                && !DISMISSED.equals(normalized)) {
            throw BizException.badRequest("举报状态取值不正确");
        }
        StringBuilder where = new StringBuilder();
        List<Object> params = new ArrayList<>();
        if (normalized != null) {
            where.append(" WHERE r.status = ?");
            params.add(normalized);
        }
        Long total = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM trade_report r" + where, Long.class, params.toArray());
        params.add(safeSize);
        params.add((long) (safePage - 1) * safeSize);
        List<ReportDtos.ReportItem> rows = jdbcTemplate.query(
                "SELECT r.id, r.reporter_id, ru.nickname AS reporter_nickname, r.target_type, "
                        + "r.target_id, r.reason, r.status, r.handler_id, r.handle_note, "
                        + "r.created_at, r.handled_at, "
                        + "CASE WHEN r.target_type = 'PRODUCT' THEN p.title ELSE tu.nickname END AS target_label "
                        + "FROM trade_report r JOIN `user` ru ON ru.id = r.reporter_id "
                        + "LEFT JOIN product p ON r.target_type = 'PRODUCT' AND p.id = r.target_id "
                        + "LEFT JOIN `user` tu ON r.target_type = 'USER' AND tu.id = r.target_id"
                        + where + " ORDER BY r.created_at DESC, r.id DESC LIMIT ? OFFSET ?",
                (rs, rowNum) -> mapReport(rs),
                params.toArray());
        return new PageResult<>(rows, total == null ? 0 : total, safePage, safeSize);
    }

    @Transactional
    public ReportDtos.ReportItem resolve(Long reportId, ReportDtos.ResolveReportRequest request,
                                         AuthUser admin) {
        ReportRow report = loadRow(reportId, true);
        if (!OPEN.equals(report.status())) {
            throw BizException.conflict("举报已处理");
        }
        String action = request.action().trim().toUpperCase();
        String note = request.note() == null ? null : request.note().trim();
        String finalStatus;
        switch (action) {
            case "DISMISS" -> {
                finalStatus = DISMISSED;
                auditService.log(admin, "REPORT_DISMISS", report.targetType(), report.targetId(),
                        note == null || note.isBlank() ? "驳回举报" : note);
            }
            case "TAKE_DOWN_PRODUCT" -> {
                if (!"PRODUCT".equals(report.targetType())) {
                    throw BizException.badRequest("只有商品举报可以执行下架");
                }
                String productStatus = jdbcTemplate.queryForObject(
                        "SELECT status FROM product WHERE id = ? AND deleted = 0", String.class,
                        report.targetId());
                if (productStatus == null) {
                    throw BizException.notFound("商品不存在");
                }
                if ("RESERVED".equals(productStatus) || "SOLD".equals(productStatus)) {
                    throw BizException.conflict("商品存在进行中或已完成订单，请先处理订单");
                }
                int updated = jdbcTemplate.update(
                        "UPDATE product SET status = 'OFF_SHELF', updated_at = ? "
                                + "WHERE id = ? AND deleted = 0 AND status IN ('ON_SALE', 'OFF_SHELF')",
                        LocalDateTime.now(), report.targetId());
                if (updated == 0) {
                    throw BizException.conflict("商品状态已变化，请刷新后重试");
                }
                cacheService.evictDetail(report.targetId());
                cacheService.evictList();
                finalStatus = RESOLVED;
                auditService.log(admin, "REPORT_TAKE_DOWN_PRODUCT", "PRODUCT",
                        report.targetId(), note == null || note.isBlank() ? "举报下架商品" : note);
            }
            case "DISABLE_USER" -> {
                if (!"USER".equals(report.targetType())) {
                    throw BizException.badRequest("只有用户举报可以禁用用户");
                }
                disableUserInternal(report.targetId(), admin);
                finalStatus = RESOLVED;
                auditService.log(admin, "REPORT_DISABLE_USER", "USER",
                        report.targetId(), note == null || note.isBlank() ? "举报禁用用户" : note);
            }
            default -> throw BizException.badRequest("处理动作不正确");
        }
        int updated = jdbcTemplate.update(
                "UPDATE trade_report SET status = ?, handler_id = ?, handle_note = ?, handled_at = ? "
                        + "WHERE id = ? AND status = 'OPEN'",
                finalStatus, admin.userId(), note, LocalDateTime.now(), reportId);
        if (updated == 0) {
            throw BizException.conflict("举报已处理");
        }
        return loadReport(reportId);
    }

    @Transactional
    public ReportDtos.AdminUserItem setUserDisabled(Long userId, boolean disabled, AuthUser admin,
                                                     String note) {
        if (disabled) {
            disableUserInternal(userId, admin);
        } else {
            requireManageableUser(userId, admin);
            int updated = jdbcTemplate.update(
                    "UPDATE `user` SET disabled = 0, updated_at = ? WHERE id = ?", LocalDateTime.now(),
                    userId);
            if (updated == 0) {
                throw BizException.notFound("用户不存在");
            }
        }
        String detail = note == null || note.isBlank()
                ? (disabled ? "管理员禁用用户" : "管理员恢复用户") : note.trim();
        auditService.log(admin, disabled ? "USER_DISABLE" : "USER_ENABLE", "USER", userId, detail);
        return userById(userId);
    }

    public PageResult<ReportDtos.AdminUserItem> listUsers(String keyword, int page, int size) {
        int safePage = Math.max(1, page);
        int safeSize = Math.min(100, Math.max(1, size));
        String normalized = keyword == null ? "" : keyword.trim();
        String where = normalized.isEmpty() ? "" : " WHERE username LIKE ? OR nickname LIKE ?";
        Object[] countParams = normalized.isEmpty() ? new Object[]{} : new Object[]{"%" + normalized + "%", "%" + normalized + "%"};
        Long total = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM `user`" + where, Long.class, countParams);
        List<Object> params = new ArrayList<>();
        if (!normalized.isEmpty()) {
            params.add("%" + normalized + "%");
            params.add("%" + normalized + "%");
        }
        params.add(safeSize);
        params.add((long) (safePage - 1) * safeSize);
        List<ReportDtos.AdminUserItem> rows = jdbcTemplate.query(
                "SELECT id, username, nickname, role, disabled, created_at FROM `user`" + where
                        + " ORDER BY id DESC LIMIT ? OFFSET ?",
                (rs, rowNum) -> new ReportDtos.AdminUserItem(
                        rs.getLong("id"), rs.getString("username"), rs.getString("nickname"),
                        rs.getString("role"), rs.getBoolean("disabled"),
                        rs.getObject("created_at", LocalDateTime.class)),
                params.toArray());
        return new PageResult<>(rows, total == null ? 0 : total, safePage, safeSize);
    }

    public PageResult<ReportDtos.AuditLogItem> auditLogs(int page, int size) {
        return auditService.list(page, size);
    }

    private void disableUserInternal(Long userId, AuthUser admin) {
        requireManageableUser(userId, admin);
        int updated = jdbcTemplate.update(
                "UPDATE `user` SET disabled = 1, updated_at = ? WHERE id = ?", LocalDateTime.now(),
                userId);
        if (updated == 0) {
            throw BizException.notFound("用户不存在");
        }
    }

    private void requireManageableUser(Long userId, AuthUser admin) {
        if (admin.userId().equals(userId)) {
            throw BizException.badRequest("不能操作自己的账号状态");
        }
        UserRow target = jdbcTemplate.query(
                "SELECT id, role FROM `user` WHERE id = ?",
                (rs, rowNum) -> new UserRow(rs.getLong("id"), rs.getString("role")),
                userId).stream().findFirst().orElse(null);
        if (target == null) {
            throw BizException.notFound("用户不存在");
        }
        if ("ADMIN".equals(target.role())) {
            throw BizException.forbidden("不能禁用管理员账号");
        }
    }

    private ReportDtos.AdminUserItem userById(Long userId) {
        return jdbcTemplate.query(
                "SELECT id, username, nickname, role, disabled, created_at FROM `user` WHERE id = ?",
                (rs, rowNum) -> new ReportDtos.AdminUserItem(
                        rs.getLong("id"), rs.getString("username"), rs.getString("nickname"),
                        rs.getString("role"), rs.getBoolean("disabled"),
                        rs.getObject("created_at", LocalDateTime.class)),
                userId).stream().findFirst()
                .orElseThrow(() -> BizException.notFound("用户不存在"));
    }

    private ReportRow loadRow(Long reportId, boolean forUpdate) {
        String sql = "SELECT id, reporter_id, target_type, target_id, reason, status, handler_id, "
                + "handle_note, created_at, handled_at FROM trade_report WHERE id = ?"
                + (forUpdate ? " FOR UPDATE" : "");
        return jdbcTemplate.query(sql, (rs, rowNum) -> new ReportRow(
                        rs.getLong("id"), rs.getLong("reporter_id"), rs.getString("target_type"),
                        rs.getLong("target_id"), rs.getString("reason"), rs.getString("status"),
                        (Long) rs.getObject("handler_id"), rs.getString("handle_note"),
                        rs.getObject("created_at", LocalDateTime.class),
                        rs.getObject("handled_at", LocalDateTime.class)),
                reportId).stream().findFirst()
                .orElseThrow(() -> BizException.notFound("举报不存在"));
    }

    private ReportDtos.ReportItem loadReport(Long reportId) {
        return jdbcTemplate.query(
                "SELECT r.id, r.reporter_id, ru.nickname AS reporter_nickname, r.target_type, "
                        + "r.target_id, r.reason, r.status, r.handler_id, r.handle_note, "
                        + "r.created_at, r.handled_at, "
                        + "CASE WHEN r.target_type = 'PRODUCT' THEN p.title ELSE tu.nickname END AS target_label "
                        + "FROM trade_report r JOIN `user` ru ON ru.id = r.reporter_id "
                        + "LEFT JOIN product p ON r.target_type = 'PRODUCT' AND p.id = r.target_id "
                        + "LEFT JOIN `user` tu ON r.target_type = 'USER' AND tu.id = r.target_id "
                        + "WHERE r.id = ?",
                (rs, rowNum) -> mapReport(rs),
                reportId).stream().findFirst()
                .orElseThrow(() -> BizException.notFound("举报不存在"));
    }

    private ReportDtos.ReportItem mapReport(java.sql.ResultSet rs) throws java.sql.SQLException {
        return new ReportDtos.ReportItem(
                rs.getLong("id"), rs.getLong("reporter_id"), rs.getString("reporter_nickname"),
                rs.getString("target_type"), rs.getLong("target_id"), rs.getString("target_label"),
                rs.getString("reason"), rs.getString("status"), (Long) rs.getObject("handler_id"),
                rs.getString("handle_note"),
                rs.getObject("created_at", LocalDateTime.class),
                rs.getObject("handled_at", LocalDateTime.class));
    }

    private record ReportRow(Long id, Long reporterId, String targetType, Long targetId,
                             String reason, String status, Long handlerId, String handleNote,
                             LocalDateTime createdAt, LocalDateTime handledAt) {
    }

    private record UserRow(Long id, String role) {
    }
}
