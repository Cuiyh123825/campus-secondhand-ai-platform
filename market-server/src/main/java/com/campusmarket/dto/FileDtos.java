package com.campusmarket.dto;

public final class FileDtos {

    private FileDtos() {
    }

    public record FileUploadResponse(String url, String originalName, long size, String contentType) {
    }
}
