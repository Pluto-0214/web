package com.yunorange.edu.service;

import com.yunorange.edu.dto.Dtos;
import org.apache.poi.ss.usermodel.*;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.springframework.stereotype.Service;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;

/**
 * Excel 导出服务（对应功能 RPT-02 / 接口 API-22）。
 *
 * <p>用 Apache POI 生成 .xlsx：表头加粗并填充浅蓝底色、冻结首行、按内容自适应列宽。
 * 导出的是「当前筛选条件下的全部记录」，不是当前页，所以前端不需要翻页后再导。</p>
 */
@Service
public class ExcelExportService {

    private static final DateTimeFormatter STAMP = DateTimeFormatter.ofPattern("yyyyMMdd-HHmm");

    /** 学籍名册 */
    public byte[] students(List<Dtos.StudentRow> rows) throws IOException {
        String[] headers = {"学号", "姓名", "性别", "班级", "专业", "院系", "年级", "学籍状态", "联系电话", "邮箱"};
        List<String[]> data = rows.stream().map(s -> new String[]{
                s.studentNo(), s.name(), s.gender(), s.className(), s.majorName(), s.deptName(),
                s.enrollYear() == null ? "" : s.enrollYear() + "级",
                s.status(),
                nullSafe(s.phone()), nullSafe(s.email())
        }).toList();
        return write("学籍名册", headers, data);
    }

    /** 毕业审核结果 */
    public byte[] graduation(List<Dtos.GraduationRow> rows) throws IOException {
        String[] headers = {"学号", "姓名", "专业", "年级", "状态", "审核方式", "审核人", "已修学分", "GPA", "未通过原因/说明", "审核时间"};
        List<String[]> data = rows.stream().map(g -> new String[]{
                g.studentNo(), g.studentName(), g.majorName(),
                g.grade() == null ? "" : g.grade() + "级",
                "MANUAL".equals(g.auditMode())
                        ? ("PASS".equals(g.result()) ? "通过" : "未通过") : "待审核",
                "MANUAL".equals(g.auditMode()) ? "人工审核" : "系统预审",
                nullSafe(g.auditor()),
                g.totalCredit() == null ? "" : String.valueOf(g.totalCredit()),
                g.gpa() == null ? "" : String.valueOf(g.gpa()),
                nullSafe(g.failReason()), nullSafe(g.auditTime())
        }).toList();
        return write("毕业审核结果", headers, data);
    }

    /** 文件名：学籍名册_20261209-1530.xlsx */
    public String timestamp() {
        return LocalDateTime.now().format(STAMP);
    }

    /* ==================== 内部实现 ==================== */

    private byte[] write(String sheetName, String[] headers, List<String[]> data) throws IOException {
        try (Workbook wb = new XSSFWorkbook(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            Sheet sheet = wb.createSheet(sheetName);

            // 表头样式：加粗 + 浅蓝底 + 细边框
            Font headFont = wb.createFont();
            headFont.setBold(true);
            headFont.setFontHeightInPoints((short) 11);

            CellStyle headStyle = wb.createCellStyle();
            headStyle.setFont(headFont);
            headStyle.setFillForegroundColor(IndexedColors.PALE_BLUE.getIndex());
            headStyle.setFillPattern(FillPatternType.SOLID_FOREGROUND);
            headStyle.setAlignment(HorizontalAlignment.CENTER);
            headStyle.setVerticalAlignment(VerticalAlignment.CENTER);
            thinBorder(headStyle);

            CellStyle bodyStyle = wb.createCellStyle();
            bodyStyle.setVerticalAlignment(VerticalAlignment.CENTER);
            thinBorder(bodyStyle);

            Row head = sheet.createRow(0);
            head.setHeightInPoints(22);
            for (int i = 0; i < headers.length; i++) {
                Cell cell = head.createCell(i);
                cell.setCellValue(headers[i]);
                cell.setCellStyle(headStyle);
            }

            for (int r = 0; r < data.size(); r++) {
                Row row = sheet.createRow(r + 1);
                String[] values = data.get(r);
                for (int c = 0; c < headers.length; c++) {
                    Cell cell = row.createCell(c);
                    cell.setCellValue(c < values.length ? values[c] : "");
                    cell.setCellStyle(bodyStyle);
                }
            }

            // 列宽自适应：中文按 2 个字符估算，最长 40，最短 10
            for (int c = 0; c < headers.length; c++) {
                int width = headers[c].length() * 2;
                for (String[] row : data) {
                    if (c < row.length) {
                        width = Math.max(width, displayWidth(row[c]));
                    }
                }
                sheet.setColumnWidth(c, Math.min(40, Math.max(10, width + 4)) * 256);
            }

            sheet.createFreezePane(0, 1);
            wb.write(out);
            return out.toByteArray();
        }
    }

    private void thinBorder(CellStyle style) {
        style.setBorderTop(BorderStyle.THIN);
        style.setBorderBottom(BorderStyle.THIN);
        style.setBorderLeft(BorderStyle.THIN);
        style.setBorderRight(BorderStyle.THIN);
    }

    private int displayWidth(String s) {
        if (s == null) return 0;
        int w = 0;
        for (char ch : s.toCharArray()) {
            w += (ch > 255) ? 2 : 1;
        }
        return w;
    }

    private String nullSafe(String s) {
        return s == null ? "" : s;
    }
}
