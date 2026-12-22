package com.campusmarket.service;

import com.campusmarket.common.AuthUser;
import com.campusmarket.common.BizException;
import com.campusmarket.common.OrderStatus;
import com.campusmarket.common.PageResult;
import com.campusmarket.dto.OrderDtos;
import com.campusmarket.entity.Product;
import com.campusmarket.mapper.ProductMapper;
import com.campusmarket.mapper.UserMapper;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Supplier;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@Service
public class OrderService {

    private static final Set<String> ALL_STATUSES = Set.of(
            OrderStatus.PENDING_SELLER, OrderStatus.CONFIRMED, OrderStatus.HANDED_OVER,
            OrderStatus.COMPLETED, OrderStatus.CANCELLED, OrderStatus.EXPIRED);
    private static final DateTimeFormatter ORDER_TIME = DateTimeFormatter.ofPattern("yyyyMMddHHmmss");

    private final JdbcTemplate jdbcTemplate;
    private final ProductMapper productMapper;
    private final UserMapper userMapper;
    private final NotificationService notificationService;
    private final ProductCacheService cacheService;
    private final ObjectMapper objectMapper;
    private final RateLimitService rateLimitService;

    public OrderService(JdbcTemplate jdbcTemplate, ProductMapper productMapper, UserMapper userMapper,
                        NotificationService notificationService, ProductCacheService cacheService,
                        ObjectMapper objectMapper, RateLimitService rateLimitService) {
        this.jdbcTemplate = jdbcTemplate;
        this.productMapper = productMapper;
        this.userMapper = userMapper;
        this.notificationService = notificationService;
        this.cacheService = cacheService;
        this.objectMapper = objectMapper;
        this.rateLimitService = rateLimitService;
    }

    public PageResult<OrderDtos.OrderSummary> list(Long userId, String role, String status, int page, int size) {
        validatePage(page, size);
        String normalizedRole = normalizeRole(role);
        String normalizedStatus = normalizeFilterStatus(status);
        String ownerColumn = "BUYER".equals(normalizedRole) ? "o.buyer_id = ?" : "o.seller_id = ?";
        List<Object> args = new ArrayList<>();
        args.add(userId);
        StringBuilder where = new StringBuilder(" WHERE ").append(ownerColumn);
        if (normalizedStatus != null) {
            where.append(" AND o.status = ?");
            args.add(normalizedStatus);
        }
        Long total = jdbcTemplate.queryForObject("SELECT COUNT(*) FROM trade_order o" + where,
                Long.class, args.toArray());
        List<Object> pageArgs = new ArrayList<>(args);
        pageArgs.add(size);
        pageArgs.add((long) (page - 1) * size);
        List<OrderDtos.OrderSummary> records = jdbcTemplate.query(
                "SELECT o.*, bu.nickname buyer_nickname, su.nickname seller_nickname FROM trade_order o "
                        + "LEFT JOIN `user` bu ON bu.id = o.buyer_id "
                        + "LEFT JOIN `user` su ON su.id = o.seller_id"
                        + where + " ORDER BY o.created_at DESC, o.id DESC LIMIT ? OFFSET ?",
                (rs, rowNum) -> {
                    OrderRow order = mapOrder(rs);
                    return new OrderDtos.OrderSummary(order.id(), order.orderNo(), order.productId(),
                            order.productTitle(), order.productPrice(), order.productCondition(),
                            order.productCover(), order.buyerId(), order.buyerNickname(), order.sellerId(),
                            order.sellerNickname(), order.status(), normalizedRole, order.expiresAt(),
                            order.createdAt());
                }, pageArgs.toArray());
        return new PageResult<>(records, total == null ? 0L : total, page, size);
    }

