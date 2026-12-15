package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.campusmarket.common.BizException;
import com.campusmarket.dto.MessageDtos;
import com.campusmarket.entity.Product;
import com.campusmarket.entity.ProductMessage;
import com.campusmarket.entity.User;
import com.campusmarket.mapper.ProductMapper;
import com.campusmarket.mapper.ProductMessageMapper;
import com.campusmarket.mapper.UserMapper;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class MessageServiceTest {

    private ProductMessageMapper messageMapper;
    private ProductMapper productMapper;
    private UserMapper userMapper;
    private DfaFilter dfaFilter;
    private MessageService messageService;

    @BeforeEach
    void setUp() {
        messageMapper = mock(ProductMessageMapper.class);
        productMapper = mock(ProductMapper.class);
        userMapper = mock(UserMapper.class);
        dfaFilter = mock(DfaFilter.class);
        messageService = new MessageService(messageMapper, productMapper, userMapper, dfaFilter);
    }

    @Test
    void listBuildsRootsAndChildrenWithNicknames() {
        when(productMapper.selectById(5L)).thenReturn(product());
        ProductMessage root = message(1L, 5L, 2L, 0L, null, "根留言");
        ProductMessage child = message(2L, 5L, 3L, 1L, 2L, "子回复");
        ProductMessage secondRoot = message(3L, 5L, 4L, 0L, null, "另一条");
        when(messageMapper.selectList(any())).thenReturn(List.of(root, child, secondRoot));
        when(userMapper.selectBatchIds(any())).thenReturn(List.of(
                user(2L, "卖家"), user(3L, "买家"), user(4L, "路人")));

        MessageDtos.MessageTree tree = messageService.list(5L);

        assertEquals(2, tree.roots().size());
        assertEquals("卖家", tree.roots().get(0).nickname());
        assertEquals(1, tree.roots().get(0).children().size());
        assertEquals("子回复", tree.roots().get(0).children().get(0).content());
        assertEquals("买家", tree.roots().get(0).children().get(0).nickname());
        assertEquals("卖家", tree.roots().get(0).children().get(0).replyToNickname());
    }

    @Test
    void createRejectsSensitiveContent() {
        when(productMapper.selectById(5L)).thenReturn(product());
        when(dfaFilter.contains("bad")).thenReturn(true);

        BizException exception = assertThrows(BizException.class,
                () -> messageService.create(5L, new MessageDtos.MessageCreateRequest("bad", null, null), 2L));

        assertEquals(40001, exception.getCode());
        verify(messageMapper, never()).insert(any(ProductMessage.class));
    }

    @Test
    void createRootMessageWithZeroRootId() {
        when(productMapper.selectById(5L)).thenReturn(product());
        when(dfaFilter.contains("你好")).thenReturn(false);
        doAnswer(invocation -> {
            ProductMessage message = invocation.getArgument(0);
            message.setId(9L);
            return 1;
        }).when(messageMapper).insert(any(ProductMessage.class));

        MessageDtos.MessageCreated created = messageService.create(5L,
                new MessageDtos.MessageCreateRequest("你好", null, null), 2L);

        assertEquals(9L, created.id());
        assertEquals(0L, created.rootId());
    }

    @Test
    void replyToChildNormalizesRootIdToRoot() {
        when(productMapper.selectById(5L)).thenReturn(product());
        when(dfaFilter.contains("回复")).thenReturn(false);
        when(messageMapper.selectById(2L)).thenReturn(message(2L, 5L, 3L, 1L, 2L, "子回复"));
        when(messageMapper.selectById(1L)).thenReturn(message(1L, 5L, 2L, 0L, null, "根留言"));
        when(userMapper.selectById(2L)).thenReturn(user(2L, "卖家"));
        doAnswer(invocation -> {
            ProductMessage message = invocation.getArgument(0);
            message.setId(10L);
            return 1;
        }).when(messageMapper).insert(any(ProductMessage.class));

        MessageDtos.MessageCreated created = messageService.create(5L,
                new MessageDtos.MessageCreateRequest("回复", 2L, 2L), 3L);

        assertEquals(1L, created.rootId());
        assertEquals(2L, created.replyToUserId());
    }

    @Test
    void replyRejectsMessageFromAnotherProduct() {
        when(productMapper.selectById(5L)).thenReturn(product());
        when(messageMapper.selectById(2L)).thenReturn(message(2L, 6L, 3L, 1L, null, "别处"));

        BizException exception = assertThrows(BizException.class,
                () -> messageService.create(5L,
                        new MessageDtos.MessageCreateRequest("回复", 2L, null), 3L));

        assertEquals(40000, exception.getCode());
    }

    private Product product() {
        Product product = new Product();
        product.setId(5L);
        product.setStatus("ON_SALE");
        product.setDeleted(0);
        return product;
    }

    private ProductMessage message(Long id, Long productId, Long userId, Long rootId,
                                   Long replyToUserId, String content) {
        ProductMessage message = new ProductMessage();
        message.setId(id);
        message.setProductId(productId);
        message.setUserId(userId);
        message.setRootId(rootId);
        message.setReplyToUserId(replyToUserId);
        message.setContent(content);
        message.setCreatedAt(LocalDateTime.now());
        return message;
    }

    private User user(Long id, String nickname) {
        User user = new User();
        user.setId(id);
        user.setUsername("u" + id);
        user.setNickname(nickname);
        user.setRole("USER");
        return user;
    }
}
