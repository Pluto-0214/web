package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.ClassInfo;
import com.yunorange.edu.domain.Course;
import com.yunorange.edu.domain.Department;
import com.yunorange.edu.domain.Score;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ClassInfoRepository;
import com.yunorange.edu.repository.CourseRepository;
import com.yunorange.edu.repository.DepartmentRepository;
import com.yunorange.edu.repository.ScoreRepository;
import com.yunorange.edu.repository.StudentRepository;
import org.apache.poi.ss.usermodel.Cell;
import org.apache.poi.ss.usermodel.DataFormatter;
import org.apache.poi.ss.usermodel.Row;
import org.apache.poi.ss.usermodel.Sheet;
import org.apache.poi.ss.usermodel.Workbook;
import org.apache.poi.ss.usermodel.WorkbookFactory;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * 批量导入服务（对应功能：学生 / 教师 / 成绩 Excel 批量导入）。
 *
 * <p>设计原则：</p>
 * <ul>
 *   <li>逐行处理、逐行提交：某一行数据不合法只记录错误，不影响其他行；</li>
 *   <li>返回「总数 / 成功 / 失败 + 每条失败原因」，前端直接展示给操作人；</li>
 *   <li>学生导入复用 {@link StudentService}、教师导入复用 {@link TeacherService}，
 *       保证和单条新增走同一套校验与开户逻辑；成绩导入复用 {@link ScoreService}。</li>
 * </ul>
 */
@Service
public class ImportService {

    private final StudentService studentService;
    private final StudentRepository studentRepository;
    private final ClassInfoRepository classInfoRepository;
    private final TeacherService teacherService;
    private final DepartmentRepository departmentRepository;
    private final CourseRepository courseRepository;
    private final ScoreRepository scoreRepository;
    private final ScoreService scoreService;
    private final UserService userService;

    public ImportService(StudentService studentService, StudentRepository studentRepository,
                         ClassInfoRepository classInfoRepository, TeacherService teacherService,
                         DepartmentRepository departmentRepository, CourseRepository courseRepository,
                         ScoreRepository scoreRepository, ScoreService scoreService,
                         UserService userService) {
        this.studentService = studentService;
        this.studentRepository = studentRepository;
        this.classInfoRepository = classInfoRepository;
        this.teacherService = teacherService;
        this.departmentRepository = departmentRepository;
        this.courseRepository = courseRepository;
        this.scoreRepository = scoreRepository;
        this.scoreService = scoreService;
        this.userService = userService;
    }

    private static final DataFormatter FMT = new DataFormatter();

    private static String cell(Row row, int idx) {
        Cell c = row.getCell(idx);
        return c == null ? "" : FMT.formatCellValue(c).trim();
    }

    /* ==================== 学生导入 ==================== */

