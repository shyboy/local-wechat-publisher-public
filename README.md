# local-wechat-publisher-public

一个给 **Claude / Claude Code** 使用的、本地优先（local-first）的公众号工作流 skill。

它不是独立产品，也不是 `md2wechat` 本体。
它更像一套可复用的“流程层”，把下面这条链路整理清楚：

- Markdown 文章
- 公众号 HTML prompt
- 正文配图 prompt / image plan
- inline image 注入
- draft preview JSON
- 按需进入公众号草稿箱

默认原则：**先预览，再成稿；先本地工作流，再考虑托管 API；不默认正式发布。**

---

## 先用一句话说明白：这到底是什么？

这是一个 **skill 仓库**。

它主要包含三类东西：

1. `SKILL.md`：告诉 Claude 这套流程该怎么走
2. `prompts/`：告诉模型怎么生成公众号 HTML / 配图方案
3. `scripts/`：用本地 Python 脚本处理归档、JSON、图片注入这些动作

所以它更接近：

> 一套给 Claude 用的公众号工作流模板

而不是：

> 一个安装完就能直接发布公众号的独立软件

---

## 这不是什么？

为了避免误解，先明确 4 件事：

- **它不是桌面软件**，不能双击打开就用
- **它不是 SaaS 平台**，不是在线一键发布器
- **它不是 `md2wechat` CLI 本体**
- **它不是通用 Markdown 转 HTML 工具**

如果你把它当成“完整产品”，大概率会看懵。

---

## 那 `md2wechat CLI` 又是什么？

`md2wechat CLI` 是一个 **外部命令行工具**，不是这个仓库自带的内容。

你可以把它理解成：

> 你电脑上另一个已经安装好的“公众号工具箱”

这个 skill 在需要接微信能力的时候，会借它完成这些动作：

- 上传图片到微信素材
- 生成封面图
- 创建公众号草稿
- 读取本地配置文件

也就是说，两者分工是这样的：

| 组件 | 作用 |
|---|---|
| 本仓库 | 定义工作流、提供 prompt、提供脚本 |
| `md2wechat CLI` | 执行和微信相关的动作 |

简单说：

- 这个仓库负责 **组织流程**
- `md2wechat CLI` 负责 **执行微信动作**

---

## 它们之间怎么配合？

把关系看成下面这条链路就清楚了：

```text
你的 Markdown 文章
  ↓
这个 skill 生成 prompt / 调用本地脚本
  ↓
你自己的模型生成公众号 HTML
  ↓
这个 skill 继续做归档 / 配图规划 / 图片注入 / preview JSON
  ↓
如果你明确要进草稿箱，再调用 md2wechat CLI
```

再直白一点：

```text
本仓库 = 流程层
md2wechat CLI = 执行层
Claude = 编排者
你自己的模型 = 生成 HTML / 图片 prompt 的能力来源
```

---

## 小白应该怎么理解这个项目？

如果你第一次接触这个仓库，只记住下面这 3 句话就够了：

### 1. 这是一个 skill，不是独立 App
它主要是给 Claude / Claude Code 用的。

### 2. 它默认依赖外部的 `md2wechat CLI`
如果你需要上传图片、生成封面、创建草稿，通常要先在本机装好 `md2wechat`。

### 3. 它的价值不在“转 HTML”本身
而在于把公众号文章从 Markdown 一路整理到“可预览 / 可进草稿箱”的完整链路。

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

这个仓库的作用，就是把这些环节整理成一套 **可复用、可迁移、可继续扩展** 的 skill 结构。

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

### 每个目录是干嘛的？

#### `SKILL.md`
给 Claude 看的说明书。
定义什么时候触发这个 skill、默认怎么走流程、哪些动作默认只做到 preview。

#### `prompts/`
给模型看的模板文件：

- `magazine_local_prompt.txt`：把 Markdown 转成公众号杂志风 HTML 的提示词模板
- `image_prompt_agent.txt`：给封面图和正文插图做语义规划的提示词模板

#### `scripts/`
给本地工作流用的脚本：

- `local_wechat_workflow.py`：主流程脚本，负责 prompt、HTML 归档、preview JSON、可选草稿创建
- `inject_inline_images.py`：把 `<!-- IMG:n -->` 占位符替换成微信图片链接

#### `output/wechat/`
默认输出目录。
所有生成出来的 prompt、HTML、JSON、封面等产物都可以落在这里。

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

重点是：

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

## 最简使用路径

如果你只是想快速理解怎么用，看这个最小流程就够了。

### 路径 A：只做到预览，不进草稿箱

#### 第一步：生成 prompt 文件

```bash
python "scripts/local_wechat_workflow.py" "article.md" --json
```

会生成：

- `output/wechat/<article>.prompt.txt`
- `output/wechat/<article>.image-prompts.txt`

#### 第二步：用你自己的模型生成 HTML

把 `.prompt.txt` 交给你常用的模型，生成公众号 HTML。
然后把结果保存成 `article.html`。

#### 第三步：归档 HTML 并生成预览 JSON

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.html" --json
```

这一步之后，你就已经完成：

- HTML 归档
- draft preview JSON 生成

这就是这个 skill 的默认安全路径。

---

### 路径 B：再加正文插图

先准备好一个图片映射 JSON（里面带 `wechat_url` 或 `src`），再执行：

```bash
python "scripts/inject_inline_images.py" --html-in "article.html" --images-json "inline-images.json" --html-out "article.with-inline-images.html"
```

这样会得到带插图的最终 HTML。

---

### 路径 C：明确需要时，再创建公众号草稿

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.with-inline-images.html" --thumb-media-id "<thumb_media_id>" --create-draft --json
```

注意：这一步是 **可选** 的。
默认工作流仍然是预览优先，不默认正式发布。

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

## 适合谁用？

这个仓库更适合下面这几类人：

- 已经在用 Claude / Claude Code，并希望把公众号流程标准化的人
- 已经有 Markdown 内容，想把它整理成公众号成品的人
- 想保留本地优先工作流，而不是完全依赖托管平台的人
- 想把“排版 + 配图 + preview + draft”串成一条链路的人
- 想让插图真正贴合段落语义，而不是只贴关键词的人

如果你想找的是“装完就能直接用的独立产品”，这个仓库可能并不适合你。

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

## License

If you publish this as an open repository, add the license you prefer here.
