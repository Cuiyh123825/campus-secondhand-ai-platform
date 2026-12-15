package com.campusmarket.controller;

import com.campusmarket.common.AuthContext;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.MessageDtos;
import com.campusmarket.service.MessageService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "留言")
@RestController
@RequestMapping("/api/products")
public class MessageController {

    private final MessageService messageService;

    public MessageController(MessageService messageService) {
        this.messageService = messageService;
    }

    @PublicEndpoint
    @Operation(summary = "商品留言树")
    @GetMapping("/{id}/messages")
    public Result<MessageDtos.MessageTree> list(@PathVariable Long id) {
        return Result.ok(messageService.list(id));
    }

    @Operation(summary = "发布留言或回复")
    @PostMapping("/{id}/messages")
    public Result<MessageDtos.MessageCreated> create(
            @PathVariable Long id,
            @Valid @RequestBody MessageDtos.MessageCreateRequest request) {
        return Result.ok(messageService.create(id, request, AuthContext.requireUser().userId()));
    }
}
