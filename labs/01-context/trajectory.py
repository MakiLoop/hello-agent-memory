"""实验 1 的执行轨迹：一个 Agent 用 19 步排查“商城项目构建失败”时，每一步调用的工具和工具返回的内容。

轨迹是固定的（相当于回放一次真实的排查过程），这样五种上下文管理方式面对的是完全相同的信息；
摘要、子 Agent 的调研结论、最后的提交说明，都由模型实时生成。
"""

from memlab.lang import EN

# 第 1 步构建日志里的原始报错。最后一步要求模型原样写出它。
DETAIL = 'ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0'

COMPONENTS = ["ProductCard", "ProductList", "CartItem", "CartSummary", "CheckoutForm", "AddressPicker", "CouponInput",
              "OrderHistory", "OrderDetail", "SearchBar", "FilterPanel", "CategoryNav", "Banner", "Footer", "Header",
              "UserMenu", "LoginModal", "Pagination", "PriceTag", "Rating", "SkuSelector", "StockBadge", "Toast", "Wishlist"]


def build_failed():
    lines = ["> shop-web@2.3.1 build", "> vite build", "", "vite v5.4.2 building for production..."]
    for i in range(160):
        c = COMPONENTS[i % len(COMPONENTS)]
        lines.append(f"transforming ({i + 1}) src/components/{c}/{c}{'' if i < 24 else i // 24}.tsx")
    lines += ["", "Lifecycle scripts: prebuild > pnpm install --frozen-lockfile", "Progress: resolved 812, reused 807, downloaded 5, added 0",
              DETAIL, "", "This error happened while installing the dependencies of shop-web@2.3.1",
              " ELIFECYCLE  Command failed with exit code 1."]
    return "\n".join(lines)


def package_json():
    deps = {"react": "^18.3.1", "react-dom": "^18.3.1", "react-router-dom": "^6.26.0", "lodash": "^4.17.0", "axios": "^1.7.2",
            "dayjs": "^1.11.11", "zustand": "^4.5.4", "clsx": "^2.1.1", "@tanstack/react-query": "^5.51.1", "zod": "^3.23.8"}
    dev = {"vite": "^5.4.2", "typescript": "^5.5.4", "vitest": "^2.0.5", "@vitejs/plugin-react": "^4.3.1", "eslint": "^9.8.0",
           "prettier": "^3.3.3", "@testing-library/react": "^16.0.0", "@types/lodash": "^4.17.7", "happy-dom": "^14.12.3"}
    body = ",\n".join(f'    "{k}": "{v}"' for k, v in deps.items())
    devb = ",\n".join(f'    "{k}": "{v}"' for k, v in dev.items())
    return ('{\n  "name": "shop-web",\n  "version": "2.3.1",\n  "private": true,\n  "type": "module",\n'
            '  "scripts": {\n    "dev": "vite",\n    "build": "vite build",\n    "test": "vitest run",\n    "lint": "eslint src"\n  },\n'
            f'  "dependencies": {{\n{body}\n  }},\n  "devDependencies": {{\n{devb}\n  }},\n  "packageManager": "pnpm@9.6.0"\n}}')


def format_ts():
    fns = []
    for name, op in [("formatPrice", "round"), ("formatCount", "clamp"), ("groupByCategory", "groupBy"), ("pickFields", "pick"),
                     ("debounceSearch", "debounce"), ("sortByPrice", "sortBy"), ("uniqueSkus", "uniqBy"), ("mergeOptions", "merge"),
                     ("chunkList", "chunk"), ("sumTotal", "sumBy"), ("deepCopy", "cloneDeep"), ("isEqualCart", "isEqual")]:
        fns.append(f"export function {name}(input: any, options: Record<string, unknown> = {{}}) {{\n"
                   f"  // 使用 lodash 的 {op} 处理商品数据\n  const merged = _.merge({{}}, DEFAULTS, options);\n"
                   f"  return _.{op}(input, merged as any);\n}}\n")
    return "import _ from 'lodash';\n\nconst DEFAULTS = { locale: 'zh-CN', currency: 'CNY', precision: 2 };\n\n" + "\n".join(fns) * 2


