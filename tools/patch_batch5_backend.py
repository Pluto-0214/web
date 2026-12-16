# -*- coding: utf-8 -*-
"""第 5 批后端：学生档案扩展字段与脱敏、照片、归档；附件已单独成文件。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
LOG = []


def read(rel):
    return io.open(BASE + "\\" + rel, encoding="utf-8").read()


def write(rel, s):
    io.open(BASE + "\\" + rel, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- Student entity ----------
s = read("domain\\Student.java")
s = rep(s, """    @Column(length = 20)
    private String phone;""",
"""    @Column(length = 20)
    private String phone;

    @Column(name = "id_card", length = 18)
    private String idCard;

    @Column(length = 255)
    private String address;

    @Column(name = "guardian_name", length = 50)
    private String guardianName;

    @Column(name = "guardian_phone", length = 20)
    private String guardianPhone;

    @Column(name = "photo_path", length = 255)
    private String photoPath;

    @Column(nullable = false)
    private Integer archived = 0;

    @Column(name = "archived_at")
    private LocalDateTime archivedAt;""", "Student 字段")
if "import java.time.LocalDateTime;" not in s:
    s = s.replace("import lombok.Setter;", "import lombok.Setter;\n\nimport java.time.LocalDateTime;")
write("domain\\Student.java", s)

# ---------- Dtos ----------
s = read("dto\\Dtos.java")
s = rep(s, """    public record StudentRow(Long id, String studentNo, String name, String gender,
                             Long classId, String className, String majorName, String deptName,
                             Integer enrollYear, String status, String phone, String email) {
    }""",
"""    public record StudentRow(Long id, String studentNo, String name, String gender,
                             Long classId, String className, String majorName, String deptName,
                             Integer enrollYear, String status, String phone, String email,
                             String idCard, String address, String guardianName, String guardianPhone,
                             String photoUrl, Integer archived) {
    }

    /** 学生归档记录 */
    public record StudentArchiveRow(Long id, String archiveType, String reason, String archivedBy,
                                    String archivedAt) {
    }

    public record StudentArchiveRequest(String archiveType, String reason) {
    }

    /** 附件行 */
    public record AttachmentRow(Long id, String fileName, Long fileSize, String contentType,
                                String uploadedBy, String uploadedAt) {
    }

    /** 照片文件 */
    public record PhotoFile(String contentType, byte[] bytes) {
    }""", "Dtos StudentRow 扩展")
s = rep(s, """    public record StudentDetail(StudentRow base, List<StatusChangeRow> changes, CreditSummary credit) {
    }""",
"""    public record StudentDetail(StudentRow base, List<StatusChangeRow> changes, CreditSummary credit,
                                List<StudentArchiveRow> archives) {
    }""", "Dtos StudentDetail")
s = rep(s, """    public record StudentSaveRequest(String studentNo, String name, String gender, Long classId,
                                     Integer enrollYear, String status, String phone, String email) {
    }""",
"""    public record StudentSaveRequest(String studentNo, String name, String gender, Long classId,
                                     Integer enrollYear, String status, String phone, String email,
                                     String idCard, String address, String guardianName, String guardianPhone) {
    }""", "Dtos StudentSaveRequest")
write("dto\\Dtos.java", s)

# ---------- StudentService ----------
s = read("service\\StudentService.java")
s = rep(s, """    private final ScopeHelper scopeHelper;""",
"""    private final ScopeHelper scopeHelper;
    private final com.yunorange.edu.repository.StudentArchiveRepository archiveRepository;
    private final FileStorageService fileStorage;""", "StudentService 字段")
s = rep(s, """                          ScopeHelper scopeHelper) {""",
"""                          ScopeHelper scopeHelper,
                          com.yunorange.edu.repository.StudentArchiveRepository archiveRepository,
                          FileStorageService fileStorage) {""", "StudentService 构造")
s = rep(s, """        this.scopeHelper = scopeHelper;
    }""",
"""        this.scopeHelper = scopeHelper;
        this.archiveRepository = archiveRepository;
        this.fileStorage = fileStorage;
    }""", "StudentService 赋值")

s = rep(s, """        Dtos.CreditSummary credit = creditService.summary(id);
        return new Dtos.StudentDetail(base, changes, credit);""",
"""        Dtos.CreditSummary credit = creditService.summary(id);
        List<Dtos.StudentArchiveRow> archives = archiveRepository.findByStudentIdOrderByArchivedAtDesc(id)
                .stream().map(this::toArchiveRow).toList();
        return new Dtos.StudentDetail(base, changes, credit, archives);""", "StudentService detail")

s = rep(s, """        s.setStatus(StringUtils.hasText(req.status()) ? req.status() : "在读");
        s.setPhone(req.phone());
        s.setEmail(req.email());
    }""",
"""        s.setStatus(StringUtils.hasText(req.status()) ? req.status() : "在读");
        s.setIdCard(req.idCard());
        s.setAddress(req.address());
        s.setGuardianName(req.guardianName());
        s.setGuardianPhone(req.guardianPhone());
        s.setPhone(req.phone());
        s.setEmail(req.email());
    }""", "StudentService apply")

s = rep(s, """        return new Dtos.StudentRow(s.getId(), s.getStudentNo(), s.getName(), s.getGender(), classId,
                className, majorName, deptName, s.getEnrollYear(), s.getStatus(), s.getPhone(), s.getEmail());
    }""",
"""        // 脱敏：管理员与学生本人看明文；辅导员与教务看脱敏值
        String role = currentUser.role();
        boolean full = "ADMIN".equals(role) || ("STUDENT".equals(role) && isSelf(s));
        String idCard = full ? s.getIdCard() : maskIdCard(s.getIdCard());
        String phone = full ? s.getPhone() : maskPhone(s.getPhone());
        String email = full ? s.getEmail() : maskEmail(s.getEmail());
        String address = full ? s.getAddress() : maskAddress(s.getAddress());
        String guardianPhone = full ? s.getGuardianPhone() : maskPhone(s.getGuardianPhone());
        String photoUrl = StringUtils.hasText(s.getPhotoPath()) ? "/api/students/" + s.getId() + "/photo" : null;
        return new Dtos.StudentRow(s.getId(), s.getStudentNo(), s.getName(), s.getGender(), classId,
                className, majorName, deptName, s.getEnrollYear(), s.getStatus(), phone, email,
                idCard, address, s.getGuardianName(), guardianPhone, photoUrl,
                s.getArchived() == null ? 0 : s.getArchived());
    }

    private boolean isSelf(Student s) {
        Long own = studentRepository.findByUserId(currentUser.id()).map(Student::getId).orElse(null);
        return own != null && own.equals(s.getId());
    }

    private static String maskIdCard(String v) {
        if (!StringUtils.hasText(v)) return v;
        if (v.length() <= 7) return "****";
        return v.substring(0, 3) + "***********" + v.substring(v.length() - 4);
    }

    private static String maskPhone(String v) {
        if (!StringUtils.hasText(v)) return v;
        if (v.length() < 7) return "****";
        return v.substring(0, 3) + "****" + v.substring(v.length() - 4);
    }

    private static String maskEmail(String v) {
        if (!StringUtils.hasText(v)) return v;
        int at = v.indexOf('@');
        if (at <= 1) return "***" + (at >= 0 ? v.substring(at) : "");
        return v.substring(0, 2) + "***" + v.substring(at);
    }

    private static String maskAddress(String v) {
        if (!StringUtils.hasText(v)) return v;
        return v.length() <= 6 ? v.substring(0, Math.min(2, v.length())) + "***" : v.substring(0, 6) + "****";
    }

    private Dtos.StudentArchiveRow toArchiveRow(com.yunorange.edu.domain.StudentArchive a) {
        return new Dtos.StudentArchiveRow(a.getId(), a.getArchiveType(), a.getReason(), a.getArchivedBy(),
                a.getArchivedAt() == null ? null : TIME_FMT.format(a.getArchivedAt()));
    }

    /** 毕业 / 退学归档：写入归档记录并把学籍置为只读 */
    @Transactional
    public Dtos.StudentArchiveRow archive(Long id, Dtos.StudentArchiveRequest req) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "该学生已归档，不可重复办理");
        }
        String type = req == null ? null : req.archiveType();
        if (!"毕业".equals(type) && !"退学".equals(type)) {
            throw new BusinessException("归档类型只能是「毕业」或「退学」");
        }
        if ("毕业".equals(type)) {
            boolean pass = auditRepository.findByStudent_IdOrderByAuditTimeDesc(id).stream()
                    .anyMatch(a -> "PASS".equals(a.getResult()));
            if (!pass) {
                throw new BusinessException(409, "该学生尚未通过毕业预审，不能办理毕业归档");
            }
        }
        if ("退学".equals(type) && !"退学".equals(s.getStatus())) {
            throw new BusinessException(409, "该学生当前学籍状态不是「退学」，请先通过异动审批办理退学");
        }
        s.setStatus(type);
        s.setArchived(1);
        s.setArchivedAt(java.time.LocalDateTime.now());
        studentRepository.save(s);
        com.yunorange.edu.domain.StudentArchive a = new com.yunorange.edu.domain.StudentArchive();
        a.setStudentId(id);
        a.setArchiveType(type);
        a.setReason(StringUtils.hasText(req.reason()) ? req.reason().trim() : type + "归档");
        a.setArchivedBy(currentUser.get().getRealName());
        archiveRepository.save(a);
        return toArchiveRow(a);
    }

    @Transactional(readOnly = true)
    public List<Dtos.StudentArchiveRow> archives(Long id) {
        return archiveRepository.findByStudentIdOrderByArchivedAtDesc(id).stream().map(this::toArchiveRow).toList();
    }

    /** 上传学生照片（jpg/png，≤2MB） */
    @Transactional
    public void uploadPhoto(Long id, org.springframework.web.multipart.MultipartFile file) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "已归档学生不可修改");
        }
        String relative = fileStorage.store(file, "photos", List.of("jpg", "jpeg", "png"), 2L * 1024 * 1024);
        String old = s.getPhotoPath();
        s.setPhotoPath(relative);
        studentRepository.save(s);
        if (StringUtils.hasText(old) && !old.equals(relative)) {
            fileStorage.delete(old);
        }
    }

    @Transactional(readOnly = true)
    public Dtos.PhotoFile photo(Long id) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        checkReadable(s);
        if (!StringUtils.hasText(s.getPhotoPath())) {
            throw new BusinessException(404, "该学生未上传照片");
        }
        String type = s.getPhotoPath().toLowerCase().endsWith(".png") ? "image/png" : "image/jpeg";
        return new Dtos.PhotoFile(type, fileStorage.read(s.getPhotoPath()));
    }""", "StudentService toRow 脱敏+归档+照片")

# update 防归档修改
s = rep(s, """        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        // 学号唯一性校验要排除自己，否则「不改学号直接保存」也会报冲突""",
"""        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "该学生已归档，学籍为只读，不能修改");
        }
        // 学号唯一性校验要排除自己，否则「不改学号直接保存」也会报冲突""", "StudentService update 只读")
