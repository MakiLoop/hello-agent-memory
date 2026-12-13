<script setup lang="ts">
import { computed } from 'vue'
import { useData } from 'vitepress'
import { viewStats } from './viewstats'

// page：章节页显示「本页阅读 + 全站访问 + 访客」；首页只显示全站的两项
defineProps<{ page?: boolean }>()
const { lang } = useData()
const en = computed(() => lang.value.startsWith('en'))
const fmt = (n: number) => n.toLocaleString(en.value ? 'en-US' : 'zh-CN')
</script>

<template>
  <p v-if="viewStats.ready" class="view-stats" :class="{ 'view-stats-home': !page }">
    <template v-if="en">
      <span v-if="page">{{ fmt(viewStats.pagePv) }} views of this page<span class="sep">·</span></span>{{ fmt(viewStats.sitePv) }} total views<span class="sep">·</span>{{ fmt(viewStats.siteUv) }} visitors
    </template>
    <template v-else>
      <span v-if="page">本页阅读 {{ fmt(viewStats.pagePv) }} 次<span class="sep">·</span></span>全站访问 {{ fmt(viewStats.sitePv) }} 次<span class="sep">·</span>访客 {{ fmt(viewStats.siteUv) }} 人
    </template>
  </p>
</template>
