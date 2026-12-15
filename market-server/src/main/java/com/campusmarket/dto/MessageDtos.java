package com.campusmarket.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.time.LocalDateTime;
import java.util.List;

public final class MessageDtos {

    private MessageDtos() {
    }

    public record MessageCreateRequest(
            @NotBlank(message = "留言内容不能为空") @Size(max = 500, message = "留言不能超过500个字符") String content,
            Long rootId,
            Long replyToUserId) {
    }

    public record MessageChild(Long id, Long productId, Long userId, String nickname, Long rootId,
                               Long replyToUserId, String replyToNickname, String content,
                               LocalDateTime createdAt) {
    }

    public record MessageRoot(Long id, Long productId, Long userId, String nickname, String content,
                              LocalDateTime createdAt, List<MessageChild> children) {
    }

    public record MessageTree(List<MessageRoot> roots) {
    }

    public record MessageCreated(Long id, Long productId, Long userId, Long rootId, Long replyToUserId,
                                 String content, LocalDateTime createdAt) {
    }
}
