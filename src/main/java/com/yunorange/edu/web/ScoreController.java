package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.ScoreService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** 成绩接口：任课老师录分，辅导员/教务查看。 */
@RestController
@RequestMapping("/api/scores")
@Tag(name = "成绩", description = "成绩录入与查询")
public class ScoreController {

    private final ScoreService scoreService;

    public ScoreController(ScoreService scoreService) {
        this.scoreService = scoreService;
    }

    @GetMapping("/courses")
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "任课老师所教课程下拉")
    public ApiResponse<List<Dtos.Option>> courses() {
        return ApiResponse.ok(scoreService.myCourses());
    }

    @GetMapping("/students")
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "可选学生学号", description = "只列出培养方案内修读本课程的学生，不含姓名")
    public ApiResponse<List<String>> students(@RequestParam Long courseId) {
        return ApiResponse.ok(scoreService.courseStudentNos(courseId));
    }

    @GetMapping("/entry")
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "录分表", description = "只返回学号与分数，不含姓名与联系方式")
    public ApiResponse<List<Dtos.ScoreEntryRow>> entry(@RequestParam Long courseId) {
        return ApiResponse.ok(service(courseId));
    }

    private List<Dtos.ScoreEntryRow> service(Long courseId) {
        return scoreService.entryRows(courseId);
    }

    @PostMapping("/{scoreId}")
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "保存单条成绩", description = "绩点与是否通过与全系统同一口径重算")
    public ApiResponse<Dtos.ScoreEntryRow> save(@PathVariable Long scoreId,
                                                @RequestBody Dtos.ScoreSaveRequest req) {
        return ApiResponse.ok("已保存", scoreService.saveScore(scoreId, req.totalScore()));
    }

    @PostMapping
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "新增成绩行", description = "转专业补修、重修等没有原始成绩记录时使用")
    public ApiResponse<Dtos.ScoreEntryRow> create(@RequestBody Dtos.ScoreCreateRequest req) {
        return ApiResponse.ok("已新增成绩", scoreService.createScore(req));
    }

    @DeleteMapping("/{scoreId}")
    @PreAuthorize("hasAuthority('score:entry')")
    @Operation(summary = "删除成绩行")
    public ApiResponse<Void> delete(@PathVariable Long scoreId) {
        scoreService.deleteScore(scoreId);
        return ApiResponse.ok("已删除成绩", null);
    }

    @GetMapping("/{scoreId}/logs")
    @PreAuthorize("hasAnyAuthority('score:entry','score:view')")
    @Operation(summary = "成绩修改记录", description = "旧值 → 新值、操作人、时间")
    public ApiResponse<java.util.List<Dtos.ScoreLogRow>> logs(@PathVariable Long scoreId) {
        return ApiResponse.ok(scoreService.logs(scoreId));
    }

    @PostMapping("/{scoreId}/publish")
    @PreAuthorize("hasAuthority('score:publish')")
    @Operation(summary = "发布单条成绩", description = "只有少量未发布成绩时可在成绩行内直接发布，并通知学生")
    public ApiResponse<Dtos.ScoreEntryRow> publishOne(@PathVariable Long scoreId) {
        return ApiResponse.ok("已发布", scoreService.publishOne(scoreId));
    }

    @PostMapping("/publish")
    @PreAuthorize("hasAuthority('score:publish')")
    @Operation(summary = "发布 / 取消发布成绩", description = "按课程 + 学期批量操作；发布后学生端才可见")
    public ApiResponse<Integer> publish(@RequestBody Dtos.PublishRequest req) {
        int n = scoreService.publish(req.courseId(), req.semester(), req.published());
        return ApiResponse.ok("已更新 " + n + " 条成绩", n);
    }

    @GetMapping("/page")
    @PreAuthorize("hasAuthority('score:view')")
    @Operation(summary = "成绩查询", description = "辅导员只看本班；教务可看全部")
    public ApiResponse<PageResult<Dtos.ScoreViewRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long classId,
            @RequestParam(required = false) Long courseId) {
        return ApiResponse.ok(scoreService.page(page, size, keyword, classId, courseId));
    }
}