def grep_lodash():
    return "\n".join(f"src/{p}:{n}: import _ from 'lodash';" for p, n in
                     [("utils/format.ts", 1), ("utils/cart.ts", 2), ("utils/search.ts", 1), ("hooks/useDebounce.ts", 3),
                      ("hooks/useFilters.ts", 1), ("store/cart.ts", 4), ("store/user.ts", 2), ("pages/Checkout.tsx", 5),
                      ("pages/Search.tsx", 3), ("components/FilterPanel/FilterPanel.tsx", 2), ("components/SkuSelector/SkuSelector.tsx", 4),
                      ("components/Pagination/Pagination.tsx", 1)])


def lockfile():
    pkgs = ["react@18.3.1", "react-dom@18.3.1", "scheduler@0.23.2", "loose-envify@1.4.0", "js-tokens@4.0.0", "lodash@4.18.0",
            "axios@1.7.2", "follow-redirects@1.15.6", "form-data@4.0.0", "proxy-from-env@1.1.0", "dayjs@1.11.11", "zustand@4.5.4",
            "use-sync-external-store@1.2.2", "clsx@2.1.1", "zod@3.23.8", "vite@5.4.2", "esbuild@0.21.5", "rollup@4.20.0",
            "postcss@8.4.41", "nanoid@3.3.7", "picocolors@1.0.1", "source-map-js@1.2.0", "typescript@5.5.4", "vitest@2.0.5"]
    out = ["lockfileVersion: '9.0'", "", "settings:", "  autoInstallPeers: true", "  excludeLinksFromLockfile: false", "", "packages:", ""]
    for i in range(4):
        for p in pkgs:
            name, ver = p.rsplit("@", 1)
            out.append(f"  {name}@{ver}{'' if i == 0 else f'(patch-{i})'}:")
            out.append(f"    resolution: {{integrity: sha512-{(name * 4)[:40]}{i}{ver.replace('.', '')}==}}")
            if name == "lodash":
                out.append("    engines: {node: '>=20'}")
            out.append("")
    return "\n".join(out)


def search(q, items):
    return f"搜索：{q}\n\n" + "\n\n".join(f"{i + 1}. {t}\n   {u}\n   {s}" for i, (t, u, s) in enumerate(items))


def page(title, paras, repeat):
    return f"# {title}\n\n" + "\n\n".join(paras * repeat)


def release_notes():
    return page("lodash v4.18.0 发布说明", [
        "## 重大变更\n从 4.18.0 起，lodash 要求 Node.js 20 或更高版本。package.json 的 engines 字段已更新为 node>=20。",
        "## 新特性\n新增若干函数的 TypeScript 类型声明；_.merge 在处理循环引用时性能提升约 30%。",
        "## 修复\n修复 _.template 在特定输入下的安全问题；修复 _.debounce 在页面隐藏时计时不准的问题。",
        "## 升级指南\n如果你的项目仍在使用 Node 18，请先升级 Node，或将 lodash 固定在 4.17.21。"], 7)


def github_issue():
    return page("Issue #5890：升级到 4.18.0 后安装失败（ERR_PNPM_UNSUPPORTED_ENGINE）", [
        "**楼主**：项目里没有主动升级 lodash，重新生成锁文件后被解析到了 4.18.0，CI 上 pnpm install 直接失败。",
        "**回复**：同样的问题，我们的 CI 镜像是 Node 18，本地开发机也是。",
        "**维护者**：4.18 起确实要求 Node 20。短期内可以在 package.json 里把 lodash 锁定为 4.17.21；长期建议升级 Node。",
        "**回复**：锁定 4.17.21 后恢复正常，感谢。顺便提醒一下，`^4.17.0` 这种写法会被解析到 4.18。"], 6)


def pnpm_docs():
    return page("pnpm 文档：engine-strict 与 peer 依赖", [
        "engine-strict：开启后，安装时若某个依赖的 engines 字段与当前 Node 版本不符，pnpm 会直接报错并中止安装。",
        "strict-peer-dependencies：开启后，缺失或不符合要求的 peer 依赖会导致安装失败。pnpm 8 起默认关闭。",
        "可以在 .npmrc 中配置这些选项，也可以通过命令行参数临时覆盖。",
        "建议在 CI 中保持严格模式，以便尽早发现环境不一致的问题。"], 9)


