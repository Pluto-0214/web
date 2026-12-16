package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

/**
 * 本地文件存储：异动附件与学生照片。
 * <p>文件名用 UUID 重命名（防止路径穿越与重名覆盖），原文件名保存在数据库里展示。</p>
 */
@Service
public class FileStorageService {

    private final Path root;

    public FileStorageService(@Value("${app.upload.dir:uploads}") String dir) {
        this.root = Paths.get(dir).toAbsolutePath().normalize();
        try {
            Files.createDirectories(root);
        } catch (IOException e) {
            throw new IllegalStateException("无法创建上传目录：" + root, e);
        }
    }

    /** 保存文件，返回相对路径（子目录/文件名） */
    public String store(MultipartFile file, String subdir, List<String> allowedExt, long maxBytes) {
        if (file == null || file.isEmpty()) {
            throw new BusinessException("请选择要上传的文件");
        }
        if (file.getSize() > maxBytes) {
            throw new BusinessException("文件不能超过 " + (maxBytes / 1024 / 1024) + " MB");
        }
        String original = file.getOriginalFilename() == null ? "file" : file.getOriginalFilename();
        String ext = "";
        int dot = original.lastIndexOf('.');
        if (dot >= 0) {
            ext = original.substring(dot + 1).toLowerCase(Locale.ROOT);
        }
        if (!allowedExt.contains(ext)) {
            throw new BusinessException("只允许上传：" + String.join("、", allowedExt));
        }
        String stored = UUID.randomUUID().toString().replace("-", "") + "." + ext;
        try {
            Path dir = root.resolve(subdir).normalize();
            Files.createDirectories(dir);
            Path target = dir.resolve(stored).normalize();
            if (!target.startsWith(root)) {
                throw new BusinessException("非法的存储路径");
            }
            try (InputStream in = file.getInputStream()) {
                Files.copy(in, target, StandardCopyOption.REPLACE_EXISTING);
            }
        } catch (IOException e) {
            throw new BusinessException("文件保存失败，请重试");
        }
        return subdir + "/" + stored;
    }

    public byte[] read(String relative) {
        if (relative == null) {
            throw new BusinessException(404, "文件不存在");
        }
        Path p = root.resolve(relative).normalize();
        if (!p.startsWith(root) || !Files.exists(p)) {
            throw new BusinessException(404, "文件不存在");
        }
        try {
            return Files.readAllBytes(p);
        } catch (IOException e) {
            throw new BusinessException("文件读取失败");
        }
    }

    public void delete(String relative) {
        if (relative == null) {
            return;
        }
        try {
            Path p = root.resolve(relative).normalize();
            if (p.startsWith(root)) {
                Files.deleteIfExists(p);
            }
        } catch (IOException ignored) {
            // 删除失败不影响业务
        }
    }
}