    public OrderDtos.OrderDetail getDetail(Long id, AuthUser viewer) {
        OrderRow order = requireOrder(id);
        if (!viewer.isAdmin() && !isParticipant(order, viewer.userId())) {
            throw BizException.notFound("订单不存在");
        }
        return buildDetail(order, viewer);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail create(OrderDtos.CreateOrderRequest request, AuthUser actor, String key) {
        Long userId = actor.userId();
        Long productId = request.productId();
        String meetPlace = trimToNull(request.meetPlace(), 200, "面交地点");
        String buyerNote = trimToNull(request.buyerNote(), 500, "买家留言");
        LocalDateTime meetTime = request.meetTime();
        LocalDateTime now = LocalDateTime.now();
        if (meetTime != null && !meetTime.isAfter(now)) {
            throw BizException.badRequest("面交时间必须晚于当前时间");
        }
        String hash = hash("ORDER_CREATE", productId, meetPlace, meetTime, buyerNote);
        return executeIdempotent(userId, "ORDER_CREATE", key, hash, OrderDtos.OrderDetail.class,
                () -> doCreate(userId, productId, meetPlace, meetTime, buyerNote, actor));
    }

    private OrderDtos.OrderDetail doCreate(Long userId, Long productId, String meetPlace,
                                           LocalDateTime meetTime, String buyerNote, AuthUser actor) {
        rateLimitService.check("ratelimit:order:create:" + userId, 20, Duration.ofMinutes(10));
        Product product = productMapper.selectById(productId);
        if (product == null || !"ON_SALE".equals(product.getStatus())) {
            throw BizException.conflict("商品已下架或已被其他买家预定");
        }
        if (product.getUserId().equals(userId)) {
            throw BizException.badRequest("不能购买自己发布的商品");
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE product SET status = 'RESERVED', updated_at = ? "
                        + "WHERE id = ? AND deleted = 0 AND status = 'ON_SALE'",
                now, productId);
        if (updated != 1) {
            throw BizException.conflict("商品已被其他买家预定或已下架");
        }
        String orderNo = "CM" + now.format(ORDER_TIME)
                + UUID.randomUUID().toString().replace("-", "").substring(0, 8).toUpperCase(Locale.ROOT);
        jdbcTemplate.update("INSERT INTO trade_order (order_no, product_id, buyer_id, seller_id, "
                        + "product_title, product_price, product_condition, product_cover, status, "
                        + "meet_place, meet_time, buyer_note, expires_at, created_at, updated_at) "
                        + "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                orderNo, productId, userId, product.getUserId(), product.getTitle(), product.getPrice(),
                product.getItemCondition(), product.getCoverImage(), OrderStatus.PENDING_SELLER,
                meetPlace, meetTime, buyerNote, now.plusHours(24), now, now);
        Long orderId = jdbcTemplate.queryForObject("SELECT LAST_INSERT_ID()", Long.class);
        if (orderId == null) {
            throw BizException.internal("创建订单失败");
        }
        insertHistory(orderId, null, OrderStatus.PENDING_SELLER, userId, "BUYER", "买家发起购买", now);
        notificationService.notify(product.getUserId(), "ORDER_CREATED", "新的购买申请",
                truncate("买家对《" + product.getTitle() + "》发起购买，请在 24 小时内处理。", 500),
                "ORDER", orderId);
        evictProductAfterCommit(productId);
        return buildDetail(requireOrder(orderId), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail accept(Long id, AuthUser actor, String key) {
        String hash = hash("ORDER_ACCEPT", id);
        return executeIdempotent(actor.userId(), "ORDER_ACCEPT:" + id, key, hash, OrderDtos.OrderDetail.class,
                () -> doAccept(id, actor));
    }

    private OrderDtos.OrderDetail doAccept(Long id, AuthUser actor) {
        OrderRow order = requireOrder(id);
        requireSeller(order, actor);
        if (!OrderStatus.PENDING_SELLER.equals(order.status())) {
            throw BizException.conflict("当前订单不能接受");
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, accepted_at = ?, "
                        + "expires_at = ?, version = version + 1 WHERE id = ? AND status = ? AND expires_at > ?",
                OrderStatus.CONFIRMED, now, now.plusDays(7), id, OrderStatus.PENDING_SELLER, now);
        if (updated != 1) {
            throw BizException.conflict("订单已过期或状态已变化");
        }
        insertHistory(id, OrderStatus.PENDING_SELLER, OrderStatus.CONFIRMED, actor.userId(), "SELLER",
                "卖家接受订单", now);
        notificationService.notify(order.buyerId(), "ORDER_ACCEPTED", "卖家已接受订单",
                truncate("《" + order.productTitle() + "》的订单已被卖家接受，请按时线下面交并在完成后确认。", 500),
                "ORDER", id);
        return buildDetail(requireOrder(id), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail cancel(Long id, OrderDtos.CancelRequest request, AuthUser actor, String key) {
        String reason = trimToNull(request.reason(), 500, "取消原因");
        if (reason == null) {
            throw BizException.badRequest("取消原因不能为空");
        }
        String hash = hash("ORDER_CANCEL", id, reason);
        return executeIdempotent(actor.userId(), "ORDER_CANCEL:" + id, key, hash, OrderDtos.OrderDetail.class,
                () -> doCancel(id, actor, reason));
    }

    private OrderDtos.OrderDetail doCancel(Long id, AuthUser actor, String reason) {
        OrderRow order = requireOrder(id);
        if (!isParticipant(order, actor.userId())) {
            throw BizException.notFound("订单不存在");
        }
        if (!OrderStatus.PENDING_SELLER.equals(order.status())
                && !OrderStatus.CONFIRMED.equals(order.status())) {
            throw BizException.conflict("当前订单不能取消");
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, cancel_reason = ?, "
                        + "cancelled_at = ?, version = version + 1 WHERE id = ? AND status IN (?, ?)",
                OrderStatus.CANCELLED, reason, now, id, OrderStatus.PENDING_SELLER, OrderStatus.CONFIRMED);
        if (updated != 1) {
            throw BizException.conflict("订单状态已变化");
        }
        releaseProduct(order.productId(), now);
        insertHistory(id, order.status(), OrderStatus.CANCELLED, actor.userId(),
                actor.userId().equals(order.buyerId()) ? "BUYER" : "SELLER", reason, now);
        Long notifyUser = actor.userId().equals(order.buyerId()) ? order.sellerId() : order.buyerId();
        notificationService.notify(notifyUser, "ORDER_CANCELLED", "订单已取消",
                truncate("《" + order.productTitle() + "》的订单已取消：" + reason, 500), "ORDER", id);
        evictProductAfterCommit(order.productId());
        return buildDetail(requireOrder(id), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail handover(Long id, AuthUser actor, String key) {
        String hash = hash("ORDER_HANDOVER", id);
        return executeIdempotent(actor.userId(), "ORDER_HANDOVER:" + id, key, hash,
                OrderDtos.OrderDetail.class, () -> doHandover(id, actor));
    }

    private OrderDtos.OrderDetail doHandover(Long id, AuthUser actor) {
        OrderRow order = requireOrder(id);
        requireSeller(order, actor);
        if (!OrderStatus.CONFIRMED.equals(order.status())) {
            throw BizException.conflict("当前订单不能标记面交");
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, handed_over_at = ?, "
                        + "expires_at = NULL, version = version + 1 WHERE id = ? AND status = ? AND expires_at > ?",
                OrderStatus.HANDED_OVER, now, id, OrderStatus.CONFIRMED, now);
        if (updated != 1) {
            throw BizException.conflict("订单已过期或状态已变化");
        }
        insertHistory(id, OrderStatus.CONFIRMED, OrderStatus.HANDED_OVER, actor.userId(), "SELLER",
                "卖家标记已面交", now);
        notificationService.notify(order.buyerId(), "ORDER_HANDED_OVER", "卖家已标记面交",
                truncate("《" + order.productTitle() + "》已标记面交，请确认收货/成交。", 500), "ORDER", id);
        return buildDetail(requireOrder(id), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail complete(Long id, AuthUser actor, String key) {
        String hash = hash("ORDER_COMPLETE", id);
        return executeIdempotent(actor.userId(), "ORDER_COMPLETE:" + id, key, hash,
                OrderDtos.OrderDetail.class, () -> doComplete(id, actor));
    }

    private OrderDtos.OrderDetail doComplete(Long id, AuthUser actor) {
        OrderRow order = requireOrder(id);
        if (!actor.userId().equals(order.buyerId())) {
            throw BizException.forbidden("只有买家可以确认完成");
        }
        if (!OrderStatus.HANDED_OVER.equals(order.status())) {
            throw BizException.conflict("当前订单不能确认完成");
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, completed_at = ?, "
                        + "version = version + 1 WHERE id = ? AND status = ?",
                OrderStatus.COMPLETED, now, id, OrderStatus.HANDED_OVER);
        if (updated != 1) {
            throw BizException.conflict("订单状态已变化");
        }
        sellProduct(order.productId(), now);
        insertHistory(id, OrderStatus.HANDED_OVER, OrderStatus.COMPLETED, actor.userId(), "BUYER",
                "买家确认完成", now);
        notificationService.notify(order.sellerId(), "ORDER_COMPLETED", "交易已完成",
                truncate("《" + order.productTitle() + "》的订单已由买家确认完成。", 500), "ORDER", id);
        evictProductAfterCommit(order.productId());
        return buildDetail(requireOrder(id), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public OrderDtos.OrderDetail resolve(Long id, OrderDtos.ResolveRequest request, AuthUser actor, String key) {
        if (!actor.isAdmin()) {
            throw BizException.forbidden("无权限");
        }
        String action = request.action() == null ? "" : request.action().trim().toUpperCase(Locale.ROOT);
        if (!"COMPLETE".equals(action) && !"CANCEL".equals(action)) {
            throw BizException.badRequest("处理动作不正确");
        }
        String reason = trimToNull(request.reason(), 500, "处理原因");
        if (reason == null) {
            throw BizException.badRequest("处理原因不能为空");
        }
        String hash = hash("ADMIN_RESOLVE", id, action, reason);
        return executeIdempotent(actor.userId(), "ADMIN_RESOLVE:" + id, key, hash,
                OrderDtos.OrderDetail.class, () -> doResolve(id, action, reason, actor));
    }

    private OrderDtos.OrderDetail doResolve(Long id, String action, String reason, AuthUser actor) {
        OrderRow order = requireOrder(id);
        if (isParticipant(order, actor.userId())) {
            throw BizException.badRequest("管理员不能处理自己的订单");
        }
        if (order.status() == null || OrderStatus.isTerminal(order.status())) {
            throw BizException.conflict("订单已结束");
        }
        LocalDateTime now = LocalDateTime.now();
        String target = "COMPLETE".equals(action) ? OrderStatus.COMPLETED : OrderStatus.CANCELLED;
        if ("COMPLETE".equals(action)) {
            if (!OrderStatus.HANDED_OVER.equals(order.status())) {
                throw BizException.conflict("只有已面交的订单可以强制完成");
            }
            int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, completed_at = ?, "
                            + "version = version + 1 WHERE id = ? AND status = ?",
                    target, now, id, OrderStatus.HANDED_OVER);
            if (updated != 1) {
                throw BizException.conflict("订单状态已变化");
            }
            sellProduct(order.productId(), now);
        } else {
            int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, cancel_reason = ?, "
                            + "cancelled_at = ?, version = version + 1 WHERE id = ? AND status IN (?, ?, ?)",
                    target, reason, now, id, OrderStatus.PENDING_SELLER, OrderStatus.CONFIRMED,
                    OrderStatus.HANDED_OVER);
            if (updated != 1) {
                throw BizException.conflict("订单状态已变化");
            }
            releaseProduct(order.productId(), now);
        }
        insertHistory(id, order.status(), target, actor.userId(), "ADMIN", reason, now);
        notificationService.notify(order.buyerId(), "ORDER_ADMIN_RESOLVED", "订单已由管理员处理",
                truncate("《" + order.productTitle() + "》的订单已处理：" + reason, 500), "ORDER", id);
        notificationService.notify(order.sellerId(), "ORDER_ADMIN_RESOLVED", "订单已由管理员处理",
                truncate("《" + order.productTitle() + "》的订单已处理：" + reason, 500), "ORDER", id);
        evictProductAfterCommit(order.productId());
        return buildDetail(requireOrder(id), actor);
    }

    @Transactional(rollbackFor = Exception.class)
    public boolean expireOrder(Long id) {
        OrderRow order = requireOrder(id);
        if (!OrderStatus.PENDING_SELLER.equals(order.status())
                && !OrderStatus.CONFIRMED.equals(order.status())) {
            return false;
        }
        LocalDateTime now = LocalDateTime.now();
        int updated = jdbcTemplate.update("UPDATE trade_order SET status = ?, cancel_reason = ?, "
                        + "cancelled_at = ?, version = version + 1 WHERE id = ? AND status IN (?, ?) "
                        + "AND expires_at IS NOT NULL AND expires_at <= ?",
                OrderStatus.EXPIRED, "超时未处理", now, id, OrderStatus.PENDING_SELLER,
                OrderStatus.CONFIRMED, now);
        if (updated != 1) {
            return false;
        }
        releaseProduct(order.productId(), now);
        insertHistory(id, order.status(), OrderStatus.EXPIRED, null, "SYSTEM", "超时未处理", now);
        notificationService.notify(order.buyerId(), "ORDER_EXPIRED", "订单已过期",
                truncate("《" + order.productTitle() + "》的订单因超时未处理已关闭。", 500), "ORDER", id);
        notificationService.notify(order.sellerId(), "ORDER_EXPIRED", "订单已过期",
                truncate("《" + order.productTitle() + "》的订单因超时未处理已关闭。", 500), "ORDER", id);
        evictProductAfterCommit(order.productId());
        return true;
    }

    private void releaseProduct(Long productId, LocalDateTime now) {
        int rows = jdbcTemplate.update("UPDATE product SET status = 'ON_SALE', updated_at = ? "
                + "WHERE id = ? AND deleted = 0 AND status = 'RESERVED'", now, productId);
        if (rows != 1) {
            throw BizException.conflict("商品状态已变化，无法释放");
        }
    }

    private void sellProduct(Long productId, LocalDateTime now) {
        int rows = jdbcTemplate.update("UPDATE product SET status = 'SOLD', updated_at = ? "
                + "WHERE id = ? AND deleted = 0 AND status = 'RESERVED'", now, productId);
        if (rows != 1) {
            throw BizException.conflict("商品状态已变化，无法完成");
        }
    }

    private OrderDtos.OrderDetail buildDetail(OrderRow order, AuthUser viewer) {
        List<OrderDtos.OrderHistoryItem> history = jdbcTemplate.query(
                "SELECT from_status, to_status, operator_role, reason, created_at "
                        + "FROM order_status_history WHERE order_id = ? ORDER BY created_at ASC, id ASC",
                (rs, rowNum) -> new OrderDtos.OrderHistoryItem(
                        rs.getString("from_status"), rs.getString("to_status"),
                        rs.getString("operator_role"), rs.getString("reason"),
                        toLocal(rs.getTimestamp("created_at"))),
                order.id());
        return new OrderDtos.OrderDetail(order.id(), order.orderNo(), order.productId(),
                order.productTitle(), order.productPrice(), order.productCondition(), order.productCover(),
                order.buyerId(), order.buyerNickname(), order.sellerId(), order.sellerNickname(),
                order.status(), order.meetPlace(), order.meetTime(), order.buyerNote(),
                order.cancelReason(), order.expiresAt(), order.createdAt(), order.updatedAt(),
                allowedActions(order, viewer), history);
    }

    private List<String> allowedActions(OrderRow order, AuthUser viewer) {
        if (viewer == null || viewer.isAdmin() || OrderStatus.isTerminal(order.status())) {
            return List.of();
        }
        boolean expired = order.expiresAt() != null && !order.expiresAt().isAfter(LocalDateTime.now())
                && (OrderStatus.PENDING_SELLER.equals(order.status())
                || OrderStatus.CONFIRMED.equals(order.status()));
        if (viewer.userId().equals(order.buyerId())) {
            if (expired) {
                return List.of();
            }
            if (OrderStatus.PENDING_SELLER.equals(order.status())
                    || OrderStatus.CONFIRMED.equals(order.status())) {
                return List.of("CANCEL");
            }
            if (OrderStatus.HANDED_OVER.equals(order.status())) {
                return List.of("COMPLETE");
            }
        }
        if (viewer.userId().equals(order.sellerId())) {
            if (expired) {
                return List.of();
            }
            if (OrderStatus.PENDING_SELLER.equals(order.status())) {
                return List.of("ACCEPT", "CANCEL");
            }
            if (OrderStatus.CONFIRMED.equals(order.status())) {
                return List.of("HANDOVER", "CANCEL");
            }
        }
        return List.of();
    }

    private void insertHistory(Long orderId, String from, String to, Long actorId, String role,
                               String reason, LocalDateTime now) {
        jdbcTemplate.update("INSERT INTO order_status_history (order_id, from_status, to_status, "
                        + "operator_id, operator_role, reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                orderId, from, to, actorId, role, reason, now);
    }

    private <T> T executeIdempotent(Long userId, String scope, String key, String requestHash,
                                    Class<T> type, Supplier<T> action) {
        validateIdempotencyKey(key);
        IdemRecord existing = findIdempotent(userId, scope, key);
        if (existing != null) {
            if (!existing.requestHash().equals(requestHash)) {
                throw BizException.conflict("幂等键已被不同请求使用");
            }
            try {
                return objectMapper.readValue(existing.responseJson(), type);
            } catch (Exception ex) {
                throw BizException.internal("幂等响应读取失败");
            }
        }
        T result = action.get();
        try {
            jdbcTemplate.update("INSERT INTO idempotency_record (user_id, scope, idempotency_key, "
                            + "request_hash, response_json) VALUES (?, ?, ?, ?, ?)",
                    userId, scope, key, requestHash, objectMapper.writeValueAsString(result));
        } catch (Exception ex) {
            throw BizException.internal("幂等记录保存失败");
        }
        return result;
    }

    private IdemRecord findIdempotent(Long userId, String scope, String key) {
        List<IdemRecord> records = jdbcTemplate.query(
                "SELECT request_hash, response_json FROM idempotency_record "
                        + "WHERE user_id = ? AND scope = ? AND idempotency_key = ?",
                (rs, rowNum) -> new IdemRecord(rs.getString("request_hash"), rs.getString("response_json")),
                userId, scope, key);
        return records.isEmpty() ? null : records.get(0);
    }

    private void validateIdempotencyKey(String key) {
        if (key == null || key.isBlank() || key.length() > 128) {
            throw BizException.badRequest("幂等键不能为空且不能超过128个字符");
        }
    }

    private OrderRow requireOrder(Long id) {
        if (id == null) {
            throw BizException.notFound("订单不存在");
        }
        List<OrderRow> rows = jdbcTemplate.query(
                "SELECT o.*, bu.nickname buyer_nickname, su.nickname seller_nickname "
                        + "FROM trade_order o LEFT JOIN `user` bu ON bu.id = o.buyer_id "
                        + "LEFT JOIN `user` su ON su.id = o.seller_id WHERE o.id = ?",
                (rs, rowNum) -> mapOrder(rs), id);
        if (rows.isEmpty()) {
            throw BizException.notFound("订单不存在");
        }
        return rows.get(0);
    }

    private OrderRow mapOrder(java.sql.ResultSet rs) throws java.sql.SQLException {
        return new OrderRow(
                rs.getLong("id"), rs.getString("order_no"), rs.getLong("product_id"),
                rs.getLong("buyer_id"), rs.getLong("seller_id"),
                rs.getString("buyer_nickname"), rs.getString("seller_nickname"),
                rs.getString("product_title"), rs.getBigDecimal("product_price"),
                rs.getString("product_condition"), rs.getString("product_cover"),
                rs.getString("status"), rs.getString("meet_place"),
                toLocal(rs.getTimestamp("meet_time")), rs.getString("buyer_note"),
                rs.getString("cancel_reason"), toLocal(rs.getTimestamp("expires_at")),
                toLocal(rs.getTimestamp("accepted_at")), toLocal(rs.getTimestamp("handed_over_at")),
                toLocal(rs.getTimestamp("completed_at")), toLocal(rs.getTimestamp("cancelled_at")),
                toLocal(rs.getTimestamp("created_at")), toLocal(rs.getTimestamp("updated_at")),
                rs.getInt("version"));
    }

    private boolean isParticipant(OrderRow order, Long userId) {
        return userId != null && (userId.equals(order.buyerId()) || userId.equals(order.sellerId()));
    }

    private void requireSeller(OrderRow order, AuthUser actor) {
        if (!actor.userId().equals(order.sellerId())) {
            throw BizException.forbidden("只有卖家可以执行该操作");
        }
    }

    private void evictProductAfterCommit(Long productId) {
        Runnable eviction = () -> {
            cacheService.evictDetail(productId);
            cacheService.evictList();
        };
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    eviction.run();
                }
            });
        } else {
            eviction.run();
        }
    }

    private String normalizeRole(String role) {
        String value = role == null ? "" : role.trim().toUpperCase(Locale.ROOT);
        if (!"BUYER".equals(value) && !"SELLER".equals(value)) {
            throw BizException.badRequest("角色参数不正确");
        }
        return value;
    }

    private String normalizeFilterStatus(String status) {
        if (status == null || status.isBlank()) {
            return null;
        }
        String value = status.trim().toUpperCase(Locale.ROOT);
        if (!ALL_STATUSES.contains(value)) {
            throw BizException.badRequest("状态取值不正确");
        }
        return value;
    }

    private void validatePage(int page, int size) {
        if (page < 1 || size < 1 || size > 50) {
            throw BizException.badRequest("分页参数不正确");
        }
    }

    private String hash(String scope, Object... values) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("scope", scope);
        for (int i = 0; i < values.length; i++) {
            payload.put("v" + i, values[i]);
        }
        try {
            String json = objectMapper.writeValueAsString(payload);
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(json.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            throw BizException.internal("请求摘要计算失败");
        }
    }

    private String trimToNull(String value, int maxLength, String label) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        if (trimmed.length() > maxLength) {
            throw BizException.badRequest(label + "不能超过" + maxLength + "个字符");
        }
        return trimmed;
    }

    private String truncate(String value, int maxLength) {
        return value.length() <= maxLength ? value : value.substring(0, maxLength);
    }

    private LocalDateTime toLocal(java.sql.Timestamp timestamp) {
        return timestamp == null ? null : timestamp.toLocalDateTime();
    }

    private record IdemRecord(String requestHash, String responseJson) {
    }

    private record OrderRow(Long id, String orderNo, Long productId, Long buyerId, Long sellerId,
                            String buyerNickname, String sellerNickname, String productTitle,
                            BigDecimal productPrice, String productCondition, String productCover,
                            String status, String meetPlace, LocalDateTime meetTime, String buyerNote,
                            String cancelReason, LocalDateTime expiresAt, LocalDateTime acceptedAt,
                            LocalDateTime handedOverAt, LocalDateTime completedAt, LocalDateTime cancelledAt,
                            LocalDateTime createdAt, LocalDateTime updatedAt, int version) {
    }
}
