<template>
  <div>
    <section class="hero">
      <div style="position: relative; z-index: 2; display: flex; gap: 24px; align-items: center; flex-wrap: wrap">
        <div>
          <h2>{{ greeting() }}，{{ store.user?.realName }}</h2>
          <p>
            当前有 <b>{{ data.pendingChanges }}</b> 条学籍异动等待审核、<b>{{ data.warningOpen }}</b> 条学业预警未处理。
            学分与毕业审核的判定口径统一由后端计算，保证驾驶舱与学生详情页的数字一致。
          </p>
        </div>
        <div class="hero-badge">
          <strong>{{ todayText() }}</strong>
          <span>Academic Affairs · Route 03</span>
        </div>
      </div>
      <span class="sparkle orange" style="right: 26%; top: 18%"></span>
    </section>

    <div class="kpi-grid" style="margin-top: 16px">
      <div class="card kpi">
        <span class="spark"></span>
        <div class="label">在籍学生</div>
        <div class="value">{{ data.studentTotal }}<small>人</small></div>
        <div class="foot">在读 {{ data.inSchool }} 人</div>
      </div>
      <div class="card kpi">
        <span class="spark" style="background: var(--orange)"></span>
        <div class="label">待审异动</div>
        <div class="value">{{ data.pendingChanges }}<small>条</small></div>
        <div class="foot">休学 {{ data.suspended }} · 转专业 {{ data.transferred }}</div>
      </div>
      <div class="card kpi">
        <span class="spark" style="background: var(--cyan)"></span>
        <div class="label">未处理预警</div>
        <div class="value">{{ data.warningOpen }}<small>条</small></div>
        <div class="foot">成绩 / 学分两类规则</div>
      </div>
      <div class="card kpi">
        <span class="spark"></span>
        <div class="label">毕业审核通过率</div>
        <div class="value">{{ data.graduationPassRate }}<small>%</small></div>
        <div class="foot">已审 {{ data.graduationPass + data.graduationFail }} 人</div>
      </div>
    </div>

    <div class="grid-2" style="margin-top: 14px">
      <div class="card panel">
        <div class="panel-head">
          <h3>学籍状态分布</h3>
          <span class="script">Status Mix</span>
        </div>
        <div v-html="statusDonut"></div>
        <div class="legend">
          <span v-for="(s, i) in data.statusDistribution" :key="s.name">
            <i :style="{ background: colors[i % colors.length] }"></i>{{ s.name }} · {{ s.value }}
          </span>
        </div>
      </div>
      <div class="card panel">
        <div class="panel-head">
          <h3>各专业在籍人数</h3>
          <span class="script">By Major</span>
        </div>
        <div v-html="majorBars"></div>
      </div>
    </div>

    <div class="grid-2" style="margin-top: 14px">
      <div class="card panel">
        <div class="panel-head">
          <h3>成绩分布</h3>
          <span class="script">Score Bands</span>
        </div>
        <div v-html="scoreBars"></div>
      </div>
      <div class="card panel">
        <div class="panel-head">
          <h3>学籍异动趋势</h3>
          <span class="script">Change Trend</span>
        </div>
        <div v-if="data.changeTrend.length" v-html="trendLine"></div>
        <div v-else class="tiny">暂无异动记录</div>
      </div>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <div class="panel-head">
        <h3>本期要点</h3>
        <span class="script">Watch List</span>
      </div>
      <el-row :gutter="16">
        <el-col :span="6"><div class="tiny">平均绩点</div><b>{{ data.avgGpa.toFixed(2) }} / 4.0</b></el-col>
        <el-col :span="6"><div class="tiny">毕业审核通过</div><b>{{ data.graduationPass }} 人 / 未通过 {{ data.graduationFail }} 人</b></el-col>
        <el-col :span="6"><div class="tiny">休学人数</div><b>{{ data.suspended }} 人</b></el-col>
        <el-col :span="6"><div class="tiny">数据规模</div><b>120 名学生 · 1200 条成绩</b></el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive } from 'vue'
import { dashboardApi } from '../api'
import { useUserStore } from '../stores/user'
import { greeting, todayText } from '../utils/format'
import { donut, hbars, vbars, line, COLORS } from '../utils/charts'

const store = useUserStore()
const colors = COLORS
const data = reactive({
  studentTotal: 0,
  inSchool: 0,
  suspended: 0,
  transferred: 0,
  pendingChanges: 0,
  warningOpen: 0,
  graduationPass: 0,
  graduationFail: 0,
  graduationPassRate: 0,
  avgGpa: 0,
  statusDistribution: [],
  changeTrend: [],
  scoreDistribution: [],
  majorDistribution: [],
  gradeDistribution: []
})

const statusDonut = computed(() => donut(data.statusDistribution))
const majorBars = computed(() => hbars(data.majorDistribution))
const scoreBars = computed(() => vbars(data.scoreDistribution))
const trendLine = computed(() => line(data.changeTrend))

onMounted(async () => {
  Object.assign(data, await dashboardApi.summary())
})
</script>
