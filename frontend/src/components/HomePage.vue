<script setup lang="ts">
import AccountBar from './AccountBar.vue'
import BrandMark from './BrandMark.vue'
import FeatureIcon from './FeatureIcon.vue'
import ReminderList from './ReminderList.vue'
import { navigate, startNewCat } from '../router'
import { currentUser } from '../session'
import { cats } from '../cats'

const features = [
  { icon: 'profile', title: '基本资料', text: '名字、品种、生日和照片，每只猫一份自己的档案。' },
  { icon: 'weight', title: '体重记录', text: '记下每次称重的日期和公斤数，之后可以回看。' },
  { icon: 'vaccine', title: '疫苗、驱虫和就诊', text: '保存日期。填写了下一次日期的事项，会在首页提醒。' },
  { icon: 'clinic', title: '饮食记录', text: '记下食物、数量和单位，单位会一起保存。' },
] as const

const steps = [
  { title: '注册并登录', text: '建立自己的账号。以前留在这台浏览器里的档案，登录后可以自行认领。' },
  { title: '添加猫咪', text: '填写名字和基本资料。同名也可以是另一只猫。' },
  { title: '记下照护', text: '体重、疫苗、驱虫、就诊和饮食都可以记。快到期的事会出现在首页。' },
]
</script>

<template>
  <header class="topbar">
    <div class="container topbar-inner">
      <a class="brand" href="#/"><BrandMark />喵家档案</a>
      <nav v-if="!currentUser" class="nav" aria-label="页面导航">
        <a href="#features">功能</a>
        <a href="#steps">使用方法</a>
        <a href="#start">开始</a>
      </nav>
      <nav v-else class="nav" aria-label="照护总览导航">
        <a href="#dashboard-reminders">提醒</a>
        <a href="#dashboard-cats">猫咪</a>
      </nav>
      <AccountBar />
    </div>
  </header>

  <main id="main" tabindex="-1">
    <section v-if="!currentUser" id="top" class="container hero" aria-labelledby="hero-title">
      <div class="hero-copy">
        <p class="eyebrow">多猫家庭记录系统</p>
        <h1 id="hero-title">每一只猫，<br />都有自己的档案</h1>
        <p class="lead">在自己的账号里记下体重、饮食、疫苗、驱虫和就诊。快到期的事会显示在首页和这只猫的档案里。</p>
        <div class="actions">
          <button class="btn btn-primary" type="button" @click="navigate(currentUser ? '/cats' : '/login')">{{ currentUser ? '我的猫咪' : '登录后开始' }}</button>
          <button v-if="!currentUser" class="btn btn-secondary" type="button" @click="navigate('/register')">注册</button>
        </div>
      </div>
      <div class="hero-art">
        <div class="photo-album" aria-label="首页装饰照片，不是某只猫的档案">
          <div class="photo-tape" aria-hidden="true"></div>
          <img src="/welcome-cat.jpg" alt="首页装饰：一只在窗边休息的灰色虎斑猫" />
        </div>
      </div>
    </section>

    <section v-if="currentUser" class="container dashboard" aria-labelledby="dashboard-title">
      <div class="dashboard-head">
        <div>
          <p class="eyebrow">照护总览</p>
          <h1 id="dashboard-title">你好，{{ currentUser.username }}</h1>
          <p class="lead">今天想为谁记一笔？查看近期照护安排，或打开一只猫的档案。</p>
        </div>
        <button class="btn btn-primary" type="button" @click="startNewCat">＋ 添加猫咪</button>
      </div>
      <div class="dashboard-grid">
        <div id="dashboard-reminders" class="dashboard-reminders">
          <ReminderList />
        </div>
        <section id="dashboard-cats" class="dashboard-cats" aria-labelledby="dashboard-cats-title">
          <div class="record-heading">
            <div><h2 id="dashboard-cats-title">家里的猫咪</h2><p>选择一只猫，查看它的档案和照护记录。</p></div>
            <button class="text-button" type="button" @click="navigate('/cats')">全部猫咪 →</button>
          </div>
          <div v-if="cats.length" class="dashboard-cat-grid">
            <button v-for="cat in cats" :key="cat.id" class="dashboard-cat" type="button" @click="navigate(`/cats/${encodeURIComponent(cat.id)}`)">
              <span class="dashboard-cat-photo"><img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" /><BrandMark v-else /></span>
              <span class="dashboard-cat-copy"><strong>{{ cat.name }}</strong><small>{{ cat.breed || '品种未填写' }}</small></span>
              <span class="dashboard-cat-arrow" aria-hidden="true">›</span>
            </button>
          </div>
          <div v-else class="dashboard-empty">
            <p>还没有猫咪档案。</p>
            <button class="btn btn-secondary btn-sm" type="button" @click="startNewCat">创建第一份档案</button>
          </div>
        </section>
      </div>
    </section>

    <section v-if="!currentUser" id="features" class="section" aria-labelledby="features-title">
      <div class="container">
        <div class="section-head">
          <p class="eyebrow">功能</p>
          <h2 id="features-title">现在可以记下的事</h2>
          <p>每只猫的记录都在你的账号里。这里没有家庭共享，也不会用示例数据冒充真实档案。</p>
        </div>
        <div class="feature-grid">
          <article v-for="feature in features" :key="feature.title" class="feature">
            <div class="feature-icon"><FeatureIcon :name="feature.icon" /></div>
            <h3>{{ feature.title }}</h3>
            <p>{{ feature.text }}</p>
          </article>
        </div>
      </div>
    </section>

    <section v-if="!currentUser" id="steps" class="section" aria-labelledby="steps-title">
      <div class="container">
        <div class="section-head"><p class="eyebrow">使用方法</p><h2 id="steps-title">三步开始</h2></div>
        <ol class="steps">
          <li v-for="(step, index) in steps" :key="step.title" class="step">
            <span class="step-num" aria-hidden="true">{{ index + 1 }}</span>
            <h3>{{ step.title }}</h3>
            <p>{{ step.text }}</p>
          </li>
        </ol>
      </div>
    </section>

    <section v-if="!currentUser" id="start" class="section" aria-labelledby="cta-title">
      <div class="container">
        <div class="cta">
          <h2 id="cta-title">为你家的猫建立第一份档案</h2>
          <p>先登录，再从名字和一张照片开始。之后的称重、疫苗、驱虫、就诊和饮食，都记在这只猫下面。</p>
          <div class="actions">
            <button class="btn btn-primary" type="button" @click="currentUser ? startNewCat() : navigate('/register')">{{ currentUser ? '创建猫咪档案' : '注册账号' }}</button>
          </div>
        </div>
      </div>
    </section>
  </main>
</template>
