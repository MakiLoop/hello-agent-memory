[简体中文](CONTRIBUTING.md) | **English**

# Contributing

Thank you for helping make this book better!

## Reporting Issues

- **Errata.** For typos, factual errors, broken links, or discrepancies between figures and text, use the [erratum template](https://github.com/MakiLoop/hello-agent-memory/issues/new/choose) to open an issue. Include the chapter or section and the original text.
- **Suggestions.** You're welcome to ask for an analysis of a particular memory system or point out passages that could be clearer.

## Editing the Book

The book's source files are in `src/`.

| File | Contents |
| --- | --- |
| `src/part1.md` | Part I |
| `src/part2.md` | Part II |
| `src/references.md` | References and Further Reading |
| `src/preface.html` | Foreword |

Follow these writing conventions.

- Add spaces between Chinese and English text, and use full-width Chinese punctuation.
- Use level-one headings for chapters (`# 一、……`), level-two headings for sections (`## （一）……`), and level-three headings for subsections (`### 1. ……`).
- Put illustrations in `assets/` and insert each in its own paragraph. Use the figure caption as alt text, as in `![图题](../assets/p2-01.jpg)`.
- Use anchors for links within the book. A chapter anchor looks like `#p2-c3`, a section anchor like `#p2-c3-s1`, and a subsection anchor like `#p2-c3-s1-t2` (`p1` for Part I and `p2` for Part II).

## Building the PDF Locally

You need Python 3.10+ and Node.js 18+.

```bash
pip install -r build/requirements.txt
python -m playwright install chromium
npm install --prefix build

python build/build.py          # 生成 dist/ 下的 PDF，核对结果在 build/qa/report.json
python build/build.py --fit    # 改了正文或图片后跑一次：自动调整图片大小，避免大块留白
python build/qa.py             # 逐页渲染成图片，检查版面
```

When publishing a new release, copy the generated PDF from `dist/` to `pdf/AI如何拥有记忆.pdf` for GitHub's online preview and upload it to Releases. Then run `python build/readme_images.py` to update the README header image (the three-dimensional book is rendered by `build/book3d.py`) and table-of-contents image (page numbers come from the newly generated PDF).

[Paged.js](https://pagedjs.org/) handles pagination in Chromium, with layout styles in `theme/book.css`. The fonts are Noto Sans SC and Noto Serif SC (SIL OFL 1.1). On the first build, `build/fonts.py` prepares them automatically.

## Modifying the labs

The labs live in `labs/` and depend only on the Python standard library. Recordings of the steps handled by an LLM are stored in the repository (`labs/*/recordings/*.json`) and are replayed when readers have no LLM configured. If you change a lab's code, data, or prompts, re-record it with a live model.

```bash
python labs/check.py                                 # 先确认 labs/.env 里的大模型能连通
python labs/02-memory-system/run.py --record         # 重新录制改动过的实验（会覆盖原来的录制记录）
python -m unittest discover -s labs/tests -v         # 组件测试 + 用回放把五个实验各跑一遍，检查要演示的结论是否成立
python labs/update_outputs.py                        # 用回放更新各实验 README 里的完整运行记录
```

Model responses can vary between runs. After re-recording, check each output against the claims in the book and the lab's recorded results section. If they differ, update the explanations to match the new output and make corresponding changes to the acceptance criteria in `labs/README.md` and the tests in `labs/tests/test_labs.py`. Keep the new recording without repeatedly re-recording to select a desired result. `labs/.env` contains a secret and is listed in `.gitignore`. Keep it out of commits.

## Chinese and English Documentation

The documentation is available in Chinese and English. English filenames end in `*.en.md` (for example, `README.en.md`, `labs/README.en.md`, and `guide/systems.en.md`). When editing a Chinese document, update its English counterpart as well. The `python labs/update_outputs.py` command writes the run logs at the end of each lab guide in both versions automatically. The book itself and the online reading site are currently available in Chinese only.

## Previewing the Reading Site Locally

```bash
python build/site.py           # 把 src/ 拆成每章一页
npm install --prefix site
npm --prefix site run dev
```

The online edition uses [VitePress](https://vitepress.dev/). Its configuration and theme are in `site/.vitepress/`. `build/site.py` also brings the documents in `labs/` and `guide/` into the site, rewriting links to chapters as site links and links to code as GitHub links. Pushes to main trigger automatic deployment to GitHub Pages.
