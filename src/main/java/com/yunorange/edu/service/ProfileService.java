package com.yunorange.edu.service;

import com.yunorange.edu.domain.ClassAdvisor;
import com.yunorange.edu.domain.ClassInfo;
import com.yunorange.edu.domain.Course;
import com.yunorange.edu.domain.CourseTeacher;
import com.yunorange.edu.domain.Department;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.domain.Teacher;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ClassAdvisorRepository;
import com.yunorange.edu.repository.ClassInfoRepository;
import com.yunorange.edu.repository.CourseRepository;
import com.yunorange.edu.repository.CourseTeacherRepository;
import com.yunorange.edu.repository.DepartmentRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.TeacherRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 「我的信息」：展示当前登录人的身份，以及与其身份相关的归属信息。
 *
 * <ul>
 *   <li>辅导员：管理的班级（来自 class_advisor，管理员在用户管理里分配）；</li>
 *   <li>任课老师：任教的课程；</li>
 *   <li>学生：自己的学籍（学号、班级、专业）。</li>
 * </ul>
 */
@Service
public class ProfileService {

    private final CurrentUser currentUser;
    private final PermissionService permissionService;
    private final TeacherRepository teacherRepository;
    private final DepartmentRepository departmentRepository;
    private final ClassAdvisorRepository advisorRepository;
    private final ClassInfoRepository classInfoRepository;
    private final StudentRepository studentRepository;
    private final CourseTeacherRepository courseTeacherRepository;
    private final CourseRepository courseRepository;

    public ProfileService(CurrentUser currentUser, PermissionService permissionService,
                          TeacherRepository teacherRepository, DepartmentRepository departmentRepository,
                          ClassAdvisorRepository advisorRepository, ClassInfoRepository classInfoRepository,
                          StudentRepository studentRepository, CourseTeacherRepository courseTeacherRepository,
                          CourseRepository courseRepository) {
        this.currentUser = currentUser;
        this.permissionService = permissionService;
        this.teacherRepository = teacherRepository;
        this.departmentRepository = departmentRepository;
        this.advisorRepository = advisorRepository;
        this.classInfoRepository = classInfoRepository;
        this.studentRepository = studentRepository;
        this.courseTeacherRepository = courseTeacherRepository;
        this.courseRepository = courseRepository;
    }

    @Transactional(readOnly = true)
    public Dtos.ProfileInfo me() {
        SysUser u = currentUser.get();
        String role = u.getRoleCode();

        String deptName = u.getDeptId() == null ? null
                : departmentRepository.findById(u.getDeptId()).map(Department::getDeptName).orElse(null);
        Teacher t = u.getTeacherId() == null ? null
                : teacherRepository.findById(u.getTeacherId()).orElse(null);
        if (deptName == null && t != null && t.getDeptId() != null) {
            deptName = departmentRepository.findById(t.getDeptId()).map(Department::getDeptName).orElse(null);
        }

        List<Dtos.ProfileClassRow> classes = new ArrayList<>();
        List<Dtos.ProfileCourseRow> courses = new ArrayList<>();
        String studentNo = null, className = null, majorName = null;

        if ("COUNSELOR".equals(role) && t != null) {
            List<Long> ids = advisorRepository.findByTeacherId(t.getId()).stream()
                    .map(ClassAdvisor::getClassId).toList();
            Map<Long, Long> counts = new HashMap<>();
            for (Student s : studentRepository.findAll()) {
                if (s.getClassInfo() != null) {
                    counts.merge(s.getClassInfo().getId(), 1L, Long::sum);
                }
            }
            for (ClassInfo c : classInfoRepository.findAllWithMajor()) {
                if (ids.contains(c.getId())) {
                    classes.add(new Dtos.ProfileClassRow(c.getId(), c.getClassName(),
                            c.getMajor().getMajorName(), c.getMajor().getDept().getDeptName(),
                            c.getGrade(), counts.getOrDefault(c.getId(), 0L).intValue()));
                }
            }
        } else if ("TEACHER".equals(role) && t != null) {
            for (CourseTeacher ct : courseTeacherRepository.findByTeacherId(t.getId())) {
                Course c = courseRepository.findById(ct.getCourseId()).orElse(null);
                if (c != null) {
                    courses.add(new Dtos.ProfileCourseRow(c.getId(), c.getCourseNo(), c.getCourseName(),
                            c.getCredit()));
                }
            }
        } else if ("STUDENT".equals(role)) {
            Student s = studentRepository.findByUserId(u.getId()).orElse(null);
            if (s != null) {
                studentNo = s.getStudentNo();
                if (s.getClassInfo() != null) {
                    className = s.getClassInfo().getClassName();
                    majorName = s.getClassInfo().getMajor().getMajorName();
                }
            }
        }

        return new Dtos.ProfileInfo(u.getUsername(), u.getRealName(), role,
                permissionService.roleName(role), deptName,
                t == null ? null : t.getTeacherNo(),
                t == null ? null : t.getType(),
                t == null ? null : t.getTitle(),
                t == null ? null : t.getPhone(),
                studentNo, className, majorName, classes, courses);
    }
}
