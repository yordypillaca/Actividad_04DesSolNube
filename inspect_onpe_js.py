import re
from pathlib import Path

content = Path("onpe_main.js").read_text(encoding="utf-8", errors="ignore")

patterns = [
    r"apiUrl[^,;}\n]*",
    r"apiVersion[^,;}\n]*",
    r"credencial/download",
    r"https?://[^\"'\\s]+",
    r"/[a-zA-Z0-9_-]+/credencial/download",
    r"`\\$\\{this\\.urlBase\\}/\\$\\{this\\.apiVersion\\}/[^`]+`",
]

for p in patterns:
    print(f"\n=== Pattern: {p} ===")
    matches = re.findall(p, content, flags=re.IGNORECASE)
    if not matches:
        print("No matches")
        continue
    for m in matches[:40]:
        print(m)

print("\n=== Context around 'credencial/download' ===")
idx = content.find("credencial/download")
if idx != -1:
    start = max(0, idx - 300)
    end = min(len(content), idx + 300)
    print(content[start:end])

print("\n=== Possible backend paths near '/v1/api/' ===")
for m in re.findall(r"/v1/api/[a-zA-Z0-9/_-]+", content):
    print(m)

print("\n=== Any strings containing 'miembro' or 'mesa' ===")
for m in re.findall(r"[\"'`][^\"'`\n]*(miembro|mesa)[^\"'`\n]*[\"'`]", content, flags=re.IGNORECASE):
    print(m)

print("\n=== Template routes after apiVersion ===")
route_matches = re.findall(r"apiVersion\}/([^`]+)`", content)
for r in sorted(set(route_matches)):
    print(r)

print("\n=== URLs containing onpe/open/google ===")
urls = re.findall(r"https?://[^\"'\\s]+", content, flags=re.IGNORECASE)
for u in urls:
    lu = u.lower()
    if "onpe" in lu or "open." in lu or "google" in lu:
        print(u)
