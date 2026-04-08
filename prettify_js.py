from pathlib import Path

src = Path("onpe_main.js").read_text(encoding="utf-8", errors="ignore")
pretty = src.replace(";", ";\n").replace("{", "{\n").replace("}", "}\n")
Path("onpe_main_pretty.js").write_text(pretty, encoding="utf-8")
print("written onpe_main_pretty.js", len(pretty))