def changelog():
    return page("CHANGELOG.md", [f"## 2.3.{i}\n- 修复购物车数量显示问题\n- 优化商品列表加载速度\n- 依赖：重新生成 pnpm-lock.yaml" for i in range(1, 2)]
                + [f"## 2.{2 - (i % 2)}.{i}\n- 新增优惠券输入组件\n- 调整结算页样式\n- 升级 vite 到 5.4" for i in range(6)], 3)


def ci_yml():
    return ("name: ci\non:\n  push:\n    branches: [main]\n  pull_request:\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n"
            "      - uses: actions/checkout@v4\n      - uses: pnpm/action-setup@v4\n      - uses: actions/setup-node@v4\n"
            "        with:\n          node-version: 18\n          cache: pnpm\n      - run: pnpm install --frozen-lockfile\n"
            "      - run: pnpm lint\n      - run: pnpm test\n      - run: pnpm build\n") * 4


def lodash_pkg():
    return ('{\n  "name": "lodash",\n  "version": "4.18.0",\n  "description": "Lodash modular utilities.",\n  "license": "MIT",\n'
            '  "engines": {\n    "node": ">=20"\n  },\n  "main": "lodash.js",\n  "keywords": ["modules", "stdlib", "util"],\n'
            '  "repository": "lodash/lodash",\n  "author": "John-David Dalton <john.david.dalton@gmail.com>",\n'
            '  "contributors": ["John-David Dalton", "Mathias Bynens"],\n  "scripts": {"test": "echo \\"See https://travis-ci.org/lodash-archive/lodash-cli for testing details.\\""}\n}\n') * 3


def install_log():
    return "\n".join(["Lockfile is up to date, resolution step is skipped", "Progress: resolved 812, reused 812, downloaded 0, added 0, done", ""]
                     + [f"+ {p}" for p in ["react 18.3.1", "react-dom 18.3.1", "lodash 4.17.21", "axios 1.7.2", "dayjs 1.11.11"]]
                     + [f"Packages: +{i}" for i in range(1, 2)] + [f"node_modules/.pnpm/{c.lower()}@1.0.{i}: Running postinstall script, done in {i * 7 % 90}ms"
                                                                   for i, c in enumerate(COMPONENTS * 4)] + ["Done in 8.4s"])


def build_ok():
    lines = ["> shop-web@2.3.1 build", "> vite build", "", "vite v5.4.2 building for production..."]
    lines += [f"transforming ({i + 1}) src/components/{COMPONENTS[i % 24]}/index.tsx" for i in range(120)]
    lines += ["✓ 412 modules transformed.", "dist/index.html                  0.46 kB", "dist/assets/index-4f1c2a.css   38.20 kB",
              "dist/assets/index-9b3e7d.js   612.84 kB", "✓ built in 7.92s"]
    return "\n".join(lines)


def test_log():
    lines = [" RUN  v2.0.5 /work/shop-web", ""]
    lines += [f" ✓ src/components/{COMPONENTS[i % 24]}/{COMPONENTS[i % 24]}.test.tsx ({i % 7 + 3} tests) {20 + i * 13 % 90}ms" for i in range(96)]
    lines += ["", " Test Files  96 passed (96)", "      Tests  587 passed (587)", "   Duration  14.21s"]
    return "\n".join(lines)


def git_diff():
    return ('diff --git a/package.json b/package.json\n--- a/package.json\n+++ b/package.json\n@@ -12,7 +12,7 @@\n'
            '-    "lodash": "^4.17.0",\n+    "lodash": "4.17.21",\n'
            'diff --git a/pnpm-lock.yaml b/pnpm-lock.yaml\n@@ -88,9 +88,8 @@\n-  lodash@4.18.0:\n-    engines: {node: \'>=20\'}\n+  lodash@4.17.21:\n')


