<script setup lang="ts">
import { computed } from 'vue'
import FeatureIcon from './FeatureIcon.vue'
import ReminderList from './ReminderList.vue'
import { cats } from '../cats'
import { activeFamilyId, families } from '../families'
import { navigate, startNewCat } from '../router'
import { currentUser, userDisplayName } from '../session'

const features = [
  {
    index: '01',
    icon: 'profile',
    title: '多家庭与成员档案',
    text: '支持在同一账号下建立多个家庭，为每只猫独立管理姓名、品种、生日、照片与性格备注。',
  },
  {
    index: '02',
    icon: 'weight',
    title: '体重历史趋势',
    text: '每次称重独立留存日期与公斤数，自动呈现变化幅度与趋势走势，健康波动一目了然。',
  },
  {
    index: '03',
    icon: 'vaccine',
    title: '疫苗、驱虫与复诊',
    text: '完整保存医疗时间轴；设置下一次日期与周期后，到期前自动分类汇总至首页待办提醒。',
  },
  {
    index: '04',
    icon: 'clinic',
    title: '日常饮食计量',
    text: '以 g、ml 或份精确记录每餐食物与备注，单位随记录一并留存，方便对照肠胃状态。',
  },
] as const

const steps = [
  {
    title: '创建个人账号',
    text: '注册并设置专属昵称。曾暂存在本机浏览器的历史档案，登录后可自主勾选认领。',
  },
  {
    title: '建立家庭与猫咪档案',
    text: '可按需要划分多个家庭，从名字、品种与照片开始，随时补全生日、性别与生活习惯。',
  },
  {
    title: '持续记录与分类提醒',
    text: '在单只猫的档案页系统化登记体重、医疗与饮食；快到期的计划将在首页分类呈现。',
  },
]

const greetingName = computed(() => userDisplayName(currentUser.value))
const catsWithWeight = computed(() => cats.value.filter((cat) => cat.weight != null).length)

function openFamilyCats(familyId: string) {
  activeFamilyId.value = familyId
  navigate('/cats')
}
</script>

