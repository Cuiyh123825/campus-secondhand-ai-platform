package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.RequireAdmin;
import com.campusmarket.common.Result;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.service.OrderService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "管理端订单")
@RestController
@RequestMapping("/api/admin/orders")
public class AdminOrderController {

    private final OrderService orderService;

    public AdminOrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    @RequireAdmin
    @Operation(summary = "管理员强制完成或取消订单")
    @PostMapping("/{id}/resolve")
    public Result<OrderDtos.OrderDetail> resolve(
            @PathVariable Long id,
            @Valid @RequestBody OrderDtos.ResolveRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        return Result.ok(orderService.resolve(id, request, AuthContext.requireUser(), key));
    }
}
