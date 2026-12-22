package com.campusmarket.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

public final class ReviewDtos {

    private ReviewDtos() {
    }

    public record CreateReviewRequest(
            @NotNull(message = "评分不能为空")
            @Min(value = 1, message = "评分必须为1到5")
            @Max(value = 5, message = "评分必须为1到5") Integer rating,
            @Size(max = 500, message = "评价内容不能超过500个字符") String content) {
    }

    public record ReviewItem(Long id, Long orderId, Long reviewerId, String reviewerNickname,
                             Long revieweeId, String revieweeNickname, String reviewerRole,
                             int rating, String content, LocalDateTime createdAt) {
    }

    public record CreditSummary(Long userId, String nickname, long reviewCount,
                                BigDecimal averageRating, long positiveCount,
                                BigDecimal positiveRate, long completedOrderCount) {
    }
}
