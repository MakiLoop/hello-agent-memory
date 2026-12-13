import { reactive } from 'vue'

// 浏览统计：Vercount（与不蒜子兼容的免费计数服务，https://vercount.one）。
// 不加载它的脚本，直接调接口：在线站是单页应用，切换章节不会重新加载页面，要在每次换页后自己上报一次。
// 计数用的网址只取 origin + pathname，同一页的不同锚点算同一页。
// 访客去重和 Vercount 自己的脚本一样：本站一个一年有效的 cookie，没有它就记一个新访客。
const API = 'https://events.vercount.one/api/v2/log'

// 接入 Vercount 之前的全站访问量与访客数（作者在别处的记录）。2026-12-13 20:00 前后上线时，
// Vercount 自己记到 5 次、2 人，这里补上差额，使当时显示为 426 次、231 人；之后照常累加。
const BASE_PV = 421
const BASE_UV = 229

export const viewStats = reactive({ ready: false, sitePv: 0, siteUv: 0, pagePv: 0 })

let seq = 0
export async function countView() {
  if (typeof window === 'undefined') return
  const my = ++seq
  viewStats.ready = false
  const url = location.origin + location.pathname
  const cookie = 'vercount_uv_' + location.host.replace(/[^a-zA-Z0-9_-]/g, '_')
  const isNewUv = !document.cookie.split('; ').some((c) => c.startsWith(cookie + '='))
  if (isNewUv) document.cookie = `${cookie}=1; path=/; max-age=31536000; samesite=lax`
  const ctrl = new AbortController()
  const timer = window.setTimeout(() => ctrl.abort(), 8000)
  try {
    const r = await fetch(API, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, isNewUv }),
      signal: ctrl.signal,
    })
    if (!r.ok) return
    const d = (await r.json())?.data
    if (my !== seq || !d) return
    viewStats.sitePv = (Number(d.site_pv) || 0) + BASE_PV
    viewStats.siteUv = (Number(d.site_uv) || 0) + BASE_UV
    viewStats.pagePv = Number(d.page_pv) || 0
    viewStats.ready = true
  } catch {
    // 计数服务不可用时什么也不显示
  } finally {
    clearTimeout(timer)
  }
}