# (工具调用, 生成结果的函数, 是否属于调研子任务)
STEPS = [
    ("run pnpm build", build_failed, False),
    ("read package.json", package_json, False),
    ("read src/utils/format.ts", format_ts, False),
    ("grep -rn lodash src/", grep_lodash, False),
    ("read pnpm-lock.yaml", lockfile, False),
    ("run node -v", lambda: "v18.19.0", False),
    ("web_search lodash 4.18 node version", lambda: search("lodash 4.18 node version", [
        ("lodash v4.18.0 发布说明", "https://github.com/lodash/lodash/releases/tag/4.18.0", "从 4.18.0 起要求 Node.js 20 或更高版本……"),
        ("升级到 4.18.0 后安装失败 · Issue #5890", "https://github.com/lodash/lodash/issues/5890", "ERR_PNPM_UNSUPPORTED_ENGINE……"),
        ("lodash - npm", "https://www.npmjs.com/package/lodash", "Lodash modular utilities. Latest version: 4.18.0……")] * 2), True),
    ("read_page lodash v4.18.0 发布说明", release_notes, True),
    ("read_page GitHub Issue #5890", github_issue, True),
    ("web_search pnpm engine-strict", lambda: search("pnpm engine-strict", [
        ("Settings (.npmrc) | pnpm", "https://pnpm.io/npmrc", "engine-strict：If this is enabled, pnpm will not install any package that claims to not be compatible……"),
        ("pnpm install | pnpm", "https://pnpm.io/cli/install", "--frozen-lockfile……")] * 3), True),
    ("read_page pnpm 文档", pnpm_docs, True),
    ("read CHANGELOG.md", changelog, True),
    ("read .github/workflows/ci.yml", ci_yml, True),
    ("read node_modules/lodash/package.json", lodash_pkg, True),
    ("edit package.json", lambda: '已修改 package.json：dependencies.lodash 从 "^4.17.0" 改为 "4.17.21"', False),
    ("run pnpm install", install_log, False),
    ("run pnpm build", build_ok, False),
    ("run pnpm test", test_log, False),
    ("git diff", git_diff, False),
]
TASK = "商城项目（shop-web）构建挂了，帮我查一下原因并修好。"
SUBTASK = "调研：lodash 4.18 为什么会让构建失败、项目和 CI 用的 Node 版本、有哪些修法。"


# ---------------- 英文模式（--lang en）：同一条轨迹，网页、文档、任务描述换成英文 ----------------
def format_ts_en():
    fns = []
    for name, op in [("formatPrice", "round"), ("formatCount", "clamp"), ("groupByCategory", "groupBy"), ("pickFields", "pick"),
                     ("debounceSearch", "debounce"), ("sortByPrice", "sortBy"), ("uniqueSkus", "uniqBy"), ("mergeOptions", "merge"),
                     ("chunkList", "chunk"), ("sumTotal", "sumBy"), ("deepCopy", "cloneDeep"), ("isEqualCart", "isEqual")]:
        fns.append(f"export function {name}(input: any, options: Record<string, unknown> = {{}}) {{\n"
                   f"  // Process product data with lodash's {op}\n  const merged = _.merge({{}}, DEFAULTS, options);\n"
                   f"  return _.{op}(input, merged as any);\n}}\n")
    return "import _ from 'lodash';\n\nconst DEFAULTS = { locale: 'zh-CN', currency: 'CNY', precision: 2 };\n\n" + "\n".join(fns) * 2


def search_en(q, items):
    return f"Search: {q}\n\n" + "\n\n".join(f"{i + 1}. {t}\n   {u}\n   {s}" for i, (t, u, s) in enumerate(items))


def release_notes_en():
    return page("lodash v4.18.0 release notes", [
        "## Breaking changes\nStarting with 4.18.0, lodash requires Node.js 20 or later. The engines field in package.json has been updated to node>=20.",
        "## New features\nAdded TypeScript type declarations for several functions; _.merge is about 30% faster when handling circular references.",
        "## Fixes\nFixed a security issue in _.template with certain inputs; fixed _.debounce timing drift while the page is hidden.",
        "## Upgrade guide\nIf your project still uses Node 18, upgrade Node first, or pin lodash to 4.17.21."], 7)


