package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.RequireAdmin;
import com.campusmarket.common.Result;
import com.campusmarket.dto.ReportDtos;
import com.campusmarket.service.ReportService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "管理端运营")
@RequireAdmin
@RestController
@RequestMapping("/api/admin")
public class AdminModerationController {

    private final ReportService reportService;

    public AdminModerationController(ReportService reportService) {
        this.reportService = reportService;
    }

    @Operation(summary = "查看举报列表")
    @GetMapping("/reports")
    public Result<PageResult<ReportDtos.ReportItem>> reports(
            @RequestParam(required = false) String status,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size) {
        return Result.ok(reportService.list(status, page, size));
    }

    @Operation(summary = "处理举报")
    @PostMapping("/reports/{id}/resolve")
    public Result<ReportDtos.ReportItem> resolve(
            @PathVariable Long id,
            @Valid @RequestBody ReportDtos.ResolveReportRequest request) {
        return Result.ok(reportService.resolve(id, request, AuthContext.requireUser()));
    }

    @Operation(summary = "查看用户列表")
    @GetMapping("/users")
    public Result<PageResult<ReportDtos.AdminUserItem>> users(
            @RequestParam(required = false) String keyword,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size) {
        return Result.ok(reportService.listUsers(keyword, page, size));
    }

    @Operation(summary = "禁用用户")
    @PostMapping("/users/{id}/disable")
    public Result<ReportDtos.AdminUserItem> disableUser(
            @PathVariable Long id,
            @RequestBody(required = false) ReportDtos.UserStatusRequest request) {
        return Result.ok(reportService.setUserDisabled(id, true, AuthContext.requireUser(),
                request == null ? null : request.note()));
    }

    @Operation(summary = "恢复用户")
    @PostMapping("/users/{id}/enable")
    public Result<ReportDtos.AdminUserItem> enableUser(
            @PathVariable Long id,
            @RequestBody(required = false) ReportDtos.UserStatusRequest request) {
        return Result.ok(reportService.setUserDisabled(id, false, AuthContext.requireUser(),
                request == null ? null : request.note()));
    }

    @Operation(summary = "查看管理员审计日志")
    @GetMapping("/audit-logs")
    public Result<PageResult<ReportDtos.AuditLogItem>> auditLogs(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size) {
        return Result.ok(reportService.auditLogs(page, size));
    }
}
