#!/usr/bin/env python3
"""Local WeChat workflow: generate HTML and image prompts, archive HTML, build draft preview JSON, and optionally create a WeChat draft via md2wechat."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "prompts" / "magazine_local_prompt.txt"
DEFAULT_IMAGE_PROMPT_TEMPLATE = ROOT / "prompts" / "image_prompt_agent.txt"
DEFAULT_OUTPUT_DIR = ROOT / "output" / "wechat"
DEFAULT_AUTHOR = ""
DEFAULT_COVER_PRESET = "cover-editorial"
DEFAULT_COVER_ASPECT = "16:9"
DEFAULT_COVER_SIZE = ""
DEFAULT_COVER_STYLE = "editorial clean"
DEFAULT_IMAGE_CONFIG = Path.home() / ".config" / "md2wechat" / "config.yaml"
DEFAULT_COVER_TEMP_DIR = DEFAULT_OUTPUT_DIR / "generated-covers"
TITLE_LIMIT = 64
AUTHOR_LIMIT = 16
DIGEST_LIMIT = 120


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]", "-", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.rstrip(". ")
    return cleaned or "wechat-article"


def infer_title(markdown: str, markdown_path: Path) -> str:
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return markdown_path.stem


def infer_output_stem(markdown_path: Path, title: str) -> str:
    source_stem = sanitize_filename(markdown_path.stem)
    title_stem = sanitize_filename(title)
    return source_stem or title_stem or "wechat-article"


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_prompt(template: str, markdown: str) -> str:
    return template.replace("{{MARKDOWN_CONTENT}}", markdown.strip())


def build_image_prompt(template: str, title: str, digest: str, markdown: str) -> str:
    return (
        template.replace("{{ARTICLE_TITLE}}", title.strip())
        .replace("{{ARTICLE_DIGEST}}", digest.strip())
        .replace("{{MARKDOWN_CONTENT}}", markdown.strip())
    )


def generate_paths(stem: str, output_dir: Path) -> dict[str, Path]:
    safe_stem = sanitize_filename(stem)
    return {
        "prompt": output_dir / f"{safe_stem}.prompt.txt",
        "image_prompt": output_dir / f"{safe_stem}.image-prompts.txt",
        "html": output_dir / f"{safe_stem}.html",
        "draft_json": output_dir / f"{safe_stem}.draft.json",
        "cover": output_dir / f"{safe_stem}.cover.jpg",
    }


def infer_digest(markdown: str, max_len: int = DIGEST_LIMIT) -> str:
    lines = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("!"):
            continue
        lines.append(stripped)
    digest = re.sub(r"\s+", " ", " ".join(lines)).strip()
    if len(digest) <= max_len:
        return digest
    return digest[: max_len - 1].rstrip() + "…"


def build_draft_payload(title: str, html: str, digest: str, author: str, source_url: str, thumb_media_id: str | None) -> dict:
    article = {
        "article_type": "news",
        "title": title[:TITLE_LIMIT],
        "author": author[:AUTHOR_LIMIT],
        "digest": digest[:DIGEST_LIMIT],
        "content": html,
        "need_open_comment": 0,
        "only_fans_can_comment": 0,
    }
    if source_url:
        article["content_source_url"] = source_url[:1024]
    if thumb_media_id:
        article["thumb_media_id"] = thumb_media_id
    return {"articles": [article]}


def run_md2wechat(args: list[str]) -> subprocess.CompletedProcess[str]:
    exe = shutil.which("md2wechat") or str(Path.home() / "AppData" / "Local" / "md2wechat" / "md2wechat.EXE")
    return subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8")


def parse_json_from_output(output: str) -> dict:
    start = output.find("{")
    if start == -1:
        raise ValueError("No JSON object found in command output")
    return json.loads(output[start:])


def build_cover_prompt(title: str, digest: str, style: str, aspect: str) -> str:
    return (
        f"Generate a WeChat article cover image. Title: {title}. "
        f"Digest: {digest}. Style: {style}. "
        f"Requirements: horizontal cover, refined editorial look, clear whitespace, no text-heavy poster treatment, ratio {aspect}."
    )


def load_api_config(config_path: Path = DEFAULT_IMAGE_CONFIG) -> dict[str, str]:
    if not config_path.exists():
        raise ValueError(f"md2wechat config file not found: {config_path}")

    config_text = load_text(config_path)

    def pick(key: str) -> str:
        match = re.search(rf"^\s*{re.escape(key)}\s*:\s*(.+?)\s*$", config_text, re.MULTILINE)
        if not match:
            return ""
        value = match.group(1).strip()
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        return value

    return {
        "image_base_url": pick("image_base_url"),
        "image_key": pick("image_key"),
        "image_model": pick("image_model"),
        "http_timeout": pick("http_timeout"),
    }


def request_image_via_api(prompt: str, model: str, size: str, timeout: int | None = None) -> dict:
    config = load_api_config()
    base_url = config.get("image_base_url", "").rstrip("/")
    api_key = config.get("image_key", "")
    request_timeout = timeout or int(config.get("http_timeout") or 120)
    if not base_url or not api_key:
        raise ValueError("Fallback image generation requires image_base_url and image_key")

    payload: dict[str, str] = {
        "model": model or config.get("image_model", ""),
        "prompt": prompt,
    }
    if size:
        payload["size"] = size

    request = urllib.request.Request(
        url=f"{base_url}/images/generations",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=request_timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def download_image(url: str, output_path: Path, timeout: int = 180) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        output_path.write_bytes(response.read())
    return output_path


def upload_cover_image(image_path: Path) -> dict:
    proc = run_md2wechat(["upload_image", str(image_path), "--json"])
    parsed = parse_json_from_output(proc.stdout or proc.stderr)
    if proc.returncode != 0:
        raise ValueError(parsed.get("error") or parsed.get("message") or "Cover upload failed")
    return {"returncode": proc.returncode, "response": parsed}


def archive_cover_image(source_path: Path, target_path: Path) -> str:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_path, target_path)
    return str(target_path)


def generate_cover_via_cli(prompt: str, args: argparse.Namespace, cover_out: Path) -> dict:
    cmd = ["generate_image", prompt, "--json"]
    if args.cover_size:
        cmd.extend(["--size", args.cover_size])
    if args.cover_model:
        cmd.extend(["--model", args.cover_model])

    proc = run_md2wechat(cmd)
    parsed = parse_json_from_output(proc.stdout or proc.stderr)
    if proc.returncode != 0:
        raise ValueError(parsed.get("error") or parsed.get("message") or "Cover generation failed")

    original_url = parsed.get("data", {}).get("original_url")
    archived_cover = None
    if original_url:
        extension = Path(urllib.parse.urlparse(original_url).path).suffix or ".jpg"
        temp_path = download_image(original_url, DEFAULT_COVER_TEMP_DIR / f"{cover_out.stem}{extension}")
        archived_cover = archive_cover_image(temp_path, cover_out)

    return {
        "returncode": proc.returncode,
        "response": parsed,
        "method": "md2wechat_generate_image",
        "archived_cover": archived_cover,
    }


def generate_cover_via_fallback(title: str, digest: str, stem: str, args: argparse.Namespace, cover_out: Path) -> dict:
    prompt = build_cover_prompt(title, digest, args.cover_style, args.cover_aspect)
    response = request_image_via_api(prompt=prompt, model=args.cover_model, size=args.cover_size)
    image_candidates = response.get("data") or []
    image_url = ""
    if image_candidates and isinstance(image_candidates[0], dict):
        image_url = image_candidates[0].get("url", "")
    if not image_url:
        raise ValueError("Fallback image generation returned no downloadable image URL")

    extension = Path(urllib.parse.urlparse(image_url).path).suffix or ".jpg"
    local_path = download_image(image_url, DEFAULT_COVER_TEMP_DIR / f"{sanitize_filename(stem)}{extension}")
    archived_cover = archive_cover_image(local_path, cover_out)
    uploaded = upload_cover_image(local_path)
    uploaded_data = uploaded["response"].get("data", {})
    media_id = uploaded_data.get("media_id")
    if not media_id:
        raise ValueError("Image was uploaded but no media_id was returned")

    return {
        "returncode": 0,
        "response": {
            "success": True,
            "code": "OK",
            "message": "Success",
            "data": {
                "media_id": media_id,
                "wechat_url": uploaded_data.get("wechat_url"),
                "image_url": image_url,
                "local_path": str(local_path),
                "fallback": True,
            },
        },
        "method": "direct_image_api_fallback",
        "archived_cover": archived_cover,
    }


def generate_cover(markdown_path: Path, title: str, digest: str, stem: str, args: argparse.Namespace, cover_out: Path) -> dict:
    _ = markdown_path
    prompt = build_cover_prompt(title, digest, args.cover_style, args.cover_aspect)
    try:
        return generate_cover_via_cli(prompt, args, cover_out)
    except Exception as cli_error:
        fallback_result = generate_cover_via_fallback(title=title, digest=digest, stem=stem, args=args, cover_out=cover_out)
        fallback_result["fallback_reason"] = str(cli_error)
        return fallback_result


def ensure_utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    ensure_utf8_stdout()

    parser = argparse.ArgumentParser(
        description="Generate local WeChat editorial prompts, archive HTML, build draft preview JSON, and optionally create a WeChat draft."
    )
    parser.add_argument("markdown_file", help="Markdown file path")
    parser.add_argument("--template", default=str(DEFAULT_TEMPLATE), help="HTML prompt template path")
    parser.add_argument("--image-prompt-template", default=str(DEFAULT_IMAGE_PROMPT_TEMPLATE), help="Image planning prompt template path")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory")
    parser.add_argument("--prompt-out", help="Custom prompt output path")
    parser.add_argument("--image-prompt-out", help="Custom image prompt output path")
    parser.add_argument("--html-in", help="Existing HTML file to archive into the workflow output")
    parser.add_argument("--html-out", help="Custom archived HTML output path; use with --html-in")
    parser.add_argument("--author", default=DEFAULT_AUTHOR, help="Draft author name")
    parser.add_argument("--source-url", default="", help="Optional source URL")
    parser.add_argument("--draft-json-out", help="Custom draft JSON output path")
    parser.add_argument("--cover-image", help="Existing cover image path for draft testing")
    parser.add_argument("--generate-cover", action="store_true", help="Try md2wechat image generation first, then fallback to direct image API if needed")
    parser.add_argument("--cover-preset", default=DEFAULT_COVER_PRESET, help="Reserved preset parameter for cover generation")
    parser.add_argument("--cover-style", default=DEFAULT_COVER_STYLE, help="Cover style hint")
    parser.add_argument("--cover-aspect", default=DEFAULT_COVER_ASPECT, help="Cover aspect ratio")
    parser.add_argument("--cover-size", default=DEFAULT_COVER_SIZE, help="Optional cover size")
    parser.add_argument("--cover-model", default="", help="Optional cover model")
    parser.add_argument("--test-draft", action="store_true", help="Run md2wechat test-draft against archived HTML plus cover image")
    parser.add_argument("--create-draft", action="store_true", help="Run md2wechat create_draft")
    parser.add_argument("--thumb-media-id", default="", help="Existing uploaded cover media ID")
    parser.add_argument("--json", action="store_true", help="Print JSON result")
    args = parser.parse_args()

    markdown_path = Path(args.markdown_file).resolve()
    template_path = Path(args.template).resolve()
    image_prompt_template_path = Path(args.image_prompt_template).resolve()
    output_dir = Path(args.output_dir).resolve()

    markdown = load_text(markdown_path)
    template = load_text(template_path)
    image_prompt_template = load_text(image_prompt_template_path)
    title = infer_title(markdown, markdown_path)
    digest = infer_digest(markdown)
    output_stem = infer_output_stem(markdown_path, title)
    default_paths = generate_paths(output_stem, output_dir)

    prompt_out = Path(args.prompt_out).resolve() if args.prompt_out else default_paths["prompt"]
    image_prompt_out = Path(args.image_prompt_out).resolve() if args.image_prompt_out else default_paths["image_prompt"]
    prompt = build_prompt(template, markdown)
    image_prompt = build_image_prompt(image_prompt_template, title, digest, markdown)
    write_text(prompt_out, prompt)
    write_text(image_prompt_out, image_prompt)

    result = {
        "markdown": str(markdown_path),
        "title": title[:TITLE_LIMIT],
        "digest": digest[:DIGEST_LIMIT],
        "output_stem": output_stem,
        "prompt_template": str(template_path),
        "image_prompt_template": str(image_prompt_template_path),
        "prompt_output": str(prompt_out),
        "image_prompt_output": str(image_prompt_out),
        "html_output": None,
        "draft_json_output": None,
        "generated_cover": None,
        "cover_output": None,
        "test_draft": None,
        "create_draft": None,
        "next_step": "Send the generated prompt to your HTML generation model, then feed the resulting HTML back with --html-in.",
    }

    if args.html_in:
        html_in = Path(args.html_in).resolve()
        html_content = load_text(html_in)
        html_out = Path(args.html_out).resolve() if args.html_out else default_paths["html"]
        write_text(html_out, html_content)
        result["html_output"] = str(html_out)
        result["next_step"] = "HTML archived. You can now build a preview JSON or create a WeChat draft."

        thumb_media_id = args.thumb_media_id or None
        if args.generate_cover:
            generated_cover = generate_cover(markdown_path, title, digest, output_stem, args, default_paths["cover"])
            result["generated_cover"] = generated_cover
            result["cover_output"] = generated_cover.get("archived_cover")
            thumb_media_id = generated_cover["response"].get("data", {}).get("media_id") or thumb_media_id

        draft_json_out = Path(args.draft_json_out).resolve() if args.draft_json_out else default_paths["draft_json"]
        payload = build_draft_payload(
            title=title,
            html=html_content,
            digest=digest,
            author=args.author,
            source_url=args.source_url,
            thumb_media_id=thumb_media_id,
        )
        write_text(draft_json_out, json.dumps(payload, ensure_ascii=False, indent=2))
        result["draft_json_output"] = str(draft_json_out)

        if args.test_draft:
            if not args.cover_image:
                raise SystemExit("--test-draft requires --cover-image.")
            proc = run_md2wechat(["test-draft", str(html_out), str(Path(args.cover_image).resolve()), "--json"])
            result["test_draft"] = {
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
            }

        if args.create_draft:
            if not thumb_media_id:
                raise SystemExit("--create-draft requires --thumb-media-id or --generate-cover.")
            proc = run_md2wechat(["create_draft", str(draft_json_out), "--json"])
            parsed = parse_json_from_output(proc.stdout or proc.stderr)
            result["create_draft"] = {
                "returncode": proc.returncode,
                "response": parsed,
            }
            if proc.returncode == 0:
                result["next_step"] = "WeChat draft created successfully."
            else:
                result["next_step"] = "create_draft failed. Check the returned JSON for details."

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(f"Title: {result['title']}")
    print(f"Prompt generated: {result['prompt_output']}")
    print(f"Image prompt generated: {result['image_prompt_output']}")
    if result["html_output"]:
        print(f"HTML archived: {result['html_output']}")
    if result["draft_json_output"]:
        print(f"Draft JSON generated: {result['draft_json_output']}")
    if result["cover_output"]:
        print(f"Cover archived: {result['cover_output']}")
    if result["generated_cover"]:
        cover_data = result["generated_cover"]["response"].get("data", {})
        media_id = cover_data.get("media_id")
        image_url = cover_data.get("image_url")
        if media_id:
            print(f"Cover media ID: {media_id}")
        if image_url:
            print(f"Cover source URL: {image_url}")
        if result["generated_cover"].get("fallback_reason"):
            print(f"Fallback used: {result['generated_cover']['fallback_reason']}")
    print(result["next_step"])


if __name__ == "__main__":
    main()
