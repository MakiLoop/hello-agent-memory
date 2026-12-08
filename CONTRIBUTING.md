**简体中文** | [English](CONTRIBUTING.en.md)

# 参与贡献

谢谢你愿意让这本书变得更好！

## 反馈问题

- **勘误**：错别字、事实错误、链接失效、图文不符，请用 [勘误模板](https://github.com/MakiLoop/hello-agent-memory/issues/new/choose) 提 Issue，写清楚章节和原文。
- **建议**：想看哪个记忆系统的拆解、哪里讲得不够清楚，也欢迎直接提。

## 修改正文

正文都在 `src/` 下：

| 文件 | 内容 |
| --- | --- |
| `src/part1.md` | 上篇 |
| `src/part2.md` | 下篇 |
| `src/references.md` | 参考资料与延伸阅读 |
| `src/preface.html` | 写在前面 |

写作约定：

- 中英文之间加空格，使用中文全角标点。
- 一级标题是章（`# 一、……`），二级是节（`## （一）……`），三级是小节（`### 1. ……`）。
- 配图放在 `assets/`，单独成段插入，图片的替代文字就是图题：`![图题](../assets/p2-01.jpg)`。
- 书内跳转用锚点：章 `#p2-c3`，节 `#p2-c3-s1`，小节 `#p2-c3-s1-t2`（`p1` 上篇、`p2` 下篇）。

## 本地生成 PDF

需要 Python 3.10+ 和 Node.js 18+。

```bash
pip install -r build/requirements.txt
python -m playwright install chromium
npm install --prefix build

python build/build.py          # 生成 dist/ 下的 PDF，核对结果在 build/qa/report.json
python build/build.py --fit    # 改了正文或图片后跑一次：自动调整图片大小，避免大块留白
python build/qa.py             # 逐页渲染成图片，检查版面
```

发布新版本时，把 `dist/` 里生成的 PDF 复制为 `pdf/AI如何拥有记忆.pdf`（供 GitHub 在线预览），同时上传到 Releases；再运行 `python build/readme_images.py`，更新 README 的头图（立体书由 `build/book3d.py` 绘制）和目录图（页码取自刚生成的 PDF）。

排版用 [Paged.js](https://pagedjs.org/) 在 Chromium 里分页，版式在 `theme/book.css`。字体是 Noto Sans SC 和 Noto Serif SC（SIL OFL 1.1），第一次构建时 `build/fonts.py` 会自动准备好。

## 修改配套实验

实验在 `labs/` 下，只依赖 Python 标准库。实验里由大模型完成的步骤，在仓库里以录制记录（`labs/*/recordings/*.json`）的形式保存，读者没有配置大模型时就回放它们。所以改了实验的代码、数据或提示词之后，需要用真实模型重新录制：

```bash
python labs/check.py                                 # 先确认 labs/.env 里的大模型能连通
python labs/02-memory-system/run.py --record         # 重新录制改动过的实验（会覆盖原来的录制记录）
python -m unittest discover -s labs/tests -v         # 组件测试 + 用回放把五个实验各跑一遍，检查要演示的结论是否成立
python labs/update_outputs.py                        # 用回放更新各实验 README 里的完整运行记录
```

模型每次的回答会有差异。重新录制后，逐条核对输出与书中的说法、实验说明中“录制运行的结果”一节是否一致；不一致时按新的输出修改说明，并在 `labs/README.md` 的验收条件和 `labs/tests/test_labs.py` 中同步调整。不要为了得到某个结果反复录制而只保留其中一次。`labs/.env` 中有密钥，已列入 `.gitignore`，不要提交。

## 中英文文档

说明文档有中英文两版，英文版的文件名是 `*.en.md`（如 `README.en.md`、`labs/README.en.md`、`guide/systems.en.md`）。修改中文说明时，请同步更新对应的英文版。实验说明末尾的运行记录由 `python labs/update_outputs.py` 同时写入两版，不需要手动复制。书的正文与在线阅读站目前只有中文。

## 本地预览在线阅读站

```bash
python build/site.py           # 把 src/ 拆成每章一页
npm install --prefix site
npm --prefix site run dev
```

在线站用 [VitePress](https://vitepress.dev/)，配置和主题在 `site/.vitepress/`。`build/site.py` 也会把 `labs/` 和 `guide/` 里的文档搬进网站：指向书中章节的链接改成站内地址，指向代码的链接改成 GitHub 地址。推送到 main 后会自动部署到 GitHub Pages。