<template>
  <!-- 已登录：专注高效的个人照护工作台（不显示多余的引导与宣传区块） -->
  <template v-if="currentUser">
    <section id="top" class="dashboard-banner" aria-labelledby="dash-title">
      <div>
        <span class="eyebrow-pill"><span class="eyebrow-dot"></span> 家庭照护工作台</span>
        <h1 id="dash-title">你好，{{ greetingName }}</h1>
        <p>快到期的疫苗、驱虫与复诊已按类型自动整理在下方；也可以直接切换家庭或进入猫咪名册。</p>
        <div class="hero-actions">
          <button class="btn btn-primary" type="button" @click="navigate('/cats')">进入我的猫咪</button>
          <button class="btn btn-secondary" type="button" @click="startNewCat">＋ 新建猫咪档案</button>
        </div>
      </div>

      <div class="dashboard-kpis dashboard-kpis-3">
        <div class="kpi-tile">
          <div class="kpi-label">我的家庭</div>
          <div class="kpi-value">{{ families.length || 1 }}</div>
          <div class="kpi-sub">支持多家庭分组管理</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">已建档猫咪</div>
          <div class="kpi-value">{{ cats.length }}</div>
          <div class="kpi-sub">{{ cats.length ? '点击下方家庭快速进入' : '从第一只猫开始建档' }}</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">已填当前体重</div>
          <div class="kpi-value">{{ catsWithWeight }} / {{ cats.length }}</div>
          <div class="kpi-sub">历史称重在各自档案查看</div>
        </div>
      </div>
    </section>

    <!-- 快捷家庭入口（多个家庭或已有家庭时展示） -->
    <section v-if="families.length" class="family-quick-strip" aria-label="快捷家庭入口">
      <div class="family-quick-head">
        <span class="eyebrow">我的家庭</span>
        <button class="btn btn-ghost btn-xs" type="button" @click="navigate('/cats')">管理家庭 →</button>
      </div>
      <div class="family-quick-grid">
        <button
          v-for="fam in families"
          :key="fam.id"
          class="family-quick-card"
          type="button"
          @click="openFamilyCats(fam.id)"
        >
          <div>
            <strong>{{ fam.name }}</strong>
            <small>{{ fam.catCount }} 只猫咪</small>
          </div>
          <span class="family-quick-arrow" aria-hidden="true">→</span>
        </button>
      </div>
    </section>

    <!-- 分类分页提醒中心 -->
    <section class="section-compact" aria-label="即将到期的照护提醒">
      <ReminderList />
    </section>
  </template>

  <!-- 未登录：现代健康档案产品落地页 -->
  <template v-else>
    <section id="top" class="hero" aria-labelledby="hero-title">
      <div class="hero-copy">
        <span class="eyebrow-pill"><span class="eyebrow-dot"></span> 多猫家庭个人健康档案</span>
        <h1 id="hero-title">每一只猫，<br />都值得一份<em>认真保存</em>的档案</h1>
        <p class="lead">
          在安静、清爽的专属空间里，有条理地记录体重、饮食、疫苗、驱虫和每一次就诊。支持同一账号管理多个家庭，快到期的计划会自动在首页分类提醒。
        </p>
        <div class="hero-actions">
          <button class="btn btn-primary" type="button" @click="navigate('/login')">登录后开始</button>
          <button class="btn btn-secondary" type="button" @click="navigate('/register')">注册新账号</button>
        </div>
        <div class="hero-trust">
          <span>个人账号独立归属</span>
          <span>支持多家庭并行管理</span>
          <span>无虚构示例数据干扰</span>
        </div>
      </div>

      <div class="hero-visual">
        <div class="hero-photo-card" aria-label="首页装饰照片，不是某只猫的档案">
          <div class="hero-photo-frame">
            <img src="/welcome-cat.jpg" alt="首页装饰：一只在窗边休息的灰色虎斑猫" />
          </div>
          <div class="hero-photo-caption">
            <strong>窗边晨光 · 首页视觉展示</strong>
            <span>仅作页面装饰，非某只猫的真实档案</span>
          </div>
        </div>
        <div class="hero-highlights" aria-hidden="true">
          <div class="hero-mini-chip">
            <small>健康追踪</small>
            <strong>体重曲线 &amp; 历史</strong>
          </div>
          <div class="hero-mini-chip">
            <small>周期计划</small>
            <strong>疫苗 · 驱虫 · 复诊</strong>
          </div>
          <div class="hero-mini-chip">
            <small>精准喂养</small>
            <strong>g / ml / 份 计量</strong>
          </div>
        </div>
      </div>
    </section>

    <!-- 核心功能 Bento Grid（仅未登录展示） -->
    <section id="features" class="section" aria-labelledby="features-title">
      <div class="section-head">
        <p class="eyebrow">核心功能</p>
        <h2 id="features-title">把日常照护，整理成清晰可查的健康表格</h2>
        <p>每只猫的资料与记录都独立归属在你的账号里。不设多余社交干扰，也不用示例数据冒充真实档案。</p>
      </div>
      <div class="feature-grid">
        <article v-for="feature in features" :key="feature.title" class="feature-card">
          <div class="feature-card-top">
            <div class="feature-icon"><FeatureIcon :name="feature.icon" /></div>
            <span class="feature-index">{{ feature.index }}</span>
          </div>
          <h3>{{ feature.title }}</h3>
          <p>{{ feature.text }}</p>
        </article>
      </div>
    </section>

    <!-- 三步开始（仅未登录展示） -->
    <section id="steps" class="section" aria-labelledby="steps-title">
      <div class="section-head">
        <p class="eyebrow">使用流程</p>
        <h2 id="steps-title">三步建立多猫家庭档案</h2>
      </div>
      <ol class="steps-grid">
        <li v-for="(step, index) in steps" :key="step.title" class="step-card">
          <span class="step-num" aria-hidden="true">0{{ index + 1 }}</span>
          <h3>{{ step.title }}</h3>
          <p>{{ step.text }}</p>
        </li>
      </ol>
    </section>

    <!-- 底部行动卡片（仅未登录展示） -->
    <section id="start" class="section-compact" aria-labelledby="cta-title">
      <div class="cta-banner">
        <div>
          <h2 id="cta-title">为你家的猫建立第一份长期档案</h2>
          <p>先登录，再从名字和一张照片开始。之后的称重、疫苗、驱虫、就诊和饮食，都会清晰沉淀在这只猫的档案里。</p>
        </div>
        <button class="btn btn-on-dark" type="button" @click="navigate('/register')">
          立即注册账号
        </button>
      </div>
    </section>
  </template>
</template>
