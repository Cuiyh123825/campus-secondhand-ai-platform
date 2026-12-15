package com.campusmarket.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI campusMarketOpenAPI() {
        return new OpenAPI().info(new Info()
                .title("校园二手闲置交易平台 API")
                .version("0.1.0")
                .description("商品、收藏、留言、敏感词与 AI 导购接口文档"));
    }
}
