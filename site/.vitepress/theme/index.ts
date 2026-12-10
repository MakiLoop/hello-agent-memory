import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import { getScrollOffset, inBrowser, useRoute } from 'vitepress'
import { nextTick, onMounted, watch } from 'vue'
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

export default {
  extends: DefaultTheme,
  setup() {
    const route = useRoute()
    onMounted(() => pinHash())
    watch(() => route.path, () => nextTick(() => setTimeout(pinHash, 0)))
  },
} satisfies Theme
