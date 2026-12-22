package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.Result;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.service.NotificationService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "站内通知")
@RestController
@RequestMapping("/api/notifications")
public class NotificationController {

    private final NotificationService notificationService;

    public NotificationController(NotificationService notificationService) {
        this.notificationService = notificationService;
    }

    @Operation(summary = "通知列表")
    @GetMapping
    public Result<PageResult<OrderDtos.NotificationItem>> list(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size) {
        return Result.ok(notificationService.list(AuthContext.requireUser().userId(), page, size));
    }

    @Operation(summary = "未读通知数")
    @GetMapping("/unread-count")
    public Result<OrderDtos.UnreadCount> unreadCount() {
        return Result.ok(new OrderDtos.UnreadCount(
                notificationService.unreadCount(AuthContext.requireUser().userId())));
    }

    @Operation(summary = "标记单条通知已读")
    @PostMapping("/{id}/read")
    public Result<Void> markRead(@PathVariable Long id) {
        notificationService.markRead(id, AuthContext.requireUser().userId());
        return Result.ok(null);
    }

    @Operation(summary = "全部标记已读")
    @PostMapping("/read-all")
    public Result<Void> markAllRead() {
        notificationService.markAllRead(AuthContext.requireUser().userId());
        return Result.ok(null);
    }
}
