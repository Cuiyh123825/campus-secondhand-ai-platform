package com.campusmarket.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.time.LocalDateTime;

public final class ReportDtos {

    private ReportDtos() {
    }

    public record CreateReportRequest(
            @NotBlank(message = "举报对象类型不能为空")
            @Pattern(regexp = "PRODUCT|USER", message = "举报对象类型只能是 PRODUCT 或 USER")
            String targetType,
            @NotNull(message = "举报对象不能为空") Long targetId,
            @NotBlank(message = "举报原因不能为空")
            @Size(max = 500, message = "举报原因不能超过500个字符") String reason) {
    }

    public record ResolveReportRequest(
            @NotBlank(message = "处理动作不能为空")
            @Pattern(regexp = "DISMISS|TAKE_DOWN_PRODUCT|DISABLE_USER",
                    message = "处理动作只能是 DISMISS、TAKE_DOWN_PRODUCT 或 DISABLE_USER")
            String action,
            @Size(max = 500, message = "处理说明不能超过500个字符") String note) {
    }

    public record UserStatusRequest(
            @Size(max = 500, message = "处理说明不能超过500个字符") String note) {
    }

    public record ReportItem(
            Long id,
            Long reporterId,
            String reporterNickname,
            String targetType,
            Long targetId,
            String targetLabel,
            String reason,
            String status,
            Long handlerId,
            String handleNote,
            LocalDateTime createdAt,
            LocalDateTime handledAt) {
    }

    public record AdminUserItem(
            Long id,
            String username,
            String nickname,
            String role,
            Boolean disabled,
            LocalDateTime createdAt) {
    }

    public record AuditLogItem(
            Long id,
            Long adminId,
            String adminName,
            String action,
            String targetType,
            Long targetId,
            String detail,
            LocalDateTime createdAt) {
    }
}
