# Release checklist

Include these files when publishing the public skill:

- `SKILL.md`
- `README.md`
- `.gitignore`
- `prompts/magazine_local_prompt.txt`
- `prompts/image_prompt_agent.txt`
- `scripts/local_wechat_workflow.py`
- `scripts/inject_inline_images.py`
- `output/wechat/.gitkeep`

Do not include:

- generated HTML files
- generated prompt outputs
- generated draft JSON files
- generated cover images
- any private config files
- any local credentials or tokens
- any private article drafts used during testing
