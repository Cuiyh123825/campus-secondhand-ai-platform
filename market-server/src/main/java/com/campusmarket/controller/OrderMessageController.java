package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.Result;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.service.OrderMessageService;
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

@Tag(name = "订单会话")
@RestController
@RequestMapping("/api/orders")
public class OrderMessageController {

    private final OrderMessageService messageService;

    public OrderMessageController(OrderMessageService messageService) {
        this.messageService = messageService;
    }

    @Operation(summary = "订单双方会话")
    @GetMapping("/{id}/messages")
    public Result<PageResult<OrderDtos.OrderMessage>> list(
            @PathVariable Long id,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "50") int size) {
        return Result.ok(messageService.list(id, AuthContext.requireUser().userId(), page, size));
    }

    @Operation(summary = "发送订单消息")
    @PostMapping("/{id}/messages")
    public Result<OrderDtos.OrderMessage> send(
            @PathVariable Long id, @Valid @RequestBody OrderDtos.SendMessageRequest request) {
        return Result.ok(messageService.send(id, request, AuthContext.requireUser().userId()));
    }
}
