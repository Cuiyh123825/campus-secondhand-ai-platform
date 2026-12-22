package com.campusmarket.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public final class OrderDtos {

    private OrderDtos() {
    }

    public record CreateOrderRequest(
            @NotNull(message = "商品不能为空") Long productId,
            @Size(max = 200, message = "面交地点不能超过200个字符") String meetPlace,
            LocalDateTime meetTime,
            @Size(max = 500, message = "买家留言不能超过500个字符") String buyerNote) {
    }

    public record CancelRequest(
            @NotBlank(message = "取消原因不能为空")
            @Size(max = 500, message = "取消原因不能超过500个字符") String reason) {
    }

    public record ResolveRequest(
            @NotBlank(message = "处理动作不能为空") String action,
            @NotBlank(message = "处理原因不能为空")
            @Size(max = 500, message = "处理原因不能超过500个字符") String reason) {
    }

    public record SendMessageRequest(
            @NotBlank(message = "消息不能为空")
            @Size(max = 500, message = "消息不能超过500个字符") String content) {
    }

    public record OrderHistoryItem(String fromStatus, String toStatus, String operatorRole,
                                   String reason, LocalDateTime createdAt) {
    }

    public record OrderSummary(Long id, String orderNo, Long productId, String productTitle,
                               BigDecimal productPrice, String productCondition, String productCover,
                               Long buyerId, String buyerNickname, Long sellerId, String sellerNickname,
                               String status, String role, LocalDateTime expiresAt, LocalDateTime createdAt) {
    }

    public record OrderDetail(Long id, String orderNo, Long productId, String productTitle,
                              BigDecimal productPrice, String productCondition, String productCover,
                              Long buyerId, String buyerNickname, Long sellerId, String sellerNickname,
                              String status, String meetPlace, LocalDateTime meetTime, String buyerNote,
                              String cancelReason, LocalDateTime expiresAt, LocalDateTime createdAt,
                              LocalDateTime updatedAt, List<String> allowedActions,
                              List<OrderHistoryItem> history) {
    }

    public record OrderMessage(Long id, Long orderId, Long senderId, String senderNickname,
                               String content, LocalDateTime createdAt) {
    }

    public record NotificationItem(Long id, String type, String title, String content,
                                   String relatedType, Long relatedId, boolean read,
                                   LocalDateTime readAt, LocalDateTime createdAt) {
    }

    public record UnreadCount(long count) {
    }
}
