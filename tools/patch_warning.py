import io

P = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\service\WarningService.java"
s = io.open(P, encoding="utf-8").read()

s = s.replace("""    private final CreditService creditService;

    public WarningService(WarningRecordRepository warningRepository, ScoreRepository scoreRepository,
                          StudentRepository studentRepository, CreditService creditService) {""",
"""    private final CreditService creditService;
    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;

    public WarningService(WarningRecordRepository warningRepository, ScoreRepository scoreRepository,
                          StudentRepository studentRepository, CreditService creditService,
                          TeacherService teacherService, NotificationService notificationService,
                          com.yunorange.edu.repository.SysUserRepository userRepository) {""")

s = s.replace("""        this.creditService = creditService;
    }""",
"""        this.creditService = creditService;
        this.teacherService = teacherService;
        this.notificationService = notificationService;
        this.userRepository = userRepository;
    }

    /** 预警落库后同时给学生和辅导员推一条站内通知 */
    private void notifyWarning(com.yunorange.edu.domain.WarningRecord w) {
        com.yunorange.edu.domain.Student s = w.getStudent();
        Long studentUserId = s.getUserId() != null
                ? s.getUserId()
                : userRepository.findByUsername(s.getStudentNo())
                    .map(com.yunorange.edu.domain.SysUser::getId).orElse(null);
        Long classId = s.getClassInfo() == null ? null : s.getClassInfo().getId();
        Long counselorUserId = classId == null ? null : teacherService.counselorUserIdOfClass(classId);
        notificationService.warning(s.getName(), w.getWarningType() + "：" + w.getDetail(), w.getId(),
                studentUserId, counselorUserId);
    }""")

# 两条规则落库后都推送
s = s.replace("""                w.setDetail("该学期有 " + e.getValue() + " 门课程未通过，请及时参加补考或重修");
                warningRepository.save(w);
                created++;""",
"""                w.setDetail("该学期有 " + e.getValue() + " 门课程未通过，请及时参加补考或重修");
                warningRepository.save(w);
                notifyWarning(w);
                created++;""")

s = s.replace("""                        + " 学分，进度落后 " + CreditService.round2(cs.requiredCredit() - cs.earnedCredit()) + " 学分");
                warningRepository.save(w);
                created++;""",
"""                        + " 学分，进度落后 " + CreditService.round2(cs.requiredCredit() - cs.earnedCredit()) + " 学分");
                warningRepository.save(w);
                notifyWarning(w);
                created++;""")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("WarningService 已接入通知")
