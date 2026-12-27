"""從 metadata.json 更新 README 的繁體中文翻譯清單。"""

import json
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- translations:start -->"
END = "<!-- translations:end -->"


def cell(value):
    """保留 Markdown 表格中的純文字。"""
    text = escape(" ".join(value.splitlines()), quote=False)
    return re.sub(r"([\\|\[\]*_`])", r"\\\1", text)


def catalog(entries):
    plugins, themes = [], []
    seen = set()
    for item in entries:
        if item["language"].lower() != "zh-tw":
            continue
        kind, key = item["type"], item["id"]
        if kind not in ("plugin", "theme") or not re.fullmatch(r"[\w-]+", key):
            raise ValueError(f"翻譯類型或檔案代號無效（{kind}, {key}）")
        path = f"{kind}s/{key}.json"
        if path in seen:
            raise ValueError(f"翻譯檔重複出現（{path}）")
        if not (ROOT / path).is_file():
            raise FileNotFoundError(path)
        seen.add(path)

        name = re.sub(r"^\[zh-tw\]\s*", "", item["title"], flags=re.I).strip()
        updated = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00"))
        date = updated.astimezone(timezone.utc).date()
        columns = [f"[{cell(name)}]({path})", cell(item["supported_versions"]), str(date)]
        if kind == "plugin":
            plugin = item["plugin"]
            if not re.fullmatch(r"[\w.-]+", plugin):
                raise ValueError(f"外掛 ID 無效（{plugin}）")
            columns.append(f"`{plugin}`")
        rows = plugins if kind == "plugin" else themes
        rows.append((name.casefold(), "| " + " | ".join(columns) + " |"))

    lines = [
        f"共 {len(seen)} 筆翻譯 · [外掛 {len(plugins)} 筆](#外掛) · [主題 {len(themes)} 筆](#主題)",
        "",
        "可用 `Ctrl + F` 或 `⌘ + F` 搜尋名稱或外掛 ID。點選名稱即可查看 `zh-tw` 翻譯檔。",
        "",
        "## 外掛",
        "",
        "| 名稱 | 支援版本 | 更新日期（UTC） | 外掛 ID |",
        "| --- | --- | --- | --- |",
        *[row for _, row in sorted(plugins)],
        "",
        "## 主題",
        "",
        "| 名稱 | 支援版本 | 更新日期（UTC） |",
        "| --- | --- | --- |",
        *[row for _, row in sorted(themes)],
    ]
    return "\n".join(lines)


def main():
    readme = ROOT / "README.md"
    original = readme.read_bytes().decode("utf-8")
    before, start, rest = original.partition(START)
    _, end, after = rest.partition(END)
    if not start or not end or START in rest or END in before or END in after:
        raise ValueError("README.md 須有一對順序正確的翻譯清單標記")
    entries = json.loads((ROOT / "metadata.json").read_text(encoding="utf-8"))
    newline = "\r\n" if "\r\n" in original else "\n"
    block = ("\n\n" + catalog(entries) + "\n\n").replace("\n", newline)
    result = before + start + block + end + after
    if result != original:
        readme.write_bytes(result.encode("utf-8"))


if __name__ == "__main__":
    main()
