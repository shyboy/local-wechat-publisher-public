# Repo migration guide

If you want to publish this skill as a standalone GitHub repository, use this target structure:

```text
local-wechat-publisher-public/
├── SKILL.md
├── README.md
├── .gitignore
├── RELEASE_CHECKLIST.md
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

## Recommended steps

1. Create a new empty GitHub repository named `local-wechat-publisher-public`.
2. Copy the whole public skill folder into that repository root.
3. Verify that no generated article artifacts were copied.
4. Verify that no private config, tokens, or project-specific content were copied.
5. Commit and push.

## Minimal commands

```bash
git init
git add SKILL.md README.md .gitignore RELEASE_CHECKLIST.md prompts scripts output/wechat/.gitkeep
git commit -m "feat: add public local wechat publisher skill"
```

## Optional cleanup before first push

- Re-read `README.md` once from the repo root
- Confirm `.gitignore` excludes generated output
- Confirm `scripts/local_wechat_workflow.py` defaults to relative paths only
- Confirm prompt templates do not mention any private repository paths
