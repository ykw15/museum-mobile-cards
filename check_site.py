from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent / "site"


def main() -> int:
    bad = []
    for p in ROOT.glob("*.html"):
        s = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"data:image/[a-zA-Z0-9.+-]+;base64,assets/", s):
            bad.append(f"{p.name}:direct-asset-prefix")
        if "data:image/jpeg;base64," in s and "assets/" in s:
            # Runtime JS prefixes must not be concatenated with extracted asset URLs.
            for m in re.finditer(r"data:image/[a-zA-Z0-9.+-]+;base64,[\"']\s*\+", s):
                bad.append(f"{p.name}:runtime-prefix")
                break
    if bad:
        print("invalid extracted image URL prefixes: " + ", ".join(bad), file=sys.stderr)
        return 1
    print(f"site checks passed: {len(list(ROOT.glob('*.html')))} HTML files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
