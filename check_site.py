from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent / "site"
REPO = ROOT.parent

ALL_CARD_PAGES = [
    "liaoning-museum.html",
    "chaoyang-museum.html",
    "beita-museum.html",
    "shenyang-museum.html",
    "shenyang-palace.html",
    "china-archaeology-museum.html",
    "capital-museum.html",
    "national-zoological-museum.html",
    "chengdu-museum.html",
    "china-arts-craft-museum.html",
]

CANDIDATE_PAGES = {
    "china-archaeology-museum.html": "中国考古博物馆",
    "capital-museum.html": "首都博物馆",
    "national-zoological-museum.html": "国家动物博物馆",
    "chengdu-museum.html": "成都博物馆",
    "china-arts-craft-museum.html": "中国工艺美术馆",
}

CANDIDATE_HASHES = {
    "china-archaeology-museum.html": "#/exhibitions/permanent",
    "capital-museum.html": "#/exhibitions/tongshi",
    "national-zoological-museum.html": "#/museum/overview",
    "chengdu-museum.html": "#/exhibitions/gudai",
    "china-arts-craft-museum.html": "#/exhibitions/wenmai",
}


def main() -> int:
    bad = []
    html_files = sorted(ROOT.glob("*.html"))
    html_by_name = {p.name: p for p in html_files}

    for p in html_files:
        s = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"data:image/[a-zA-Z0-9.+-]+;base64,assets/", s):
            bad.append(f"{p.name}:direct-asset-prefix")
        if "data:image/jpeg;base64," in s and "assets/" in s:
            # Runtime JS prefixes must not be concatenated with extracted asset URLs.
            for m in re.finditer(r"data:image/[a-zA-Z0-9.+-]+;base64,[\"']\s*\+", s):
                bad.append(f"{p.name}:runtime-prefix")
                break
        if "cdn.jsdelivr.net" in s or "fastly.jsdelivr.net" in s:
            bad.append(f"{p.name}:jsdelivr-dependency")
        if p.name != "index.html":
            if "back-home" not in s:
                bad.append(f"{p.name}:missing-back-home")
            if "./index.html" not in s:
                bad.append(f"{p.name}:missing-online-index-link")

    for name, museum in CANDIDATE_PAGES.items():
        p = html_by_name.get(name)
        if p is None:
            bad.append(f"missing candidate page: {name}")
            continue
        s = p.read_text(encoding="utf-8", errors="replace")
        if "../../../" in s:
            bad.append(f"{name}:parent-escape-link")
        if museum not in s:
            bad.append(f"{name}:missing-museum-title")
        if "博物馆说明卡汇总入口.html" not in s:
            bad.append(f"{name}:missing-file-protocol-summary-fallback")
        if 'class="back-home back-home-fab"' not in s:
            bad.append(f"{name}:missing-fab")

    index_path = ROOT / "index.html"
    root_index_path = REPO / "index.html"
    summary_path = REPO / "博物馆说明卡汇总入口.html"
    if not index_path.exists():
        bad.append("missing site/index.html")
    if not root_index_path.exists():
        bad.append("missing repository root index.html")
    if not summary_path.exists():
        bad.append("missing repository Chinese summary entry")
    elif index_path.exists() and root_index_path.exists():
        if index_path.read_bytes() != root_index_path.read_bytes():
            bad.append("site/index.html differs from root index.html")
        if root_index_path.read_bytes() != summary_path.read_bytes():
            bad.append("root index.html differs from Chinese summary entry")

    if index_path.exists():
        index_html = index_path.read_text(encoding="utf-8", errors="replace")
        online_urls = re.findall(r'onlineUrl:\s*"([^"#]+)(?:#[^"]*)?"', index_html)
        for url in online_urls:
            if url.startswith(("http://", "https://", "/")):
                bad.append(f"summary-link-not-relative-ascii: {url}")
                continue
            target = ROOT / url
            if not target.exists():
                bad.append(f"summary-link-target-missing: {url}")
        for name, fragment in CANDIDATE_HASHES.items():
            expected = f"{name}{fragment}"
            if expected not in index_html:
                bad.append(f"summary-missing-hash-link: {expected}")
        for name in ALL_CARD_PAGES:
            if name not in index_html:
                bad.append(f"summary-missing-card: {name}")

    if bad:
        print("site checks failed:", file=sys.stderr)
        for item in bad:
            print(f" - {item}", file=sys.stderr)
        return 1

    print(f"site checks passed: {len(html_files)} HTML files; {len(CANDIDATE_PAGES)} candidate pages verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
