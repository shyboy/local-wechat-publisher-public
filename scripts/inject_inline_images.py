#!/usr/bin/env python3
"""Replace IMG placeholders in WeChat-safe HTML with uploaded image URLs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

IMG_PATTERN = re.compile(r"<!--\s*IMG:(\d+)\s*-->")


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_img_tag(src: str, alt: str = "") -> str:
    safe_alt = alt.replace('"', "&quot;")
    return (
        f'<section style="margin:26px 0 30px 0;padding:0;">'
        f'<img src="{src}" alt="{safe_alt}" '
        f'style="width:100%;display:block;border:0;height:auto;border-radius:6px;"/>'
        f"</section>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Replace IMG placeholders in HTML with WeChat image URLs.")
    parser.add_argument("--html-in", required=True, help="Input HTML file")
    parser.add_argument("--images-json", required=True, help="Image mapping JSON file")
    parser.add_argument("--html-out", required=True, help="Output HTML file")
    args = parser.parse_args()

    html_in = Path(args.html_in).resolve()
    images_json = Path(args.images_json).resolve()
    html_out = Path(args.html_out).resolve()

    html = load_text(html_in)
    image_data = json.loads(load_text(images_json))

    mapping: dict[int, dict] = {}
    for item in image_data.get("inline_images", []):
        index = item.get("index")
        if index is None:
            continue
        mapping[int(index)] = item

    def replace(match: re.Match[str]) -> str:
        index = int(match.group(1))
        item = mapping.get(index)
        if not item:
            return match.group(0)
        src = item.get("wechat_url") or item.get("src") or ""
        if not src:
            return match.group(0)
        alt = item.get("purpose") or item.get("position") or f"inline-image-{index}"
        return build_img_tag(src, alt)

    rendered = IMG_PATTERN.sub(replace, html)
    write_text(html_out, rendered)


if __name__ == "__main__":
    main()
