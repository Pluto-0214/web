<template>
  <div v-if="me">
    <div class="card panel">
      <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 16px">
        <div style="width: 52px; height: 52px; border-radius: 16px; background: linear-gradient(140deg, #4d8bf7, #1b52c4); color: #fff; display: grid; place-items: center; font-size: 20px; font-weight: 700">
          {{ me.realName?.slice(0, 1) }}
        </div>
        <div>
          <h2 style="margin: 0">{{ me.realName }} <span class="tiny">（{{ me.username }}）</span></h2>
          <div class="tiny" style="margin-top: 4px">{{ me.roleName }} · {{ me.deptName || '未设置所属院系' }}</div>
        </div>
        <el-tag style="margin-left: auto" effect="light" round>{{ me.roleName }}</el-tag>
      </div>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="账号">{{ me.username }}</el-descriptions-item>
        <el-descriptions-item label="角色">{{ me.roleName }}（{{ me.roleCode }}）</el-descriptions-item>
        <el-descriptions-item label="所属院系">{{ me.deptName || '—' }}</el-descriptions-item>
        <el-descriptions-item v-if="me.teacherNo" label="工号">{{ me.teacherNo }}</el-descriptions-item>
        <el-descriptions-item v-if="me.teacherType" label="教师类型">
          {{ me.teacherType === 'COUNSELOR' ? '辅导员' : '任课老师' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="me.title" label="职称">{{ me.title }}</el-descriptions-item>
        <el-descriptions-item v-if="me.phone" label="联系电话">{{ me.phone }}</el-descriptions-item>
        <el-descriptions-item v-if="me.studentNo" label="学号">{{ me.studentNo }}</el-descriptions-item>
        <el-descriptions-item v-if="me.className" label="班级">{{ me.className }}</el-descriptions-item>
        <el-descriptions-item v-if="me.majorName" label="专业">{{ me.majorName }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <div v-if="me.roleCode === 'COUNSELOR'" class="card panel" style="margin-top: 14px">
      <div class="panel-head">
        <h3 style="margin: 0">我管理的班级</h3>
        <span class="tiny" style="margin-left: auto">辅导员只能查看与管理这些班级的学生、异动、预警与成绩；调整班级请联系管理员在「用户管理 → 管理班级」中分配</span>
      </div>
      <el-empty v-if="!me.classes.length" description="尚未分配管理班级，请联系管理员" :image-size="60" />
      <el-table v-else :data="me.classes" stripe>
        <el-table-column prop="className" label="班级" width="140" />
        <el-table-column prop="majorName" label="专业" min-width="160" />
        <el-table-column prop="deptName" label="院系" min-width="180" />
        <el-table-column label="年级" width="80"><template #default="{ row }">{{ row.grade }} 级</template></el-table-column>
        <el-table-column label="学生人数" width="100"><template #default="{ row }">{{ row.studentCount }} 人</template></el-table-column>
      </el-table>
      <div style="margin-top: 10px">
        <el-button link type="primary" @click="router.push({ name: 'students' })">前往「学籍档案」查看本班学生</el-button>
      </div>
    </div>

    <div v-if="me.roleCode === 'TEACHER'" class="card panel" style="margin-top: 14px">
      <div class="panel-head"><h3 style="margin: 0">我任教的课程</h3></div>
      <el-empty v-if="!me.courses.length" description="尚未分配任教课程" :image-size="60" />
      <el-table v-else :data="me.courses" stripe>
        <el-table-column prop="courseNo" label="课程编号" width="120" />
        <el-table-column prop="courseName" label="课程名称" min-width="180" />
        <el-table-column label="学分" width="90"><template #default="{ row }">{{ row.credit }}</template></el-table-column>
      </el-table>
    </div>

    <div v-if="me.roleCode === 'STUDENT'" class="card panel" style="margin-top: 14px">
      <div class="panel-head"><h3 style="margin: 0">我的学籍</h3></div>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学号">{{ me.studentNo }}</el-descriptions-item>
        <el-descriptions-item label="班级">{{ me.className }}</el-descriptions-item>
        <el-descriptions-item label="专业">{{ me.majorName }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top: 12px">
        <el-button link type="primary" @click="router.push({ name: 'mine' })">前往「我的学籍」查看完整档案</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { profileApi } from '../api'

const router = useRouter()
const me = ref(null)

onMounted(async () => {
  me.value = await profileApi.me()
})
</script>
