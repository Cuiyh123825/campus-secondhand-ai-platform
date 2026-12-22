package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.AuthUser;
import com.campusmarket.common.PageResult;
import com.campusmarket.common.Result;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.service.OrderService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "交易订单")
@RestController
@RequestMapping("/api/orders")
public class OrderController {

    private final OrderService orderService;

    public OrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    @Operation(summary = "创建购买申请/预定")
    @PostMapping
    public Result<OrderDtos.OrderDetail> create(
            @Valid @RequestBody OrderDtos.CreateOrderRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.create(request, AuthContext.requireUser(), key));
    }

    @Operation(summary = "我的买入或卖出订单")
    @GetMapping
    public Result<PageResult<OrderDtos.OrderSummary>> list(
            @RequestParam(defaultValue = "BUYER") String role,
            @RequestParam(required = false) String status,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size) {
        return Result.ok(orderService.list(AuthContext.requireUser().userId(), role, status, page, size));
    }

    @Operation(summary = "订单详情")
    @GetMapping("/{id}")
    public Result<OrderDtos.OrderDetail> detail(@PathVariable Long id) {
        return Result.ok(orderService.getDetail(id, AuthContext.requireUser()));
    }

    @Operation(summary = "卖家接受订单")
    @PostMapping("/{id}/accept")
    public Result<OrderDtos.OrderDetail> accept(
            @PathVariable Long id,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.accept(id, AuthContext.requireUser(), key));
    }

    @Operation(summary = "买家或卖家取消订单")
    @PostMapping("/{id}/cancel")
    public Result<OrderDtos.OrderDetail> cancel(
            @PathVariable Long id, @Valid @RequestBody OrderDtos.CancelRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.cancel(id, request, AuthContext.requireUser(), key));
    }

    @Operation(summary = "卖家标记已面交")
    @PostMapping("/{id}/handover")
    public Result<OrderDtos.OrderDetail> handover(
            @PathVariable Long id,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.handover(id, AuthContext.requireUser(), key));
    }

    @Operation(summary = "买家确认完成")
    @PostMapping("/{id}/complete")
    public Result<OrderDtos.OrderDetail> complete(
            @PathVariable Long id,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.complete(id, AuthContext.requireUser(), key));
    }
}
