<template>
  <div>
    <div class="grid-2">
      <div class="card panel">
        <div class="panel-head">
          <h3>技术栈</h3>
          <span class="script">Stack</span>
        </div>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="前端">Vue 3 + Vite + Element Plus（组合式 API）</el-descriptions-item>
          <el-descriptions-item label="状态与请求">Pinia、Axios（拦截器统一带令牌）</el-descriptions-item>
          <el-descriptions-item label="后端">Spring Boot 3.2.5 + Spring Security 6</el-descriptions-item>
          <el-descriptions-item label="持久层">Spring Data JPA（Hibernate 6.4），ddl-auto=none</el-descriptions-item>
          <el-descriptions-item label="数据库">MySQL 8.0 · edu_affairs · 13 张表</el-descriptions-item>
          <el-descriptions-item label="鉴权">JWT（jjwt 0.12.6）+ RBAC 权限码</el-descriptions-item>
          <el-descriptions-item label="接口文档">Knife4j 4.5（/doc.html 可在线调试）</el-descriptions-item>
          <el-descriptions-item label="后端端口">http://localhost:8317</el-descriptions-item>
        </el-descriptions>
      </div>

      <div class="card panel">
        <div class="panel-head">
          <h3>代码怎么读</h3>
          <span class="script">Guide</span>
        </div>
        <div class="tiny" style="line-height: 2">
          ① 先看 <b>domain</b> 包：13 个实体就是 13 张表，字段注释对应数据字典。<br />
          ② 再看 <b>repository</b>：方法名即查询语义，join fetch 解决 N+1。<br />
          ③ <b>service</b> 是业务核心：状态机在 StatusChangeService，学分口径在 CreditService，
          毕业规则在 GraduationService。<br />
          ④ <b>web</b> 只做收参数与 @PreAuthorize 鉴权。<br />
          ⑤ 前端：<b>router</b> 管路由与守卫，<b>stores</b> 管登录态，<b>views</b> 一页一个视图，
          <b>utils/charts.js</b> 用手写 SVG 画图。
        </div>
      </div>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <div class="panel-head">
        <h3>接口清单</h3>
        <span class="script">RESTful API</span>
      </div>
      <el-table :data="apis" size="small" max-height="420">
        <el-table-column label="方法" width="90">
          <template #default="{ row }">
            <el-tag :type="methodType(row.method)" effect="plain" round size="small">{{ row.method }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="path" label="路径" min-width="280" />
        <el-table-column prop="desc" label="说明" min-width="220" />
        <el-table-column label="鉴权" width="90">
          <template #default="{ row }">{{ row.auth ? '是' : '否' }}</template>
        </el-table-column>
      </el-table>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <div class="panel-head">
        <h3>小组分工</h3>
        <span class="script">2 人</span>
      </div>
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item label="谭程（组长）">
          后端业务与数据库文档：JWT + RBAC、异动审批状态机与乐观锁、毕业审核规则、数据模型与建表脚本、数据字典与文档
        </el-descriptions-item>
        <el-descriptions-item label="司宾凯">
          前端页面与报表导出：登录页与视觉规范、学籍列表页、驾驶舱图表、Excel 导出
        </el-descriptions-item>
      </el-descriptions>
    </div>
  </div>
</template>

<script setup>
const apis = [
  { method: 'POST', path: '/api/auth/login', desc: '登录，签发 JWT', auth: false },
  { method: 'GET', path: '/api/auth/me', desc: '当前用户与权限码', auth: true },
  { method: 'GET', path: '/api/students/page', desc: '学籍分页 + 条件查询', auth: true },
  { method: 'GET', path: '/api/students/{id}', desc: '学籍详情（含异动与学分）', auth: true },
  { method: 'GET', path: '/api/students/me', desc: '学生查本人档案', auth: true },
  { method: 'POST', path: '/api/students', desc: '新增学籍', auth: true },
  { method: 'PUT', path: '/api/students/{id}', desc: '修改学籍', auth: true },
  { method: 'DELETE', path: '/api/students/{id}', desc: '删除学籍（外键保护）', auth: true },
  { method: 'GET', path: '/api/status-changes/page', desc: '异动申请分页', auth: true },
  { method: 'GET', path: '/api/status-changes/{id}', desc: '异动详情', auth: true },
  { method: 'POST', path: '/api/status-changes', desc: '创建草稿', auth: true },
  { method: 'POST', path: '/api/status-changes/{id}/submit', desc: '提交审批', auth: true },
  { method: 'POST', path: '/api/status-changes/{id}/audit', desc: '审核（通过/驳回）', auth: true },
  { method: 'POST', path: '/api/status-changes/{id}/archive', desc: '归档', auth: true },
  { method: 'GET', path: '/api/credits/{studentId}', desc: '学分进度与 GPA', auth: true },
  { method: 'POST', path: '/api/graduation/audit/batch', desc: '批量毕业预审', auth: true },
  { method: 'GET', path: '/api/graduation/page', desc: '预审结果分页', auth: true },
  { method: 'GET', path: '/api/warnings/page', desc: '预警列表', auth: true },
  { method: 'POST', path: '/api/warnings/generate', desc: '按规则生成预警', auth: true },
  { method: 'GET', path: '/api/dashboard/summary', desc: '驾驶舱聚合数据', auth: true },
  { method: 'GET', path: '/api/meta', desc: '院系/专业/班级/学期', auth: true }
]

const methodType = (m) => ({ GET: 'primary', POST: 'warning', PUT: 'success', DELETE: 'danger' }[m] || 'info')
</script>
