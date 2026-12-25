#!/usr/bin/env python3
"""Build static museum card site: extract embedded images to optimized WebP assets.

The source HTML remains a self-contained offline file. GitHub Pages build uses
the generated site/ directory, so the deployed page no longer carries base64
image payloads inside its HTML/JS.
"""
from __future__ import annotations

import base64
import hashlib
import io
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site"
MAX_WIDTH = 960
QUALITY = 78

PAGES = [
    ("liaoning-museum-prompt-rework-20261225.html", "liaoning-museum.html", "liaobo"),
    ("朝阳博物馆_手机端展览文物说明卡_20261225-prompt-rework-20261225.html", "chaoyang-museum.html", "chaoyang"),
    ("朝阳北塔博物馆_手机端展览文物说明卡_20261225.html", "beita-museum.html", "beita"),
    ("沈阳博物馆_手机端展览文物说明卡_20261225-prompt-rework.html", "shenyang-museum.html", "museum"),
    ("沈阳故宫博物院_多点位文物说明卡_交互版-prompt-rework.html", "shenyang-palace.html", "palace"),
    ("中国考古博物馆_手机端展览文物说明卡_20261226.html", "china-archaeology-museum.html", "archaeology"),
    ("首都博物馆_手机端展览文物说明卡_20261226.html", "capital-museum.html", "capital"),
    ("国家动物博物馆_手机端展览文物说明卡_20261226.html", "national-zoological-museum.html", "zoological"),
    ("成都博物馆_手机端展览文物说明卡_20261226.html", "chengdu-museum.html", "chengdu"),
    ("中国工艺美术馆_手机端展览文物说明卡_20261226.html", "china-arts-craft-museum.html", "arts-craft"),
]

DATA_URI_RE = re.compile(
    r"data:image/(?P<fmt>jpeg|jpg|png|webp|gif);base64,(?P<b64>[A-Za-z0-9+/=]+)"
)
LONG_B64_RE = re.compile(r"(?<![A-Za-z0-9+/=])(?P<b64>[A-Za-z0-9+/=]{2000,})(?![A-Za-z0-9+/=])")
IMG_TAG_RE = re.compile(r"<img\b(?![^>]*\bloading=)", re.IGNORECASE)


def decode_image(b64: str) -> bytes | None:
    try:
        raw = base64.b64decode(b64, validate=False)
    except Exception:
        return None
    if raw[:3] == b"\xff\xd8\xff" or raw[:8] == b"\x89PNG\r\n\x1a\n" or raw[:4] == b"RIFF":
        return raw
    return None


def optimize_image(raw: bytes, dest: Path) -> bool:
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            if im.width > MAX_WIDTH:
                h = round(im.height * MAX_WIDTH / im.width)
                im = im.resize((MAX_WIDTH, h), Image.Resampling.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGB")
            dest.parent.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=QUALITY, method=6)
        return True
    except Exception as exc:
        print(f"WARN: cannot optimize image: {exc}", file=sys.stderr)
        return False


def extract_page(html: str, page_key: str, assets_root: Path) -> tuple[str, int, int]:
    cache: dict[str, str] = {}
    stats = {"images": 0, "bytes": 0}

    def asset_url(raw: bytes) -> str:
        digest = hashlib.sha256(raw).hexdigest()[:16]
        if digest in cache:
            return cache[digest]
        dest = assets_root / page_key / f"{digest}.webp"
        if not dest.exists():
            if not optimize_image(raw, dest):
                return ""
        url = f"assets/{page_key}/{digest}.webp"
        cache[digest] = url
        stats["images"] += 1
        stats["bytes"] += len(raw)
        return url

    def replace_data_uri(match: re.Match[str]) -> str:
        raw = decode_image(match.group("b64"))
        if raw is None:
            return match.group(0)
        url = asset_url(raw)
        return url or match.group(0)

    def replace_raw_token(match: re.Match[str]) -> str:
        token = match.group("b64")
        raw = decode_image(token)
        if raw is None:
            return token
        url = asset_url(raw)
        return url or token

    html = DATA_URI_RE.sub(replace_data_uri, html)
    html = LONG_B64_RE.sub(replace_raw_token, html)
    # Raw image fields were stored as base64 and rendered with a JS prefix.
    # After extraction their values are same-site asset URLs, so remove that
    # prefix from template literals.
    html = re.sub(
        r"data:image/[a-zA-Z0-9.+-]+;base64,\$\{([^}]+)\}",
        lambda m: "${" + m.group(1) + "}",
        html,
    )
    # Some pages concatenate the data-URI prefix with a JS image variable.
    # After extraction the variable is a same-site asset URL, so the stale
    # base64 prefix must be removed to avoid an invalid data: URL.
    html = re.sub(
        r"data:image/[a-zA-Z0-9.+-]+;base64,(?=assets/)",
        "",
        html,
    )
    # JS image helpers may prepend a data-URI prefix to an extracted asset URL.
    html = re.sub(
        r'(return\s+)["\']data:image/[a-zA-Z0-9.+-]+;base64,["\']\s*\+\s*(IMAGE_DATA\[[^\]]+\]|a\.img)',
        r"\1\2",
        html,
    )
    html = IMG_TAG_RE.sub('<img loading="lazy" decoding="async"', html)
    # Above-the-fold hero and opened modal images should not wait for lazy loading.
    html = re.sub(
        r'<img loading="lazy" decoding="async"([^>]*class="hero-img"[^>]*)>',
        r'<img loading="eager" decoding="async" fetchpriority="high"\1>',
        html,
    )
    html = html.replace(
        '<img loading="lazy" decoding="async" class="modal-img"',
        '<img loading="eager" decoding="async" class="modal-img"',
    )
    html = html.replace(
        'alt="${esc(a.name)}" loading="lazy" decoding="async"',
        'alt="${esc(a.name)}" loading="eager" decoding="async"',
    )
    return html, stats["images"], stats["bytes"]


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True, exist_ok=True)

    index_src = ROOT / "博物馆说明卡汇总入口.html"
    if index_src.exists():
        shutil.copy2(index_src, OUT / "index.html")

    for source_name, ascii_name, key in PAGES:
        src = ROOT / source_name
        if not src.exists():
            print(f"ERROR: missing {src}", file=sys.stderr)
            return 1
        html = src.read_text(encoding="utf-8")
        html, count, raw_bytes = extract_page(html, key, OUT / "assets")
        (OUT / ascii_name).write_text(html, encoding="utf-8")
        (OUT / source_name).write_text(html, encoding="utf-8")
        remaining = len(re.findall(r"[A-Za-z0-9+/=]{2000,}", html))
        print(f"{ascii_name}: images={count}, raw_base64={raw_bytes}, remaining_long_tokens={remaining}, html={len(html)}")

    print(f"site ready: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
