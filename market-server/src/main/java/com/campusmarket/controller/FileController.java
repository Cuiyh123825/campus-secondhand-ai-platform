package com.campusmarket.controller;

import com.campusmarket.common.BizException;
import com.campusmarket.common.PublicEndpoint;
import com.campusmarket.common.Result;
import com.campusmarket.dto.FileDtos.FileUploadResponse;
import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

/**
 * 商品封面图上传与读取。上传需要登录；读取公开，便于商品卡片直接展示。
 */
@RestController
@RequestMapping("/api/files")
public class FileController {

    private static final long MAX_BYTES = 3L * 1024 * 1024;
    private static final String NAME_PATTERN = "[a-f0-9]{32}\\.(jpg|png|webp)";

    private final Path storageDir;

    public FileController(@Value("${market.upload.dir:uploads}") String storageDir) {
        this.storageDir = Paths.get(storageDir).toAbsolutePath().normalize();
    }

    @PostConstruct
    void createStorageDir() {
        try {
            Files.createDirectories(storageDir);
        } catch (IOException error) {
            throw new IllegalStateException("无法创建图片存储目录: " + storageDir, error);
        }
    }

    @PostMapping({"", "/images"})
    public Result<FileUploadResponse> upload(@RequestParam("file") MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw BizException.badRequest("请选择图片文件");
        }
        if (file.getSize() > MAX_BYTES) {
            throw BizException.badRequest("图片不能超过 3MB");
        }

        byte[] bytes;
        try {
            bytes = file.getBytes();
        } catch (IOException error) {
            throw BizException.internal("图片读取失败");
        }

        ImageType imageType = detectImageType(bytes);
        if (imageType == null) {
            throw BizException.badRequest("仅支持 JPG、PNG 或 WebP 图片");
        }

        String name = UUID.randomUUID().toString().replace("-", "") + "." + imageType.extension();
        try {
            Files.write(storageDir.resolve(name), bytes, StandardOpenOption.CREATE_NEW);
        } catch (IOException error) {
            throw BizException.internal("图片保存失败");
        }

        String originalName = file.getOriginalFilename() == null
                ? name
                : Paths.get(file.getOriginalFilename()).getFileName().toString();
        return Result.ok(new FileUploadResponse(
                "/api/files/" + name,
                originalName,
                bytes.length,
                imageType.contentType()));
    }

    @PublicEndpoint
    @GetMapping("/{name}")
    public ResponseEntity<Resource> read(@PathVariable String name) {
        if (!name.matches(NAME_PATTERN)) {
            throw BizException.notFound("图片不存在");
        }
        Path path = storageDir.resolve(name).normalize();
        if (!path.startsWith(storageDir) || !Files.isRegularFile(path)) {
            throw BizException.notFound("图片不存在");
        }
        ImageType imageType = imageTypeForName(name);
        if (imageType == null) {
            throw BizException.notFound("图片不存在");
        }
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(imageType.contentType()))
                .cacheControl(CacheControl.maxAge(7, TimeUnit.DAYS).cachePublic())
                .body(new FileSystemResource(path));
    }

    private static ImageType imageTypeForName(String name) {
        if (name.endsWith(".jpg")) {
            return ImageType.JPEG;
        }
        if (name.endsWith(".png")) {
            return ImageType.PNG;
        }
        if (name.endsWith(".webp")) {
            return ImageType.WEBP;
        }
        return null;
    }

    private static ImageType detectImageType(byte[] bytes) {
        if (bytes.length >= 3
                && (bytes[0] & 0xFF) == 0xFF
                && (bytes[1] & 0xFF) == 0xD8
                && (bytes[2] & 0xFF) == 0xFF) {
            return ImageType.JPEG;
        }
        if (bytes.length >= 8
                && (bytes[0] & 0xFF) == 0x89
                && bytes[1] == 0x50
                && bytes[2] == 0x4E
                && bytes[3] == 0x47
                && bytes[4] == 0x0D
                && bytes[5] == 0x0A
                && bytes[6] == 0x1A
                && bytes[7] == 0x0A) {
            return ImageType.PNG;
        }
        if (bytes.length >= 12
                && bytes[0] == 'R' && bytes[1] == 'I' && bytes[2] == 'F' && bytes[3] == 'F'
                && bytes[8] == 'W' && bytes[9] == 'E' && bytes[10] == 'B' && bytes[11] == 'P') {
            return ImageType.WEBP;
        }
        return null;
    }

    private enum ImageType {
        JPEG("jpg", "image/jpeg"),
        PNG("png", "image/png"),
        WEBP("webp", "image/webp");

        private final String extension;
        private final String contentType;

        ImageType(String extension, String contentType) {
            this.extension = extension;
            this.contentType = contentType;
        }

        String extension() {
            return extension;
        }

        String contentType() {
            return contentType;
        }
    }
}
