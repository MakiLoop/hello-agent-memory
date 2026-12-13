import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'
import sidebar from './sidebar.json'
import sidebarEn from './sidebar.en.json'

const repo = 'https://github.com/MakiLoop/hello-agent-memory'

export default withMermaid(defineConfig({
  lang: 'zh-CN',
  title: 'AI 如何拥有记忆？',
  description: 'Agent Memory：从认知原理到系统设计。从认知科学里的四类记忆，讲到记忆系统的架构设计，附手绘图解。',
  base: '/hello-agent-memory/',
  cleanUrls: true,
  lastUpdated: true,
  head: [
    ['link', { rel: 'icon', href: '/hello-agent-memory/cover-art.png' }],
    // 分享卡片：论坛（Discourse）、X、微信等读 og:image 显示预览图
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:site_name', content: 'AI 如何拥有记忆？' }],
    ['meta', { property: 'og:image', content: 'https://makiloop.github.io/hello-agent-memory/og-image.png' }],
    ['meta', { property: 'og:image:width', content: '1280' }],
    ['meta', { property: 'og:image:height', content: '640' }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ['meta', { name: 'twitter:image', content: 'https://makiloop.github.io/hello-agent-memory/og-image.png' }],
  ],
  markdown: { image: { lazyLoading: true } },
  mermaid: {
    // 用和页面相同的中文字体量字宽，否则节点里的中文会被截掉
    fontFamily: '"Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif',
    flowchart: { htmlLabels: true, padding: 14, nodeSpacing: 36, rankSpacing: 46 },
  },
  // 中文是主站（根路径）；英文版在 /en/ 下，导航栏会多出语言切换
  locales: {
    root: { label: '简体中文', lang: 'zh-CN' },
    en: {
      label: 'English',
      lang: 'en-US',
      link: '/en/',
      title: 'How Does AI Remember?',
      description: 'Agent Memory: From Cognitive Principles to System Design. From the four types of memory in cognitive science to the architecture of memory systems, with hand-drawn-style illustrations.',
      themeConfig: {
        siteTitle: 'How Does AI Remember?',
        nav: [
          { text: 'Start reading', link: '/en/preface' },
          { text: 'Hands-on Labs', link: '/en/labs/' },
          { text: 'Study Guides', link: '/en/guide/' },
          { text: 'Download PDF', link: `${repo}/releases/latest` },
        ],
        sidebar: sidebarEn,
        outline: { level: [2, 3], label: 'On this page' },
        docFooter: { prev: 'Previous', next: 'Next' },
        lastUpdated: { text: 'Last updated' },
        darkModeSwitchLabel: 'Appearance',
        lightModeSwitchTitle: 'Switch to light theme',
        darkModeSwitchTitle: 'Switch to dark theme',
        sidebarMenuLabel: 'Menu',
        returnToTopLabel: 'Return to top',
        langMenuLabel: 'Change language',
        footer: {
          message: `Text and illustrations are licensed under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a>, code under the MIT License · <a href="${repo}/issues">Errata and discussion</a>`,
          copyright: '© 2026 Maki',
        },
      },
    },
  },
  themeConfig: {
    siteTitle: 'AI 如何拥有记忆？',
    langMenuLabel: '切换语言',
    nav: [
      { text: '开始阅读', link: '/preface' },
      { text: '动手实验', link: '/labs/' },
      { text: '学习资料', link: '/guide/' },
      { text: '下载 PDF', link: `${repo}/releases/latest` },
    ],
    socialLinks: [{ icon: 'github', link: repo }],
    sidebar,
    outline: { level: [2, 3], label: '本页目录' },
    docFooter: { prev: '上一章', next: '下一章' },
    lastUpdated: { text: '最后更新' },
    darkModeSwitchLabel: '深色模式',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    sidebarMenuLabel: '目录',
    returnToTopLabel: '回到顶部',
    externalLinkIcon: true,
    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索', buttonAriaLabel: '搜索' },
          modal: {
            noResultsText: '没有找到相关内容',
            resetButtonTitle: '清除',
            displayDetails: '显示详细列表',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' },
          },
        },
        locales: {
          en: {
            translations: {
              button: { buttonText: 'Search', buttonAriaLabel: 'Search' },
              modal: {
                noResultsText: 'No results for',
                resetButtonTitle: 'Clear',
                displayDetails: 'Display detailed list',
                footer: { selectText: 'to select', navigateText: 'to navigate', closeText: 'to close' },
              },
            },
          },
        },
      },
    },
    footer: {
      message: `正文与插图采用 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans">CC BY-NC-SA 4.0</a> 协议，代码采用 MIT 协议 · <a href="${repo}/issues">勘误与交流</a>`,
      copyright: '© 2026 Maki',
    },
  },
}))
