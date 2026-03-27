---
name: local-wechat-publisher-public
description: Claude Code skill for a local-first WeChat publishing workflow. Use when Claude needs to help turn Markdown into WeChat-safe editorial HTML, generate image-planning prompts, inject inline images, build preview JSON, or optionally create a WeChat draft through an external md2wechat CLI instead of a hosted API-only path.
---

# Local WeChat Publisher

This repository is a **Claude skill**, not a standalone application.

Its role is to provide:
- workflow instructions for Claude
- prompt templates for HTML and image planning
- local helper scripts for archive / preview / injection steps

It may rely on an **external `md2wechat` CLI** for WeChat-specific actions such as image upload, cover generation, and draft creation.

Default goal: **generate previewable HTML / draft preview first, then create a draft only when explicitly requested; do not formally publish.**

## Core rules

1. **Prefer a local workflow first**. Do not default to a hosted API-only conversion path.
2. **Safe default**: unless the user explicitly asks for more, stop at one of these levels:
   - generate prompt / image prompt
   - archive HTML
   - generate draft preview JSON
   - create a draft-box draft
3. **Do not formally publish**.
4. Keep outputs in a dedicated publish directory such as `output/wechat/`.
5. Keep the role split clear:
   - this skill defines the workflow
   - prompt templates guide the model output
   - local scripts handle archive / JSON / injection tasks
   - `md2wechat` CLI handles WeChat-specific execution when needed

## Recommended file layout

Use any equivalent layout, but keep roles clear:

- `scripts/local_wechat_workflow.py`
- `scripts/inject_inline_images.py`
- `prompts/magazine_local_prompt.txt`
- `prompts/image_prompt_agent.txt`
- `output/wechat/`

## How to explain this skill to users

If the user seems confused, clarify the distinction like this:

- **This repo** = workflow layer
- **Claude / Claude Code** = orchestrator
- **User's own model** = generates HTML from prompts
- **External `md2wechat` CLI** = executes WeChat-side actions when needed

Do not imply that this repository alone is a complete one-click publishing product.

## Standard flow

### Path 1: Generate HTML / preview first

Use when the user says things like:
- “convert this into WeChat HTML”
- “make it magazine style”
- “preview first, do not publish”

Do:
1. Run the local workflow to generate `.prompt.txt` and `.image-prompts.txt`
2. If HTML already exists, pass it back into the workflow with `--html-in`
3. Generate a `.draft.json` preview file

Command pattern:

```bash
python "scripts/local_wechat_workflow.py" "<article.md>" --json
```

If HTML already exists:

```bash
python "scripts/local_wechat_workflow.py" "<article.md>" --html-in "<article.html>" --json
```

### Path 2: Generate or attach a cover image

Use when the user says:
- “generate a cover image”
- “include the cover too”

Prefer the local workflow to handle the cover chain:
- first try the CLI image generation path
- if that fails, use a fallback direct image-generation request → download → upload → fill `thumb_media_id`

Command pattern:

```bash
python "scripts/local_wechat_workflow.py" "<article.md>" --html-in "<article.html>" --generate-cover --json
```

### Path 3: Generate inline illustrations and inject them into HTML

Use when the user says:
- “generate inline illustrations”
- “inject images into the HTML”
- “do both cover and inline images”

#### Calibrate semantics before generating images

Inline illustrations are not generic “AI article images”. Each image must be anchored to a specific paragraph, section, or argumentative turn.

Before generating any inline image, make sure each image answers these five questions:

1. **Which paragraph / section / argument turn does it belong to?**
2. **What is the core point of that section?**
3. **What emotional tension should the reader feel there?**
4. **What visual metaphor best serves that point?**
5. **Which cliché elements must be excluded?**

If those five points are not clear, rewrite the image prompt first.

#### Review criteria when a generated image feels “off”

If the user says the image does not match the context, review it from these four angles:

- **Paragraph mismatch**: the image reflects the whole article theme, not the local section.
- **Argument blur**: the image only reflects broad keywords like “AI” or “judgment”, not the actual claim.
- **Emotional mismatch**: the section needs hesitation, restraint, pressure, pause, clarity, or decisiveness, but the image does not convey it.
- **Metaphor drift**: the metaphor is too abstract or too distant from the text.

#### Avoid generic visual shortcuts by default

Unless the article truly requires them, avoid defaulting to:
- robots in futuristic cities
- glowing brains
- floating UI panels
- blue sci-fi dashboards
- abstract circuit boards
- cyberpunk neon figures
- generic “future office” scenes
- any stock symbol that only says “this is about AI”

#### Execution order

1. Read `<article>-image-plan.json`, or generate one from `.image-prompts.txt`
2. Check whether each `inline_images` item clearly states section anchor, purpose, semantic focus, and exclusions
3. If the descriptions are still broad, rewrite prompts before generation
4. Generate the inline images
5. Download local copies
6. Upload them to WeChat-hosted materials and capture `wechat_url`
7. Build an `inline-images.json` mapping file
8. Run the injection script to replace `<!-- IMG:n -->`
9. Output `with-inline-images.html`
10. Generate `with-inline-images.draft.json` or another final preview JSON

Injection command pattern:

```bash
python "scripts/inject_inline_images.py" --html-in "<article.html>" --images-json "<inline-images.json>" --html-out "<with-inline-images.html>"
```

### Path 4: Create a WeChat draft

Use only when the user explicitly says:
- “put it into the draft box”
- “create a WeChat draft”

Preconditions:
- final HTML exists
- a valid `thumb_media_id` exists, either generated automatically or provided directly

Command pattern:

```bash
python "scripts/local_wechat_workflow.py" "<article.md>" --html-in "<final.html>" --thumb-media-id "<thumb_media_id>" --create-draft --json
```

## Suggested output files

Keep these artifacts when useful:

- `<article>.prompt.txt`
- `<article>.image-prompts.txt`
- `<article>.html`
- `<article>.cover.jpg`
- `<article>.draft.json`
- `<article>.with-inline-images.html`
- `<article>.with-inline-images.draft.json`
- `<article>.final-preview.json`
- `<article>.final-preview.summary.json`

## Decision rules

### A. User only says “generate a WeChat version”
Default to:
- prompt
- HTML
- draft preview

Do **not** create a draft by default.

### B. User says “do the cover and inline images too”
Default to:
- cover image
- inline images
- injected HTML
- final preview JSON

Do **not** create a draft unless explicitly requested.

### C. User says “use our local workflow”
Interpret that as:
- prefer the local workflow
- do not prioritize a hosted API-only mode
- default to safe preview outputs

### D. Image generation endpoint is unstable
Do not blindly retry. Instead:
1. check the image configuration
2. distinguish CLI failure from direct API failure
3. continue via fallback if the local workflow supports it

## Troubleshooting focus

### Image generation
Check your local config file or environment for values like:
- image key / token
- image base URL
- image model
- HTTP timeout

Typical issue patterns:
- slower image endpoints can look like failures if timeout is too low
- CLI image generation failure does not always mean the direct fallback path will fail too

### Encoding
On Windows, terminal output can be garbled. Validate the JSON files and generated artifacts before assuming the workflow failed.

## Response style

Report only the essentials:
- what was generated
- where the files are
- whether it was placed in the draft box
- whether it was preview-only

Do not over-explain the workflow unless the user asks.
