<template>
  <div v-if="detail">
    <div style="display: flex; align-items: center; gap: 14px; flex-wrap: wrap">
      <div
        style="width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center; color: #fff; font-weight: 700; font-size: 18px; background: linear-gradient(135deg, #7fb0ff, #2b6be8)"
      >
        {{ (detail.base.name || '?').slice(0, 1) }}
      </div>
      <div>
        <div style="font-size: 19px; font-weight: 800; letter-spacing: 1px">
          {{ detail.base.name }}
          <el-tag :type="statusType(detail.base.status)" effect="light" round>{{ detail.base.status }}</el-tag>
        </div>
        <div class="tiny" style="margin-top: 4px">
          {{ detail.base.studentNo }} · {{ detail.base.className }} · {{ detail.base.majorName }}
        </div>
      </div>
    </div>

    <el-divider content-position="left">基本信息</el-divider>
    <el-row :gutter="16">
      <el-col :span="8"><div class="tiny">院系</div><b>{{ detail.base.deptName }}</b></el-col>
      <el-col :span="8"><div class="tiny">入学年份</div><b>{{ detail.base.enrollYear }} 级</b></el-col>
      <el-col :span="8"><div class="tiny">性别</div><b>{{ detail.base.gender }}</b></el-col>
      <el-col :span="8" style="margin-top: 10px"><div class="tiny">联系电话</div><b>{{ dash(detail.base.phone) }}</b></el-col>
      <el-col :span="8" style="margin-top: 10px"><div class="tiny">邮箱</div><b>{{ dash(detail.base.email) }}</b></el-col>
      <el-col :span="8" style="margin-top: 10px"><div class="tiny">累计绩点 GPA</div><b>{{ detail.credit.gpa }} / 4.0</b></el-col>
    </el-row>

    <el-divider content-position="left">学分进度</el-divider>
    <div style="display: flex; gap: 22px; align-items: center; flex-wrap: wrap">
      <div style="position: relative">
        <div v-html="ringSvg"></div>
        <div style="position: absolute; inset: 0; display: grid; place-items: center; text-align: center">
          <div>
            <strong style="font-size: 21px">{{ detail.credit.percent }}%</strong>
            <div class="tiny">CREDITS</div>
          </div>
        </div>
      </div>
      <div style="flex: 1; min-width: 220px">
        <bar-row label="总学分" :got="detail.credit.earnedCredit" :need="detail.credit.requiredCredit" />
        <bar-row label="必修学分" :got="detail.credit.earnedRequired" :need="detail.credit.requiredRequired" color="#ef6420" />
        <bar-row
          label="选修学分"
          :got="Math.max(0, detail.credit.earnedCredit - detail.credit.earnedRequired)"
          :need="Math.max(0, detail.credit.requiredCredit - detail.credit.requiredRequired)"
          color="#c2d43a"
        />
      </div>
    </div>

    <el-divider content-position="left">课程成绩</el-divider>
    <div class="tiny" style="margin: -4px 0 8px; line-height: 1.8">
      必修课程按专业培养方案固定展示（同专业学生一致）；选修课程只显示已修读的；老师改分后尚未由院系教务发布的显示「待发布」。
    </div>
    <el-table :data="visibleCourses" size="small" max-height="260" empty-text="暂无课程成绩">
      <el-table-column prop="courseNo" label="课程号" width="100" />
      <el-table-column prop="courseName" label="课程名" min-width="150" />
      <el-table-column prop="courseType" label="性质" width="70" />
      <el-table-column prop="credit" label="学分" width="70" />
      <el-table-column label="成绩" width="70">
        <template #default="{ row }">{{ dash(row.score) }}</template>
      </el-table-column>
      <el-table-column label="绩点" width="70">
        <template #default="{ row }">{{ dash(row.gradePoint) }}</template>
      </el-table-column>
      <el-table-column label="结果" width="90">
        <template #default="{ row }">
          <el-tag v-if="row.pending" type="warning" effect="plain" round size="small">待发布</el-tag>
          <el-tag v-else-if="row.score === null || row.score === undefined" type="info" effect="plain" round size="small">未修</el-tag>
          <el-tag v-else-if="row.pass" type="success" effect="plain" round size="small">通过</el-tag>
          <el-tag v-else type="danger" effect="plain" round size="small">未通过</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <el-divider content-position="left">学籍异动</el-divider>
    <div v-if="!detail.changes.length" class="tiny">暂无学籍异动记录</div>
    <el-timeline v-else>
      <el-timeline-item
        v-for="c in detail.changes"
        :key="c.id"
        :timestamp="c.applyTime"
        :type="timelineType(c.status)"
      >
        <div>
          <b>{{ c.changeType }}</b>
          <el-tag :class="changeStatusClass(c.status)" effect="plain" round size="small" style="margin-left: 8px">
            {{ changeStatusText(c.status) }}
          </el-tag>
        </div>
        <div class="tiny" style="margin-top: 4px">{{ c.reason }}</div>
        <div v-if="c.auditOpinion" class="tiny">审核意见：{{ c.auditOpinion }} · {{ c.auditBy }}</div>
      </el-timeline-item>
    </el-timeline>
  </div>
</template>

<script setup>
import { computed, defineComponent, h } from 'vue'
import { ring } from '../utils/charts'
import { dash, changeStatusClass, changeStatusText } from '../utils/format'

const props = defineProps({ detail: { type: Object, default: null } })
const ringSvg = computed(() => (props.detail ? ring(props.detail.credit.percent) : ''))
// 必修课程按专业培养方案固定展示（同专业每个学生都相同）；
// 选修课程只显示已修读（有成绩或待发布）的；未修读的选修课程不显示。
const visibleCourses = computed(() =>
  (props.detail?.credit?.courses || []).filter(
    (c) => c.courseType === '必修' || c.score !== null || c.pending === true
  )
)

const STATUS_TYPE = { 在读: 'success', 休学: 'warning', 转专业: 'primary', 退学: 'danger', 毕业: 'info' }
function statusType(s) {
  return STATUS_TYPE[s] || 'info'
}
function timelineType(status) {
  if (status === 'REJECTED') return 'danger'
  if (status === 'ARCHIVED') return 'info'
  if (status === 'APPROVED') return 'success'
  return 'primary'
}

/** 学分进度条：用柱状条展示 已修/要求 */
const BarRow = defineComponent({
  props: { label: String, got: Number, need: Number, color: { type: String, default: '#2b6be8' } },
  setup(p) {
    return () => {
      const percent = p.need > 0 ? Math.min(100, Math.round((p.got / p.need) * 100)) : 0
      return h('div', { style: 'margin-bottom:10px;font-size:12px' }, [
        h('div', { style: 'display:flex;justify-content:space-between;color:#4a6b96;margin-bottom:5px' }, [
          h('span', p.label),
          h('span', `${p.got} / ${p.need}`)
        ]),
        h('div', { style: 'height:7px;border-radius:99px;background:#eef5fd;overflow:hidden' }, [
          h('i', { style: `display:block;height:100%;width:${percent}%;border-radius:99px;background:${p.color}` })
        ])
      ])
    }
  }
})
</script>
