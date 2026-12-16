package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.ChangeAttachment;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.StudentStatusChange;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ChangeAttachmentRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.StudentStatusChangeRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.time.format.DateTimeFormatter;
import java.util.List;

/**
 * 异动申请附件服务：上传、列表、下载、删除。
 *
 * <p>数据范围：管理员/教务可选全部；辅导员只看本班学生的申请；学生只看自己的申请。
 * 只有草稿状态学生可删附件；归档后不可再上传。</p>
 */
@Service
public class AttachmentService {

    private static final List<String> ALLOWED = List.of("pdf", "jpg", "jpeg", "png", "doc", "docx");
    private static final long MAX_BYTES = 5L * 1024 * 1024;
    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private final ChangeAttachmentRepository attachmentRepository;
    private final StudentStatusChangeRepository changeRepository;
    private final StudentRepository studentRepository;
    private final TeacherService teacherService;
    private final FileStorageService storage;
    private final CurrentUser currentUser;

    public AttachmentService(ChangeAttachmentRepository attachmentRepository,
                             StudentStatusChangeRepository changeRepository,
                             StudentRepository studentRepository,
                             TeacherService teacherService,
                             FileStorageService storage,
                             CurrentUser currentUser) {
        this.attachmentRepository = attachmentRepository;
        this.changeRepository = changeRepository;
        this.studentRepository = studentRepository;
        this.teacherService = teacherService;
        this.storage = storage;
        this.currentUser = currentUser;
    }

    @Transactional
    public Dtos.AttachmentRow upload(Long changeId, MultipartFile file) {
        StudentStatusChange c = getChange(changeId);
        checkAccess(c);
        if ("ARCHIVED".equals(c.getStatus())) {
            throw new BusinessException(409, "申请已归档，不能再上传附件");
        }
        String relative = storage.store(file, "attachments/" + changeId, ALLOWED, MAX_BYTES);
        ChangeAttachment a = new ChangeAttachment();
        a.setChangeId(changeId);
        a.setStoredName(relative);
        String original = file.getOriginalFilename() == null ? "附件" : file.getOriginalFilename();
        a.setFileName(original.length() > 240 ? original.substring(0, 240) : original);
        a.setContentType(file.getContentType());
        a.setFileSize(file.getSize());
        a.setUploadedBy(currentUser.get().getRealName());
        attachmentRepository.save(a);
        return toRow(a);
    }

    @Transactional(readOnly = true)
    public List<Dtos.AttachmentRow> list(Long changeId) {
        StudentStatusChange c = getChange(changeId);
        checkAccess(c);
        return attachmentRepository.findByChangeIdOrderByUploadedAtAsc(changeId).stream().map(this::toRow).toList();
    }

    @Transactional(readOnly = true)
    public DownloadFile download(Long attachmentId) {
        ChangeAttachment a = attachmentRepository.findById(attachmentId)
                .orElseThrow(() -> new BusinessException(404, "附件不存在"));
        checkAccess(getChange(a.getChangeId()));
        byte[] bytes = storage.read(a.getStoredName());
        return new DownloadFile(a.getFileName(), a.getContentType(), bytes);
    }

    @Transactional
    public void delete(Long attachmentId) {
        ChangeAttachment a = attachmentRepository.findById(attachmentId)
                .orElseThrow(() -> new BusinessException(404, "附件不存在"));
        StudentStatusChange c = getChange(a.getChangeId());
        checkAccess(c);
        String role = currentUser.role();
        boolean privileged = "ADMIN".equals(role) || "AFFAIRS".equals(role);
        if (!"DRAFT".equals(c.getStatus()) && !privileged) {
            throw new BusinessException(409, "只有草稿状态的申请可以删除附件");
        }
        storage.delete(a.getStoredName());
        attachmentRepository.delete(a);
    }

    private StudentStatusChange getChange(Long id) {
        return changeRepository.findById(id).orElseThrow(() -> new BusinessException(404, "申请不存在：" + id));
    }

    private void checkAccess(StudentStatusChange c) {
        String role = currentUser.role();
        if ("ADMIN".equals(role) || "AFFAIRS".equals(role)) {
            return;
        }
        Student s = c.getStudent();
        if ("COUNSELOR".equals(role)) {
            List<Long> classes = teacherService.classIdsOfTeacher(currentUser.teacherId());
            if (s.getClassInfo() == null || !classes.contains(s.getClassInfo().getId())) {
                throw new BusinessException(403, "只能查看本班学生的附件");
            }
            return;
        }
        if ("STUDENT".equals(role)) {
            Long own = studentRepository.findByUserId(currentUser.id()).map(Student::getId).orElse(null);
            if (own == null || !own.equals(s.getId())) {
                throw new BusinessException(403, "只能操作自己的申请");
            }
            return;
        }
        throw new BusinessException(403, "无权访问该附件");
    }

    private Dtos.AttachmentRow toRow(ChangeAttachment a) {
        return new Dtos.AttachmentRow(a.getId(), a.getFileName(), a.getFileSize(), a.getContentType(),
                a.getUploadedBy(), a.getUploadedAt() == null ? null : TIME_FMT.format(a.getUploadedAt()));
    }

    public record DownloadFile(String fileName, String contentType, byte[] bytes) {
    }
}
