package com.campusmarket.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

public final class ProductDtos {

    private ProductDtos() {
    }

    public record ProductCreateRequest(
            @NotBlank(message = "标题不能为空") @Size(max = 100, message = "标题不能超过100个字符") String title,
            @NotBlank(message = "描述不能为空") @Size(max = 5000, message = "描述不能超过5000个字符") String description,
            @NotNull(message = "价格不能为空")
            @DecimalMin(value = "0.01", message = "价格必须大于等于0.01")
            @Digits(integer = 8, fraction = 2, message = "价格格式不正确") BigDecimal price,
            @DecimalMin(value = "0.01", message = "原价必须大于等于0.01")
            @Digits(integer = 8, fraction = 2, message = "原价格式不正确") BigDecimal originalPrice,
            @NotNull(message = "分类不能为空") Long categoryId,
            @NotBlank(message = "成色不能为空")
            @Pattern(regexp = "NEW|LIKE_NEW|GOOD|FAIR", message = "成色取值不正确") String condition,
            @Size(max = 500, message = "封面地址不能超过500个字符") String coverImage) {
    }

    public record ProductUpdateRequest(
            @NotBlank(message = "标题不能为空") @Size(max = 100, message = "标题不能超过100个字符") String title,
            @NotBlank(message = "描述不能为空") @Size(max = 5000, message = "描述不能超过5000个字符") String description,
            @NotNull(message = "价格不能为空")
            @DecimalMin(value = "0.01", message = "价格必须大于等于0.01")
            @Digits(integer = 8, fraction = 2, message = "价格格式不正确") BigDecimal price,
            @DecimalMin(value = "0.01", message = "原价必须大于等于0.01")
            @Digits(integer = 8, fraction = 2, message = "原价格式不正确") BigDecimal originalPrice,
            @NotNull(message = "分类不能为空") Long categoryId,
            @NotBlank(message = "成色不能为空")
            @Pattern(regexp = "NEW|LIKE_NEW|GOOD|FAIR", message = "成色取值不正确") String condition,
            @Size(max = 500, message = "封面地址不能超过500个字符") String coverImage) {
    }

    public record ProductStatusRequest(
            @NotBlank(message = "状态不能为空")
            @Pattern(regexp = "ON_SALE|OFF_SHELF", message = "状态取值不正确") String status) {
    }

    public record CategoryVO(Long id, String name, Integer sort) {
    }

    public record ProductSummary(Long id, String title, BigDecimal price, BigDecimal originalPrice,
                                 String condition, String coverImage, Long categoryId, String categoryName,
                                 String status, LocalDateTime createdAt) {
    }

    public record ProductDetail(Long id, String title, String description, BigDecimal price,
                                BigDecimal originalPrice, String condition, String coverImage,
                                Long categoryId, String categoryName, String status, LocalDateTime createdAt,
                                LocalDateTime updatedAt, Long userId, String sellerNickname, long favoriteCount) {
    }
}
