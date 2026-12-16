package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.SystemConfig;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.SystemConfigRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 系统规则配置（对应功能：预警规则可配置）。
 * <p>目前开放两项阈值：warn.fail-count（同学习挂科门数）与 warn.credit-gap（学分落后）。</p>
 */
@Service
public class SettingService {

    public static final String WARN_FAIL_COUNT = "warning.fail-count";
    public static final String WARN_CREDIT_GAP = "warning.credit-gap";
    private static final Set<String> ALLOWED = Set.of(WARN_FAIL_COUNT, WARN_CREDIT_GAP);

    private final SystemConfigRepository repository;

    public SettingService(SystemConfigRepository repository) {
        this.repository = repository;
    }

    @Transactional(readOnly = true)
    public List<Dtos.SettingRow> all() {
        return repository.findAllByOrderByConfigKeyAsc().stream()
                .map(c -> new Dtos.SettingRow(c.getConfigKey(), c.getConfigValue(), c.getDescription()))
                .toList();
    }

    @Transactional(readOnly = true)
    public Map<String, String> asMap() {
        return repository.findAllByOrderByConfigKeyAsc().stream()
                .collect(java.util.stream.Collectors.toMap(SystemConfig::getConfigKey, SystemConfig::getConfigValue,
                        (a, b) -> a, java.util.LinkedHashMap::new));
    }

    @Transactional
    public void update(Map<String, String> values) {
        if (values == null || values.isEmpty()) {
            throw new BusinessException("没有要保存的配置");
        }
        for (Map.Entry<String, String> e : values.entrySet()) {
            String key = e.getKey();
            if (!ALLOWED.contains(key)) {
                throw new BusinessException("不支持的配置项：" + key);
            }
            String value = e.getValue() == null ? "" : e.getValue().trim();
            if (!value.matches("\\d+")) {
                throw new BusinessException(key + " 必须是非负整数");
            }
            SystemConfig c = repository.findById(key).orElseThrow(() -> new BusinessException("配置项不存在：" + key));
            c.setConfigValue(value);
            c.setUpdatedAt(java.time.LocalDateTime.now());
            repository.save(c);
        }
    }

    @Transactional(readOnly = true)
    public int intValue(String key, int defaultValue) {
        try {
            return repository.findById(key).map(c -> Integer.parseInt(c.getConfigValue().trim())).orElse(defaultValue);
        } catch (Exception e) {
            return defaultValue;
        }
    }

    @Transactional(readOnly = true)
    public double doubleValue(String key, double defaultValue) {
        try {
            return repository.findById(key).map(c -> Double.parseDouble(c.getConfigValue().trim())).orElse(defaultValue);
        } catch (Exception e) {
            return defaultValue;
        }
    }
}
