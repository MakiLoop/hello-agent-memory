import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import { getScrollOffset, inBrowser, useRoute } from 'vitepress'
import { h, nextTick, onMounted, watch } from 'vue'
import ViewStats from './ViewStats.vue'
import { countView } from './viewstats'
import './custom.css'

// 带锚点打开页面（例如从 README 的「快速跳转」点进来）时，正式站点只靠浏览器自带的跳转：
// 标题会停在页面最顶上、被导航栏挡住，而且正文里延迟加载的图片加载出来后，还会把这一节往下推走。
// 这里在跳转后的一段时间里盯住锚点：按 VitePress 自己跳转时的偏移把标题放到导航栏下方，
// 内容高度每变一次就重新对准一次；读者一滚动、点击或按键就不再干预。
function pinHash() {
  if (!inBrowser || !location.hash) return
  const id = decodeURIComponent(location.hash.slice(1))
  const target = () => document.getElementById(id)
  if (!target()) return
  const align = () => {
    const el = target()
    if (!el) return
    const pad = parseInt(getComputedStyle(el).paddingTop, 10) || 0
    const top = window.scrollY + el.getBoundingClientRect().top - getScrollOffset() + pad
    if (Math.abs(top - window.scrollY) > 1) window.scrollTo(0, top)
  }
  const ro = new ResizeObserver(() => align())
  const events = ['wheel', 'touchstart', 'keydown', 'mousedown']
  let timer = 0
  const stop = () => {
    ro.disconnect()
    clearTimeout(timer)
    events.forEach((e) => window.removeEventListener(e, stop, true))
  }
  timer = window.setTimeout(stop, 20000)
  events.forEach((e) => window.addEventListener(e, stop, { capture: true, passive: true }))
  ro.observe(document.querySelector('.VPContent') || document.body)
  requestAnimationFrame(align)
}

// 侧栏：电脑上鼠标停在某一章上，它的小节依次展开；移开后收回。
// VitePress 收起时直接把小节隐藏，没有动画；这里在它的基础上做高度过渡，小节逐条淡入。
// 当前所在的章节由 VitePress 常开，不受影响；触屏设备没有悬停，仍然点箭头展开。
let sidebarHoverReady = false
function setupSidebarHover() {
  if (!inBrowser || sidebarHoverReady) return
  if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return
  sidebarHoverReady = true
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const SEL = '.VPSidebar .VPSidebarItem.level-1.collapsible'
  const OPEN_DELAY = 90
  const CLOSE_DELAY = 180
  const DUR = reduce ? 0 : 280
  const timers = new WeakMap<HTMLElement, number>()
  const later = (el: HTMLElement, fn: () => void, ms: number) => {
    clearTimeout(timers.get(el))
    timers.set(el, window.setTimeout(fn, ms))
  }
  const box = (el: HTMLElement) => el.querySelector<HTMLElement>(':scope > .items')
  const animate = (el: HTMLElement, b: HTMLElement, to: number, done: () => void) => {
    const token = String(Date.now() + Math.random())
    b.dataset.anim = token
    b.style.height = b.getBoundingClientRect().height + 'px'
    void b.offsetHeight
    b.style.height = to + 'px'
    window.setTimeout(() => { if (b.dataset.anim === token) done() }, DUR + 40)
  }
  const open = (el: HTMLElement) => {
    const b = box(el)
    if (!b || !el.classList.contains('collapsed')) return
    if (el.classList.contains('hover-open') && !el.classList.contains('hover-closing')) return
    b.querySelectorAll<HTMLElement>(':scope > .VPSidebarItem').forEach((c, i) => c.style.setProperty('--i', String(i)))
    const wasOpen = el.classList.contains('hover-open')
    if (!wasOpen) b.style.height = '0px'
    el.classList.remove('hover-closing')
    el.classList.add('hover-open')
    b.style.height = 'auto'
    const full = b.scrollHeight
    b.style.height = wasOpen ? b.style.height : '0px'
    animate(el, b, full, () => { b.style.height = '' })
  }
  const close = (el: HTMLElement) => {
    const b = box(el)
    if (!b || !el.classList.contains('hover-open')) return
    el.classList.add('hover-closing')
    animate(el, b, 0, () => {
      el.classList.remove('hover-open', 'hover-closing')
      b.style.height = ''
    })
  }
  document.addEventListener('mouseover', (e) => {
    const el = (e.target as Element)?.closest?.(SEL) as HTMLElement | null
    if (el) later(el, () => open(el), OPEN_DELAY)
  })
  document.addEventListener('mouseout', (e) => {
    const el = (e.target as Element)?.closest?.(SEL) as HTMLElement | null
    if (!el) return
    const to = e.relatedTarget as Node | null
    if (to && el.contains(to)) return
    later(el, () => close(el), CLOSE_DELAY)
  })
}

export default {
  extends: DefaultTheme,
  // 浏览统计：章节页放在页脚（上一页/下一页）之前，首页放在大标题下面
  Layout: () => h(DefaultTheme.Layout, null, {
    'doc-footer-before': () => h(ViewStats, { page: true }),
    'home-hero-after': () => h(ViewStats),
  }),
  setup() {
    const route = useRoute()
    onMounted(() => {
      pinHash()
      setupSidebarHover()
      countView()
    })
    watch(() => route.path, () => {
      nextTick(() => setTimeout(pinHash, 0))
      countView()
    })
  },
} satisfies Theme
