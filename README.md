# local-wechat-publisher-public

A reusable local-first skill for turning Markdown into WeChat-safe editorial HTML, planning cover and inline images, injecting uploaded images into HTML, generating preview JSON, and optionally creating a WeChat draft.

## What it does

- Generates an HTML prompt for editorial / magazine-style WeChat layout
- Generates a structured image-planning prompt for one cover plus two inline illustrations
- Archives generated HTML into a stable output directory
- Builds draft preview JSON for WeChat article payloads
- Supports optional cover generation and draft creation through `md2wechat`
- Injects uploaded inline images into `<!-- IMG:n -->` placeholders

## Why this skill exists

Most WeChat article workflows stop at “Markdown to HTML”. This one keeps a local-first publishing chain and adds two practical layers that are usually missing:

1. **Editorial quality**: the HTML prompt is tuned for refined, readable, long-form WeChat layout rather than generic conversion output.
2. **Semantic image planning**: inline images are anchored to specific sections, claims, moods, and metaphors instead of broad “AI article image” clichés.

## Folder structure

```text
local-wechat-publisher-public/
├── SKILL.md
├── prompts/
│   ├── magazine_local_prompt.txt
│   └── image_prompt_agent.txt
├── scripts/
│   ├── local_wechat_workflow.py
│   └── inject_inline_images.py
└── output/
    └── wechat/
```

## Typical workflow

### 1. Generate prompt files

```bash
python "scripts/local_wechat_workflow.py" "article.md" --json
```

This creates:
- `output/wechat/<article>.prompt.txt`
- `output/wechat/<article>.image-prompts.txt`

### 2. Generate HTML with your preferred model

Use the generated HTML prompt with your LLM or local model, then save the returned HTML.

### 3. Archive HTML and build preview JSON

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.html" --json
```

This creates:
- archived HTML
- WeChat draft preview JSON

### 4. Inject inline images

Prepare an image mapping JSON with uploaded image URLs, then run:

```bash
python "scripts/inject_inline_images.py" --html-in "article.html" --images-json "inline-images.json" --html-out "article.with-inline-images.html"
```

### 5. Optionally create a WeChat draft

```bash
python "scripts/local_wechat_workflow.py" "article.md" --html-in "article.with-inline-images.html" --thumb-media-id "<thumb_media_id>" --create-draft --json
```

## Notes

- The default path is preview-first. It does **not** formally publish.
- The script expects `md2wechat` to be available on `PATH` if you want cover generation, upload, or draft creation.
- Image fallback settings are read from `~/.config/md2wechat/config.yaml`.
- On Windows, verify generated JSON and files directly if terminal output looks garbled.

## Good fit

Use this when you want:
- magazine-style WeChat HTML
- local/offline-first workflow preference
- better semantic control over article illustrations
- preview JSON before draft creation
- reusable scripts instead of one-off manual prompting
