package com.campusmarket.dto;

import java.math.BigDecimal;
import java.time.LocalDateTime;

public final class FavoriteDtos {

    private FavoriteDtos() {
    }

    public record FavoriteState(boolean favorited, long favoriteCount) {
    }

    public record FavoriteItem(Long id, String title, BigDecimal price, BigDecimal originalPrice,
                               String condition, String coverImage, Long categoryId, String categoryName,
                               String status, LocalDateTime createdAt, LocalDateTime favoritedAt) {
    }
}
