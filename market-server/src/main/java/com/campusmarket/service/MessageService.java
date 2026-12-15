package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campusmarket.common.BizException;
import com.campusmarket.dto.MessageDtos;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.ProductMessage;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.ProductMapper;
import com.campusmarket.mapper.ProductMessageMapper;
import com.campusmarket.mapper.UserMapper;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;

@Service
public class MessageService {

    private final ProductMessageMapper messageMapper;
    private final ProductMapper productMapper;
    private final UserMapper userMapper;
    private final DfaFilter dfaFilter;

    public MessageService(ProductMessageMapper messageMapper, ProductMapper productMapper,
                          UserMapper userMapper, DfaFilter dfaFilter) {
        this.messageMapper = messageMapper;
        this.productMapper = productMapper;
        this.userMapper = userMapper;
        this.dfaFilter = dfaFilter;
    }

    public MessageDtos.MessageTree list(Long productId) {
        requireOnSale(productId);
        List<ProductMessage> messages = messageMapper.selectList(new LambdaQueryWrapper<ProductMessage>()
                .eq(ProductMessage::getProductId, productId)
                .orderByAsc(ProductMessage::getCreatedAt).orderByAsc(ProductMessage::getId));
        Set<Long> userIds = messages.stream()
                .flatMap(message -> java.util.stream.Stream.of(message.getUserId(), message.getReplyToUserId()))
                .filter(id -> id != null)
                .collect(Collectors.toSet());
        Map<Long, String> nicknames = loadNicknames(userIds);
        Map<Long, List<ProductMessage>> childrenByRoot = messages.stream()
                .filter(message -> message.getRootId() != null && message.getRootId() != 0L)
                .collect(Collectors.groupingBy(ProductMessage::getRootId));
        List<MessageDtos.MessageRoot> roots = new ArrayList<>();
        for (ProductMessage message : messages) {
            if (message.getRootId() == null || message.getRootId() == 0L) {
                List<MessageDtos.MessageChild> children = childrenByRoot
                        .getOrDefault(message.getId(), List.of()).stream()
                        .map(child -> new MessageDtos.MessageChild(
                                child.getId(), child.getProductId(), child.getUserId(),
                                nicknames.get(child.getUserId()), child.getRootId(),
                                child.getReplyToUserId(), nicknames.get(child.getReplyToUserId()),
                                child.getContent(), child.getCreatedAt()))
                        .toList();
                roots.add(new MessageDtos.MessageRoot(
                        message.getId(), message.getProductId(), message.getUserId(),
                        nicknames.get(message.getUserId()), message.getContent(),
                        message.getCreatedAt(), children));
            }
        }
        return new MessageDtos.MessageTree(roots);
    }

    public MessageDtos.MessageCreated create(Long productId, MessageDtos.MessageCreateRequest request,
                                             Long userId) {
        requireOnSale(productId);
        String content = request.content() == null ? "" : request.content().trim();
        if (content.isEmpty() || content.length() > 500) {
            throw BizException.badRequest("留言内容应为1-500个字符");
        }
        if (dfaFilter.contains(content)) {
            throw BizException.sensitive("内容包含敏感词");
        }
        long rootId = 0L;
        if (request.rootId() != null && request.rootId() != 0L) {
            ProductMessage target = messageMapper.selectById(request.rootId());
            if (target == null || !productId.equals(target.getProductId())) {
                throw BizException.badRequest("回复的留言不存在");
            }
            rootId = target.getRootId() == null || target.getRootId() == 0L
                    ? target.getId() : target.getRootId();
            ProductMessage root = messageMapper.selectById(rootId);
            if (root == null || !productId.equals(root.getProductId())
                    || (root.getRootId() != null && root.getRootId() != 0L)) {
                throw BizException.badRequest("根留言不存在");
            }
        }
        Long replyToUserId = request.replyToUserId();
        if (replyToUserId != null && userMapper.selectById(replyToUserId) == null) {
            throw BizException.badRequest("回复的用户不存在");
        }
        ProductMessage message = new ProductMessage();
        message.setProductId(productId);
        message.setUserId(userId);
        message.setRootId(rootId);
        message.setReplyToUserId(replyToUserId);
        message.setContent(content);
        LocalDateTime now = LocalDateTime.now();
        message.setCreatedAt(now);
        messageMapper.insert(message);
        return new MessageDtos.MessageCreated(message.getId(), productId, userId, rootId,
                replyToUserId, content, now);
    }

    private Map<Long, String> loadNicknames(Set<Long> userIds) {
        if (userIds.isEmpty()) {
            return Map.of();
        }
        return userMapper.selectBatchIds(userIds).stream()
                .collect(Collectors.toMap(User::getId, User::getNickname, (left, right) -> left));
    }

    private void requireOnSale(Long productId) {
        Product product = productId == null ? null : productMapper.selectById(productId);
        if (product == null || !"ON_SALE".equals(product.getStatus())) {
            throw BizException.notFound("商品不存在或已下架");
        }
    }
}
