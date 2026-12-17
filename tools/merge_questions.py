"""把 data/batches/*.json 合并进 data/questions.json。

批次文件格式：
{
  "questions": [ ...题目对象... ],      # 新题，按 id 去重
  "patches":   [ {"id": "...", 其他字段...} ]  # 对已有题目补充/覆盖字段
}

这样可以"一批一批"地扩充题库：每批一个 JSON，合并脚本负责去重与校验，
data/questions.json 始终是唯一的数据源。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MAIN = DATA / "questions.json"
BATCH_DIR = DATA / "batches"


def load(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def save(path: Path, payload) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main() -> int:
    if not MAIN.exists():
        print(f"找不到 {MAIN}", file=sys.stderr)
        return 1
    doc = load(MAIN)
    questions = doc["questions"]
    by_id = {q["id"]: q for q in questions}

    added = patched = 0
    for path in sorted(BATCH_DIR.glob("*.json")):
        batch = load(path)
        for q in batch.get("questions", []):
            if q["id"] in by_id:
                print(f"  跳过重复 id：{q['id']}（{path.name}）")
                continue
            questions.append(q)
            by_id[q["id"]] = q
            added += 1
        for patch in batch.get("patches", []):
            target = by_id.get(patch.get("id"))
            if target is None:
                print(f"  补丁找不到目标：{patch.get('id')}（{path.name}）")
                continue
            for key, value in patch.items():
                if key == "id":
                    continue
                target[key] = value
            patched += 1

    questions.sort(key=lambda q: (q["difficulty"], q["source"]["session"], q["source"]["question"]))
    doc["questions"] = questions
    save(MAIN, doc)
    print(f"合并完成：新增 {added} 道，打补丁 {patched} 道，题库共 {len(questions)} 道 → {MAIN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
