package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.ReviewDtos;
import com.campusmarket.service.ReviewService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "评价与信用")
@RestController
@RequestMapping("/api")
public class ReviewController {

    private final ReviewService reviewService;

    public ReviewController(ReviewService reviewService) {
        this.reviewService = reviewService;
    }

    @Operation(summary = "查看订单评价（仅买卖双方）")
    @GetMapping("/orders/{orderId}/reviews")
    public Result<List<ReviewDtos.ReviewItem>> list(
            @PathVariable Long orderId) {
        return Result.ok(reviewService.listByOrder(orderId, AuthContext.requireUser()));
    }

    @Operation(summary = "评价已完成订单的交易对方")
    @PostMapping("/orders/{orderId}/reviews")
    public Result<ReviewDtos.ReviewItem> create(
            @PathVariable Long orderId,
            @Valid @RequestBody ReviewDtos.CreateReviewRequest request) {
        return Result.ok(reviewService.create(orderId, request, AuthContext.requireUser()));
    }

    @Operation(summary = "查看用户信用摘要")
    @PublicEndpoint
    @GetMapping("/users/{userId}/credit")
    public Result<ReviewDtos.CreditSummary> credit(@PathVariable Long userId) {
        return Result.ok(reviewService.credit(userId));
    }
}
