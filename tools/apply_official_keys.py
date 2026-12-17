"""把官方 mark scheme 答案应用到题库（2024-2025 新卷）。

用法：python tools/apply_official_keys.py
- 读取 _tmp/ms/_keys.json（session -> {题号: 字母}）
- 对 data/questions.json 与 data/batches/*.json 中的 mcq 题：
  * 若官方有答案：answer 对齐官方，answer_source 置 "official"；若原推导答案不同，记录 derived_answer 与 review_note。
  * 若官方缺某题（如 2025-05 1A TZ2 q33）：保留 derived，标 answer_source="derived" + needs_review=True。
"""
from __future__ import annotations
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = os.path.join(ROOT, "_tmp", "ms", "_keys.json")
MAIN = os.path.join(ROOT, "data", "questions.json")
BATCH = os.path.join(ROOT, "data", "batches")
NOTES = {
    "p1a-2025m-tz2": {33: "官方评分细则中该题答案未能自动解析（PDF 第 33 题行格式异常）；当前答案由推导得出，建议人工核对原卷。"},
}

def lookup(keys, session, num):
    m = keys.get(session) or {}
    return m.get(str(num))

def apply(q, keys, stats):
    if q.get("type") != "mcq":
        return
    ses = (q.get("source") or {}).get("session")
    num = (q.get("source") or {}).get("question")
    if not ses or ses not in keys:
        return
    off = lookup(keys, ses, num)
    if off:
        if q.get("answer") != off:
            q["derived_answer"] = q.get("answer")
            q["review_note"] = "官方 key 为 %s；原推导为 %s，已按官方修正，建议人工复核解析表述。" % (off, q.get("answer"))
            stats["fixed"].append((q["id"], q.get("answer"), off))
        q["answer"] = off
        q["answer_source"] = "official"
        stats["official"] += 1
    else:
        q["answer_source"] = "derived"
        q["needs_review"] = True
        note = NOTES.get(ses, {}).get(num, "官方评分细则中该题答案缺失，当前答案由推导得出，建议人工核对。")
        q["review_note"] = note
        stats["derived"].append(q["id"])

def main():
    keys = json.load(open(KEYS, encoding="utf-8"))
    stats = {"official": 0, "derived": [], "fixed": []}

    doc = json.load(open(MAIN, encoding="utf-8"))
    for q in doc["questions"]:
        apply(q, keys, stats)
    json.dump(doc, open(MAIN, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("questions.json：official=%d derived=%s fixed=%s" % (stats["official"], stats["derived"], stats["fixed"]))

    n_batch = 0
    for path in sorted(glob.glob(os.path.join(BATCH, "*.json"))):
        b = json.load(open(path, encoding="utf-8"))
        qs = b.get("questions")
        if not qs:
            continue
        st = {"official": 0, "derived": [], "fixed": []}
        for q in qs:
            if (q.get("source") or {}).get("session") in keys:
                apply(q, keys, st)
        if st["official"] or st["derived"]:
            json.dump(b, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            n_batch += 1
            print("  %s：official=%d derived=%s fixed=%s" % (os.path.basename(path), st["official"], st["derived"], st["fixed"]))
    print("已更新批次文件数：", n_batch)

if __name__ == "__main__":
    main()
