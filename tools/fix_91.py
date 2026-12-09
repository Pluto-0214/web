import docx

DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"

NEW = ("未完成或待完善：① 修改密码接口尚未提供（当前统一由管理员重置为初始密码）；"
       "② 成绩录入与发布接口未开放，成绩当前由种子数据提供，学分与毕业审核链路已完整可算；"
       "③ 院系/专业/班级等基础数据仅提供只读下拉，未做维护界面；"
       "④ 操作日志只记录登录动作，尚未提供日志查询页；"
       "⑤ 权限仍为「角色-权限码」的常量映射，未做成可配置的用户-角色-权限三表模型。")

d = docx.Document(DES)
done = False
for p in d.paragraphs:
    if p.text.startswith("未完成或待完善"):
        p.runs[0].text = NEW
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        done = True
        break
d.save(DES)
print("9.1 未完成清单已更新:", done)
