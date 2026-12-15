package com.campusmarket.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.campusmarket.dto.FavoriteListRow;
import com.campusmarket.entity.ProductFavorite;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface ProductFavoriteMapper extends BaseMapper<ProductFavorite> {

    @Select("""
            SELECT p.id AS id, p.title AS title, p.price AS price,
                   p.original_price AS originalPrice, p.item_condition AS itemCondition,
                   p.cover_image AS coverImage, p.category_id AS categoryId,
                   c.name AS categoryName, p.status AS status,
                   p.created_at AS createdAt, f.created_at AS favoritedAt
            FROM product_favorite f
            JOIN product p ON p.id = f.product_id AND p.deleted = 0
            LEFT JOIN category c ON c.id = p.category_id
            WHERE f.user_id = #{userId}
            ORDER BY f.created_at DESC, f.id DESC
            """)
    IPage<FavoriteListRow> selectFavoritePage(IPage<FavoriteListRow> page, @Param("userId") Long userId);
}