    public Dtos.ImportResult importStudents(MultipartFile file) throws IOException {
        Map<String, Long> classIds = new HashMap<>();
        for (ClassInfo c : classInfoRepository.findAllWithMajor()) {
            classIds.put(c.getClassName(), c.getId());
        }
        List<String> errors = new ArrayList<>();
        int total = 0, success = 0;

        try (Workbook wb = WorkbookFactory.create(file.getInputStream())) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null || cell(row, 1).isEmpty()) {
                    continue;
                }
                total++;
                try {
                    String no = cell(row, 0);
                    String name = cell(row, 1);
                    String gender = cell(row, 2);
                    String className = cell(row, 3);
                    String yearStr = cell(row, 4);
                    String status = cell(row, 5);
                    String phone = cell(row, 6);
                    String email = cell(row, 7);

                    if (!"男".equals(gender) && !"女".equals(gender)) {
                        throw new BusinessException("性别只能填「男」或「女」");
                    }
                    Long classId = classIds.get(className);
                    if (classId == null) {
                        throw new BusinessException("班级不存在：" + className);
                    }
                    int year;
                    try {
                        year = Integer.parseInt(yearStr.replace(".0", ""));
                    } catch (Exception e) {
                        throw new BusinessException("入学年份应为数字：" + yearStr);
                    }
                    if (!StringUtils.hasText(no)) {
                        no = generateStudentNo(year);
                    }
                    Dtos.StudentSaveRequest req = new Dtos.StudentSaveRequest(no, name, gender, classId,
                            year, StringUtils.hasText(status) ? status : "在读",
                            StringUtils.hasText(phone) ? phone : null,
                            StringUtils.hasText(email) ? email : null,
                            null, null, null, null);
                    studentService.create(req);
                    success++;
                } catch (Exception e) {
                    errors.add("第 " + (i + 1) + " 行：" + rootMessage(e));
                }
            }
        }
        return result(total, success, errors);
    }

    /** 学号留空时自动生成：入学年份 + 00 + 4 位流水，保证库里唯一 */
    private String generateStudentNo(int year) {
        String prefix = year + "00";
        for (int seq = 1; seq < 10000; seq++) {
            String candidate = prefix + String.format("%04d", seq);
            if (studentRepository.findByStudentNo(candidate).isEmpty()) {
                return candidate;
            }
        }
        throw new BusinessException("该年份学号已用尽");
    }

    /* ==================== 教师导入 ==================== */

    public Dtos.ImportResult importTeachers(MultipartFile file) throws IOException {
        Map<String, Long> deptIds = new HashMap<>();
        for (Department d : departmentRepository.findAllByOrderByIdAsc()) {
            deptIds.put(d.getDeptName(), d.getId());
        }
        List<String> errors = new ArrayList<>();
        int total = 0, success = 0;

        try (Workbook wb = WorkbookFactory.create(file.getInputStream())) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null || cell(row, 0).isEmpty()) {
                    continue;
                }
                total++;
                try {
                    String name = cell(row, 0);
                    String typeText = cell(row, 1);
                    String title = cell(row, 2);
                    String deptName = cell(row, 3);
                    String phone = cell(row, 4);

                    String type = "任课老师".equals(typeText) || "TEACHER".equalsIgnoreCase(typeText)
                            ? "COURSE" : "COUNSELOR";
                    if (!"任课老师".equals(typeText) && !"辅导员".equals(typeText)
                            && !"TEACHER".equalsIgnoreCase(typeText) && !"COUNSELOR".equalsIgnoreCase(typeText)) {
                        throw new BusinessException("类型只能填「任课老师」或「辅导员」");
                    }
                    Long deptId = StringUtils.hasText(deptName) ? deptIds.get(deptName) : null;
                    if (StringUtils.hasText(deptName) && deptId == null) {
                        throw new BusinessException("院系不存在：" + deptName);
                    }
                    teacherService.create(new Dtos.TeacherSave(name, "男", type,
                            StringUtils.hasText(title) ? title : "讲师", deptId,
                            StringUtils.hasText(phone) ? phone : null));
                    success++;
                } catch (Exception e) {
                    errors.add("第 " + (i + 1) + " 行：" + rootMessage(e));
                }
            }
        }
        return result(total, success, errors);
    }

    /* ==================== 成绩导入 ==================== */

    public Dtos.ImportResult importScores(MultipartFile file) throws IOException {
        List<String> errors = new ArrayList<>();
        int total = 0, success = 0;

        try (Workbook wb = WorkbookFactory.create(file.getInputStream())) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null || cell(row, 0).isEmpty()) {
                    continue;
                }
                total++;
                try {
                    String studentNo = cell(row, 0);
                    String courseNo = cell(row, 1);
                    String semester = cell(row, 2);
                    String scoreStr = cell(row, 3);
                    String examType = cell(row, 4);

                    Student student = studentRepository.findByStudentNo(studentNo)
                            .orElseThrow(() -> new BusinessException("学号不存在：" + studentNo));
                    Optional<Course> courseOpt = courseRepository.findByCourseNo(courseNo);
                    Course course = courseOpt.orElseThrow(() -> new BusinessException("课程编号不存在：" + courseNo));
                    if (!StringUtils.hasText(semester)) {
                        throw new BusinessException("学期不能为空");
                    }
                    double score;
                    try {
                        score = Double.parseDouble(scoreStr.replace(".0", ""));
                    } catch (Exception e) {
                        throw new BusinessException("成绩应为数字：" + scoreStr);
                    }
                    String type = StringUtils.hasText(examType) ? examType : "正考";
                    if (!List.of("正考", "补考", "重修", "缓考").contains(type)) {
                        throw new BusinessException("考试类型只能是 正考/补考/重修/缓考");
                    }

                    Optional<Score> exist = scoreRepository
                            .findByStudent_IdAndCourse_IdAndSemesterAndExamType(
                                    student.getId(), course.getId(), semester, type);
                    if (exist.isPresent()) {
                        // 已有成绩 → 走改分（会留痕），而不是报错
                        scoreService.saveScore(exist.get().getId(), score);
                    } else {
                        scoreService.createScore(new Dtos.ScoreCreateRequest(course.getId(), studentNo, semester,
                                score, type));
                    }
                    success++;
                } catch (Exception e) {
                    errors.add("第 " + (i + 1) + " 行：" + rootMessage(e));
                }
            }
        }
        return result(total, success, errors);
    }

    /* ==================== 用户账号导入 ==================== */

    public Dtos.ImportResult importUsers(MultipartFile file) throws IOException {
        Map<String, String> roles = Map.of(
                "系统管理员", "ADMIN", "教务管理员", "AFFAIRS", "任课老师", "TEACHER",
                "辅导员", "COUNSELOR", "学生", "STUDENT",
                "ADMIN", "ADMIN", "AFFAIRS", "AFFAIRS", "TEACHER", "TEACHER",
                "COUNSELOR", "COUNSELOR", "STUDENT", "STUDENT");
        Map<String, Long> deptIds = new HashMap<>();
        for (Department d : departmentRepository.findAllByOrderByIdAsc()) {
            deptIds.put(d.getDeptName(), d.getId());
        }
        List<String> errors = new ArrayList<>();
        int total = 0, success = 0;
        try (Workbook wb = WorkbookFactory.create(file.getInputStream())) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null || cell(row, 0).isEmpty()) {
                    continue;
                }
                total++;
                try {
                    String username = cell(row, 0);
                    String realName = cell(row, 1);
                    String roleText = cell(row, 2);
                    String deptName = cell(row, 3);
                    String role = roles.get(roleText);
                    if (role == null) {
                        throw new BusinessException("角色只能填 系统管理员/教务管理员/任课老师/辅导员/学生");
                    }
                    Long deptId = null;
                    if (StringUtils.hasText(deptName)) {
                        deptId = deptIds.get(deptName);
                        if (deptId == null) {
                            throw new BusinessException("院系不存在：" + deptName);
                        }
                    }
                    userService.create(new Dtos.UserCreate(username, realName, role, deptId));
                    success++;
                } catch (Exception e) {
                    errors.add("第 " + (i + 1) + " 行：" + rootMessage(e));
                }
            }
        }
        return result(total, success, errors);
    }

    /* ==================== 模板下载 ==================== */

    public byte[] template(String type) throws IOException {
        String[] headers;
        String[] sample;
        switch (type) {
            case "students" -> {
                headers = new String[]{"学号（可留空自动生成）", "姓名", "性别", "班级", "入学年份", "学籍状态", "电话", "邮箱"};
                sample = new String[]{"", "张小明", "男", "计科2401班", "2024", "在读", "13800000000", "xm@stu.scmc.edu.cn"};
            }
            case "teachers" -> {
                headers = new String[]{"姓名", "类型（任课老师/辅导员）", "职称", "院系", "电话"};
                sample = new String[]{"李老师", "任课老师", "讲师", "计算机与人工智能学院", "13800000000"};
            }
            case "scores" -> {
                headers = new String[]{"学号", "课程编号", "学期", "总评成绩", "考试类型（正考/补考/重修/缓考）"};
                sample = new String[]{"2023010101", "C001", "2025-2026-1", "86", "正考"};
            }
            case "users" -> {
                headers = new String[]{"账号", "姓名", "角色（系统管理员/教务管理员/任课老师/辅导员/学生）", "院系（可留空）"};
                sample = new String[]{"affairs_art", "艺术学院教务", "教务管理员", "数字媒体与创意设计学院"};
            }
            default -> throw new BusinessException("不支持的导入类型：" + type);
        }
        try (Workbook wb = new XSSFWorkbook(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            Sheet sheet = wb.createSheet("导入模板");
            Row h = sheet.createRow(0);
            for (int i = 0; i < headers.length; i++) {
                h.createCell(i).setCellValue(headers[i]);
                sheet.setColumnWidth(i, Math.min(40, Math.max(12, headers[i].length() * 2 + 4)) * 256);
            }
            Row r = sheet.createRow(1);
            for (int i = 0; i < sample.length; i++) {
                r.createCell(i).setCellValue(sample[i]);
            }
            wb.write(out);
            return out.toByteArray();
        }
    }

    private Dtos.ImportResult result(int total, int success, List<String> errors) {
        if (errors.size() > 50) {
            errors = new ArrayList<>(errors.subList(0, 50));
            errors.add("… 错误较多，只显示前 50 条");
        }
        return new Dtos.ImportResult(total, success, total - success, errors);
    }

    private String rootMessage(Exception e) {
        Throwable t = e;
        while (t.getCause() != null && t.getCause() != t) {
            t = t.getCause();
        }
        String msg = t.getMessage();
        return msg == null ? e.getClass().getSimpleName() : msg;
    }
}
