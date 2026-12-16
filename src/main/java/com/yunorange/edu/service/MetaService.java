package com.yunorange.edu.service;

import com.yunorange.edu.domain.ClassInfo;
import com.yunorange.edu.domain.Major;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ClassInfoRepository;
import com.yunorange.edu.repository.DepartmentRepository;
import com.yunorange.edu.repository.MajorRepository;
import com.yunorange.edu.repository.ScoreRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * 下拉框基础数据（对应 3.1 节「基础数据」模块）。
 * <p>把院系、专业、班级、学期、异动类型一次性返回，前端只请求一次就能渲染所有筛选器，
 * 比每个页面各查一遍更省请求数。</p>
 */
@Service
public class MetaService {

    private final DepartmentRepository deptRepository;
    private final MajorRepository majorRepository;
    private final ClassInfoRepository classInfoRepository;
    private final ScoreRepository scoreRepository;
    private final com.yunorange.edu.repository.CourseRepository courseRepository;

    public MetaService(DepartmentRepository deptRepository, MajorRepository majorRepository,
                       ClassInfoRepository classInfoRepository, ScoreRepository scoreRepository,
                       com.yunorange.edu.repository.CourseRepository courseRepository) {
        this.deptRepository = deptRepository;
        this.majorRepository = majorRepository;
        this.classInfoRepository = classInfoRepository;
        this.scoreRepository = scoreRepository;
        this.courseRepository = courseRepository;
    }

    @Transactional(readOnly = true)
    public Dtos.MetaData load() {
        List<Dtos.Option> depts = deptRepository.findAllByOrderByIdAsc().stream()
                .map(d -> new Dtos.Option(d.getId(), d.getDeptName(), null)).toList();

        List<Dtos.Option> majors = majorRepository.findAllWithDept().stream()
                .map(m -> new Dtos.Option(m.getId(), m.getMajorName(), m.getDept().getId())).toList();

        List<Dtos.Option> classes = classInfoRepository.findAllWithMajor().stream()
                .map(c -> new Dtos.Option(c.getId(), c.getClassName(), majorOf(c))).toList();

        List<Dtos.Option> courses = courseRepository.findAllByOrderByIdAsc().stream()
                .map(c -> new Dtos.Option(c.getId(), c.getCourseName(), null)).toList();

        return new Dtos.MetaData(depts, majors, classes,
                List.of("休学", "复学", "转专业", "退学"),
                scoreRepository.findDistinctSemesters(), courses);
    }

    private Long majorOf(ClassInfo c) {
        Major m = c.getMajor();
        return m == null ? null : m.getId();
    }
}
