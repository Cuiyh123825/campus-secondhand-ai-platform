package com.campusmarket;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class MarketServerApplication {

    public static void main(String[] args) {
        SpringApplication.run(MarketServerApplication.class, args);
    }
}