s = rep(s, """        Student student = studentRepository.findById(id)""",
"""        Student student = studentRepository.findById(id)
                .map(x -> {
                    if (x.getArchived() != null && x.getArchived() == 1) {
                        throw new BusinessException(409, "该学生已归档，不能删除");
                    }
                    return x;
                })
""", "StudentService delete guard placeholder") if False else s

write("service\\StudentService.java", s)

# 校验身份证格式（validate 尾部）
s = read("service\\StudentService.java")
s = rep(s, """        if (req.gender() == null || !List.of("男", "女").contains(req.gender())) {
            throw new BusinessException("性别只能为男或女");
        }
    }""",
"""        if (req.gender() == null || !List.of("男", "女").contains(req.gender())) {
            throw new BusinessException("性别只能为男或女");
        }
        if (StringUtils.hasText(req.idCard()) && !req.idCard().trim().matches("\\\\d{17}[\\\\dXx]")) {
            throw new BusinessException("身份证号格式不正确（18 位）");
        }
    }""", "StudentService validate")
write("service\\StudentService.java", s)

# ---------- StudentController：照片与归档 ----------
s = read("web\\StudentController.java")
s = rep(s, """    @GetMapping("/me")""",
"""    @PostMapping("/{id}/photo")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "上传学生照片", description = "jpg/png，≤2MB")
    public ApiResponse<Void> uploadPhoto(@PathVariable Long id,
                                        @RequestParam("file") org.springframework.web.multipart.MultipartFile file) {
        studentService.uploadPhoto(id, file);
        return ApiResponse.ok("照片已上传", null);
    }

    @GetMapping("/{id}/photo")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','COUNSELOR','STUDENT')")
    @Operation(summary = "查看学生照片")
    public org.springframework.http.ResponseEntity<byte[]> photo(@PathVariable Long id) {
        Dtos.PhotoFile f = studentService.photo(id);
        return org.springframework.http.ResponseEntity.ok()
                .contentType(org.springframework.http.MediaType.parseMediaType(f.contentType()))
                .body(f.bytes());
    }

    @PostMapping("/{id}/archive")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "毕业/退学归档", description = "毕业需先通过预审；退学要求学籍状态为退学；归档后学籍只读")
    public ApiResponse<Dtos.StudentArchiveRow> archive(@PathVariable Long id,
                                                       @RequestBody Dtos.StudentArchiveRequest req) {
        return ApiResponse.ok("已归档", studentService.archive(id, req));
    }

    @GetMapping("/{id}/archives")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "归档记录")
    public ApiResponse<java.util.List<Dtos.StudentArchiveRow>> archives(@PathVariable Long id) {
        return ApiResponse.ok(studentService.archives(id));
    }

    @GetMapping("/me")""", "StudentController photo/archive")
