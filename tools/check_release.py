"""Yayın kopyasının bağlantı ve dosya kapsamı denetimi."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")
TOKEN = re.compile(
    r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|"
    r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|"
    r"AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{24,})|"
    r"/home/" r"senaubuntu|[\w.+-]+:[^\s@]+@(?:github\.com|gitlab\.com)")
SKIP = {".git", "__pycache__"}

def main():
    files = [p for p in ROOT.rglob("*") if p.is_file()
             and not any(part in SKIP for part in p.relative_to(ROOT).parts)]
    issues = []
    for path in files:
        rel = path.relative_to(ROOT)
        if path.stat().st_size > 2_000_000 or path.suffix in {".pkl", ".pcap", ".parquet", ".so", ".deb"}:
            issues.append(f"Paket kapsamı: {rel}")
        if path.suffix in {".md", ".py", ".cc", ".h", ".svg", ".json", ".txt", ".csv", ".sh", ".tsv"}:
            text = path.read_text()
            if TOKEN.search(text):
                issues.append(f"Hassas bilgi deseni: {rel}")
            if path.suffix == ".md":
                for _, ref in LINK.findall(text):
                    target, _, fragment = ref.partition("#")
                    if not target or "://" in target:
                        continue
                    destination = path.parent / target
                    if not destination.exists():
                        issues.append(f"Bağlantı: {rel} → {target}")
                    if destination.is_file() and re.fullmatch(r"L\d+(?:-L\d+)?", fragment):
                        numbers = [int(n) for n in re.findall(r"\d+", fragment)]
                        if min(numbers) < 1 or max(numbers) > len(destination.read_text().splitlines()):
                            issues.append(f"Satır aralığı: {rel} → {ref}")
    for issue in issues:
        print(issue)
    print(f"{len(files)} dosya, {sum(p.stat().st_size for p in files):,} bayt, {len(issues)} bulgu")
    return bool(issues)

if __name__ == "__main__":
    raise SystemExit(main())
