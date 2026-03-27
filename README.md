# local-wechat-publisher-public

一个**面向中文用户**的、本地优先（local-first）的公众号发布 skill。
它的目标不是把 Markdown 简单转成 HTML，而是把一篇文章走成一套更完整的公众号工作流：

- 生成适合微信公众号的安全 HTML
- 保持“杂志风 / 编辑感 / 长文可读性”
- 生成封面图与正文插图的提示词方案
- 把插图注入到 HTML 占位符中
- 生成 draft preview JSON
- 按需创建公众号草稿

默认原则：**先预览，再成稿；先本地工作流，再考虑托管 API；不默认正式发布。**

---

## 这个 skill 解决什么问题？

很多公众号工作流只做到一步：

> Markdown → HTML

但真正发布时，往往还缺这些关键层：

1. **版式不够像公众号成品**
   转出来只是普通网页感，不像经过设计的长文内容。

2. **插图只是在“配图”，没有在“服务论证”**
   图片常常只是泛泛的 AI 图、科技图，和上下文并不真正匹配。

3. **缺少稳定的本地链路**
   每次都靠手工拼 prompt、手工替换图片、手工整理 JSON，复用性很差。

这个仓库就是把这些环节整理成一套**可复用、可迁移、可继续扩展**的 skill 结构。

---

## 核心能力

### 1. 公众号杂志风 HTML 提示词
通过 `prompts/magazine_local_prompt.txt`，把 Markdown 转换需求描述成更适合模型执行的 HTML prompt。

重点保留：
- 微信安全标签约束
- 内联样式约束
- 长文阅读友好
- 留白、层级、节奏感
- 更偏中文内容环境下的公众号视觉语言

### 2. 段落级语义插图规划
通过 `prompts/image_prompt_agent.txt`，不是泛泛生成“AI 配图”，而是要求每张图都回答清楚：

- 这张图对应哪一段/哪一节
- 这段的核心论点是什么
- 读者此刻应该感受到什么情绪
- 最合适的视觉隐喻是什么
- 哪些套图元素必须排除

这一步的重点是：

> **先语义正确，再追求高级感。**

### 3. 本地工作流脚本
`scripts/local_wechat_workflow.py` 用来完成这些事：

- 生成 HTML prompt
- 生成 image prompt
- 归档 HTML
- 生成草稿预览 JSON
- 可选生成封面图
- 可选调用 `md2wechat` 创建公众号草稿

### 4. 正文插图注入
`scripts/inject_inline_images.py` 用来把：

```html
<!-- IMG:0 -->
<!-- IMG:1 -->
```

替换成已上传到微信后的图片链接，得到可继续进入草稿流程的最终 HTML。

---

## 适合谁用？

这个仓库适合：

- 想把 Markdown 内容转成公众号成品的人
- 想保留本地优先工作流的人
- 想把“排版 + 插图 + 草稿预览”串成一条链路的人
- 想做更有设计感的公众号 HTML，而不是普通 Markdown 转换的人
- 想让插图真正贴合上下文，而不是只贴合关键词的人

---

## 仓库结构

```text
local-wechat-publisher-public/
├── SKILL.md
├── README.md
├── .gitignore
├── RELEASE_CHECKLIST.md
├── REPO_MIGRATION.md
├── prompts/
│   ├── magazine_local_prompt.txt
│   └── image_prompt_agent.txt
├── scripts/
│   ├── local_wechat_workflow.py
│   └── inject_inline_images.py
└── output/
    └── wechat/
        └── .gitkeep
```

---

## 快速开始

### 第一步：生成 prompt 文件

```bash
python "scripts/local_wechat_workflow.py" "article.md" --json
```

会生成：

- `output/wechat/<article>.prompt.txt`
- `output/wechat/<article>.image-prompts.txt`

---

### 第二步：用你自己的模型生成 HTML

把第一步产出的 HTML prompt 交给你常用的模型，生成公众号 HTML。
然后把生成结果保存成一个 `.html` 文件。

---

### 第三步：归档 HTML 并生成草稿预览 JSON

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.html" --json
```

会生成：

- 归档后的 HTML
- 对应的 draft preview JSON

---

### 第四步：注入正文插图

先准备好一个图片映射 JSON（里面带 `wechat_url` 或 `src`），再执行：

```bash
python "scripts/inject_inline_images.py" --html-in "article.html" --images-json "inline-images.json" --html-out "article.with-inline-images.html"
```

---

### 第五步：按需创建公众号草稿

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.with-inline-images.html" --thumb-media-id "<thumb_media_id>" --create-draft --json
```

注意：这一步是**可选**的。默认工作流仍然是预览优先，不默认正式发布。

---

## 使用前提

如果你要用到封面生成、上传、草稿创建等能力，需要：

- 本机可用 `md2wechat`
- 已配置好对应的账号与接口能力

脚本默认会读取：

```text
~/.config/md2wechat/config.yaml
```

如果你只想用它生成 prompt、规划图片、归档 HTML、生成 preview JSON，那么可以先不接正式发布链路。

---

## 这个仓库最有价值的地方

如果只看脚本，这个仓库并不复杂。
它真正有价值的是两点：

### 1. 它不是“只会转 HTML”
而是把公众号内容生产拆成更接近真实编辑流程的几个层次：

- prompt
- HTML
- image plan
- injected HTML
- preview JSON
- draft

### 2. 它把“配图”从装饰层，提升到了论证层
很多文章配图的问题，不是“图不漂亮”，而是：

- 图和段落不对应
- 图和论点不对应
- 图和情绪不对应
- 图只是关键词联想，不是上下文表达

这个 skill 的设计重点，就是尽量减少这种错位。

---

## 适用场景

你可以用它来处理这些任务：

- “把这篇 Markdown 做成公众号 HTML”
- “做成更像杂志风的微信公众号版式”
- “给这篇文章补封面和正文插图方案”
- “把插图注入到现有 HTML 里”
- “先生成可预览 JSON，不要直接发布”
- “把最终稿放进公众号草稿箱”

---

## 默认原则

这个 skill 的默认行为是：

- **优先本地工作流**
- **优先预览，不优先正式发布**
- **优先语义正确，不优先视觉炫技**
- **优先长文可读性，不优先花哨设计**

---

## 后续可扩展方向

如果你要继续往下做，可以扩展：

- 更丰富的公众号 HTML 风格模板
- 不同内容类型的 image plan 策略
- 自动生成 inline-images.json
- 一键串联 image generation → upload → inject
- 更完整的 draft / preview / publish 管理链路

---

## 适合搭配什么使用？

推荐和这些能力搭配：

- Markdown 内容创作工作流
- 本地 LLM / Claude / Gemini / 其他可生成 HTML 的模型
- `md2wechat` CLI
- 自己的图片生成与上传链路

---

## License

If you publish this as an open repository, add the license you prefer here.