def github_issue_en():
    return page("Issue #5890: Install fails after upgrading to 4.18.0 (ERR_PNPM_UNSUPPORTED_ENGINE)", [
        "**Original poster**: We never upgraded lodash on purpose. After the lockfile was regenerated it resolved to 4.18.0, and pnpm install now fails outright in CI.",
        "**Reply**: Same problem here. Our CI image runs Node 18, and so do our local dev machines.",
        "**Maintainer**: Yes, 4.18 requires Node 20. In the short term you can pin lodash to 4.17.21 in package.json; in the long run, we recommend upgrading Node.",
        "**Reply**: Pinning 4.17.21 fixed it, thanks. Heads-up: a range like `^4.17.0` will resolve to 4.18."], 6)


def pnpm_docs_en():
    return page("pnpm docs: engine-strict and peer dependencies", [
        "engine-strict: when enabled, if a dependency's engines field does not match the current Node version, pnpm reports an error and aborts the install.",
        "strict-peer-dependencies: when enabled, missing or mismatched peer dependencies make the install fail. It has been off by default since pnpm 8.",
        "These options can be set in .npmrc, or overridden temporarily with command-line flags.",
        "We recommend keeping strict mode on in CI, so that environment mismatches surface early."], 9)


def changelog_en():
    return page("CHANGELOG.md", [f"## 2.3.{i}\n- Fix the cart quantity display\n- Speed up product list loading\n- Dependencies: regenerate pnpm-lock.yaml" for i in range(1, 2)]
                + [f"## 2.{2 - (i % 2)}.{i}\n- Add a coupon input component\n- Adjust the checkout page styles\n- Upgrade vite to 5.4" for i in range(6)], 3)


STEPS_EN = [
    ("run pnpm build", build_failed, False),
    ("read package.json", package_json, False),
    ("read src/utils/format.ts", format_ts_en, False),
    ("grep -rn lodash src/", grep_lodash, False),
    ("read pnpm-lock.yaml", lockfile, False),
    ("run node -v", lambda: "v18.19.0", False),
    ("web_search lodash 4.18 node version", lambda: search_en("lodash 4.18 node version", [
        ("lodash v4.18.0 release notes", "https://github.com/lodash/lodash/releases/tag/4.18.0", "Starting with 4.18.0, Node.js 20 or later is required…"),
        ("Install fails after upgrading to 4.18.0 · Issue #5890", "https://github.com/lodash/lodash/issues/5890", "ERR_PNPM_UNSUPPORTED_ENGINE…"),
        ("lodash - npm", "https://www.npmjs.com/package/lodash", "Lodash modular utilities. Latest version: 4.18.0…")] * 2), True),
    ("read_page lodash v4.18.0 release notes", release_notes_en, True),
    ("read_page GitHub Issue #5890", github_issue_en, True),
    ("web_search pnpm engine-strict", lambda: search_en("pnpm engine-strict", [
        ("Settings (.npmrc) | pnpm", "https://pnpm.io/npmrc", "engine-strict: If this is enabled, pnpm will not install any package that claims to not be compatible…"),
        ("pnpm install | pnpm", "https://pnpm.io/cli/install", "--frozen-lockfile…")] * 3), True),
    ("read_page pnpm docs", pnpm_docs_en, True),
    ("read CHANGELOG.md", changelog_en, True),
    ("read .github/workflows/ci.yml", ci_yml, True),
    ("read node_modules/lodash/package.json", lodash_pkg, True),
    ("edit package.json", lambda: 'Edited package.json: dependencies.lodash changed from "^4.17.0" to "4.17.21"', False),
    ("run pnpm install", install_log, False),
    ("run pnpm build", build_ok, False),
    ("run pnpm test", test_log, False),
    ("git diff", git_diff, False),
]
if EN:
    STEPS = STEPS_EN
    TASK = "The build of the shop project (shop-web) is broken. Please find out why and fix it."
    SUBTASK = "Research: why lodash 4.18 breaks the build, which Node versions the project and CI use, and what the possible fixes are."