if "import io.swagger.v3.oas.annotations.Operation;" not in s:
    s = s.replace("import io.swagger.v3.oas.annotations.tags.Tag;", "import io.swagger.v3.oas.annotations.Operation;\nimport io.swagger.v3.oas.annotations.tags.Tag;")
write("web\\StudentController.java", s)

# ---------- ImportService: StudentSaveRequest 加 4 个 null ----------
s = read("service\\ImportService.java")
s = rep(s, """                    Dtos.StudentSaveRequest req = new Dtos.StudentSaveRequest(no, name, gender, classId,
                            year, StringUtils.hasText(status) ? status : "在读",
                            StringUtils.hasText(phone) ? phone : null,
                            StringUtils.hasText(email) ? email : null);""",
"""                    Dtos.StudentSaveRequest req = new Dtos.StudentSaveRequest(no, name, gender, classId,
                            year, StringUtils.hasText(status) ? status : "在读",
                            StringUtils.hasText(phone) ? phone : null,
                            StringUtils.hasText(email) ? email : null,
                            null, null, null, null);""", "ImportService StudentSaveRequest")
write("service\\ImportService.java", s)

# ---------- application.yml：上传目录 ----------
p = r"D:\JavaClass\Final_Project\src\main\resources\application.yml"
s = io.open(p, encoding="utf-8").read()
if "upload:" not in s:
    s = s.replace("""  security:""", """  upload:
    # 附件与照片的本地存储目录（相对项目根目录）
    dir: uploads
  security:""")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    LOG.append("ok: application.yml upload")

io.open(r"D:\JavaClass\Final_Project\tools\_patch_batch5_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
