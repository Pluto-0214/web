package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.OperationLogRepository;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/** 操作日志查询接口（管理员 / 教务审计用）。 */
@RestController
@RequestMapping("/api/logs")
@Tag(name = "操作日志", description = "登录与业务操作留痕查询")
public class LogController {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private final OperationLogRepository logRepository;

    public LogController(OperationLogRepository logRepository) {
        this.logRepository = logRepository;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "操作日志分页", description = "可按账号、动作与日期范围过滤")
    public ApiResponse<PageResult<Dtos.LogRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String username,
            @RequestParam(required = false) String action,
            @RequestParam(required = false) String from,
            @RequestParam(required = false) String to) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Specification<OperationLog> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(username)) {
                ps.add(cb.like(root.get("username"), "%" + username.trim() + "%"));
            }
            if (StringUtils.hasText(action)) {
                ps.add(cb.like(root.get("action"), "%" + action.trim() + "%"));
            }
            if (StringUtils.hasText(from)) {
                ps.add(cb.greaterThanOrEqualTo(root.get("createdAt"), LocalDate.parse(from).atStartOfDay()));
            }
            if (StringUtils.hasText(to)) {
                ps.add(cb.lessThanOrEqualTo(root.get("createdAt"),
                        LocalDate.parse(to).atTime(23, 59, 59)));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<OperationLog> data = logRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "createdAt")));
        List<Dtos.LogRow> rows = data.getContent().stream()
                .map(l -> new Dtos.LogRow(l.getId(), l.getUsername(), l.getAction(), l.getDetail(), l.getIp(),
                        l.getCreatedAt() == null ? null : TIME_FMT.format(l.getCreatedAt())))
                .toList();
        return ApiResponse.ok(PageResult.of(rows, data.getTotalElements(), safePage, safeSize));
    }
}
