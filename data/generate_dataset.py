#!/usr/bin/env python3
"""繁體中文 AI Agent 記憶資料產生器。

產生可重現（fixed seed）的合成記憶資料，涵蓋三種類型：
- preference：使用者偏好
- episodic：對話／事件片段
- semantic：事實性知識

輸出：
- data/memories.jsonl（每行一筆 JSON）
- data/memories.csv

用法：
    python3 data/generate_dataset.py [--count 1200] [--seed 42]
                                     [--out-jsonl data/memories.jsonl]
                                     [--out-csv data/memories.csv]

注意：這是合成資料，只用於 benchmark 與 demo，不含任何真實個資。
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

# ---------------------------------------------------------------- 主題池
PEOPLE = ["小安", "阿哲", "小瑜", "冠廷", "怡君", "子軒", "佩珊", "俊傑", "雅婷", "承恩"]
PROJECTS = [
    "部落格改版", "線上課程平台", "電商後台", "內部知識庫", "客服機器人",
    "記帳 App", "預約系統", "數據儀表板", "文件翻譯管線", "會議摘要工具",
]
TECH = [
    "Angular", ".NET", "PostgreSQL", "AlloyDB", "Gemini", "Docker", "Kubernetes",
    "TypeScript", "Python", "Cloud Run", "Firebase", "GitHub Actions",
]
FOODS = ["牛肉麵", "滷肉飯", "珍珠奶茶", "小籠包", "鹽酥雞", "麻辣鍋", "壽司", "義大利麵"]
PLACES = ["台北", "新竹", "台中", "台南", "高雄", "花蓮", "宜蘭", "嘉義"]
TIMES = ["早上九點", "下午兩點", "週五下午", "每月第一個週一", "睡前", "午休時間"]

PREFERENCE_TEMPLATES = [
    "使用者偏好用{tech}開發新專案，理由是生態系成熟、文件完整。",
    "使用者喜歡在{time}專心寫程式，這段時間不要安排會議。",
    "使用者偏好繁體中文回覆，而且段落要短、一段只講一件事。",
    "使用者最喜歡的食物是{food}，聚餐時優先考慮有這道菜的餐廳。",
    "使用者偏好深色模式介面，長時間閱讀時眼睛比較不疲勞。",
    "使用者喜歡先看範例程式碼再看文字說明，學習新技術時尤其如此。",
    "使用者偏好把筆記存在{place}的工作室電腦上，出門只帶筆電備份。",
    "使用者不喜歡在{time}被打擾，除非是 production 緊急事故。",
    "使用者偏好用{tech}做自動化排程，已經行之有年。",
    "使用者喜歡{person}的簡報風格：先講結論，再補證據。",
]

EPISODIC_TEMPLATES = [
    "在{project}專案會議上，{person}提出把資料庫從本地 PostgreSQL 搬到 AlloyDB 的計畫。",
    "使用者上週在{place}參加技術研討會，聽了一場關於向量搜尋的分享。",
    "昨天除錯時發現{tech}的連線逾時問題，最後靠調整連線池設定解決。",
    "{person}在{time}分享了{project}的上線心得，提醒大家先備份再部署。",
    "使用者和{person}討論後決定，{project}先做 MVP，不要一次做滿所有功能。",
    "上個月{project}發生一次效能瓶頸，查詢從三秒降到兩百毫秒，關鍵是加了正確的索引。",
    "使用者在{place}的咖啡廳完成了{project}的第一版規格書。",
    "團隊回顧會議中提到，{tech}的版本升級讓建置時間縮短了四成。",
    "{person}提醒使用者：{project}的備份策略要在{time}前確認完畢。",
    "使用者記錄了一次成功的 demo：現場用繁體中文問答，系統正確引用了先前的對話記憶。",
]

SEMANTIC_TEMPLATES = [
    "AlloyDB 是 Google Cloud 上與 PostgreSQL 完全相容的資料庫服務，適合 OLTP 與分析混合工作負載。",
    "SCaNN 是 Google 的向量搜尋演算法，在 AlloyDB 中可用 alloydb_scann 擴充功能建立索引。",
    "pgvector 讓 PostgreSQL 可以儲存 embedding 向量並做相似度搜尋，常用索引有 HNSW 與 IVFFlat。",
    "{tech}是開發{project}時常用的技術之一，社群資源豐富。",
    "Recall@10 衡量向量搜尋在前十筆結果中找回正確答案的比例，是評估近似搜尋品質的常見指標。",
    "p95 延遲代表百分之九十五的查詢都能在此時間內完成，比平均值更能反映使用者體驗。",
    "Embedding 是把文字轉成固定維度向量的技術，語意相近的文字在向量空間中距離也相近。",
    "混合召回會同時考慮語意相似度、時間新近程度與重要性分數，而不是只看單一指標。",
    "AlloyDB AI Query Engine 可以在 SQL 裡直接呼叫 AI 函數，對資料做分類與生成，不必把資料搬出資料庫。",
    "AlloyDB Express 會在閒置一段時間後自動暫停，用多少算多少，適合開發與小型專案。",
]

TEMPLATES = {
    "preference": PREFERENCE_TEMPLATES,
    "episodic": EPISODIC_TEMPLATES,
    "semantic": SEMANTIC_TEMPLATES,
}


def make_one(rng: random.Random, kind: str, idx: int) -> dict:
    tpl = rng.choice(TEMPLATES[kind])
    content = tpl.format(
        tech=rng.choice(TECH),
        project=rng.choice(PROJECTS),
        person=rng.choice(PEOPLE),
        food=rng.choice(FOODS),
        place=rng.choice(PLACES),
        time=rng.choice(TIMES),
    )
    # 加上序號尾巴確保內容大致不重複，同時維持可重現
    content = f"{content}（紀錄 #{idx:04d}）"
    importance = {
        "preference": round(rng.uniform(0.6, 1.0), 2),
        "episodic": round(rng.uniform(0.3, 0.9), 2),
        "semantic": round(rng.uniform(0.4, 0.95), 2),
    }[kind]
    return {
        "id": idx,
        "agent_id": "demo-agent",
        "kind": kind,
        "content": content,
        "importance": importance,
        "metadata": {"source": "synthetic", "lang": "zh-Hant-TW"},
    }


def generate(count: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    kinds = ["preference", "episodic", "semantic"]
    rows = []
    for i in range(1, count + 1):
        kind = kinds[(i - 1) % 3]  # 三類均勻輪替
        rows.append(make_one(rng, kind, i))
    rng.shuffle(rows)
    # shuffle 後重新編號，避免 id 順序洩漏類別規律
    for new_id, row in enumerate(rows, start=1):
        row["id"] = new_id
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="產生繁中 Agent 記憶合成資料")
    parser.add_argument("--count", type=int, default=1200, help="筆數（預設 1200）")
    parser.add_argument("--seed", type=int, default=42, help="隨機種子（預設 42）")
    parser.add_argument("--out-jsonl", default=str(Path(__file__).with_name("memories.jsonl")))
    parser.add_argument("--out-csv", default=str(Path(__file__).with_name("memories.csv")))
    args = parser.parse_args()

    rows = generate(args.count, args.seed)

    with open(args.out_jsonl, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with open(args.out_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "agent_id", "kind", "content", "importance", "metadata"])
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["metadata"] = json.dumps(row["metadata"], ensure_ascii=False)
            writer.writerow(out)

    from collections import Counter

    dist = Counter(r["kind"] for r in rows)
    print(f"已產生 {len(rows)} 筆 -> {args.out_jsonl} / {args.out_csv}")
    print(f"類別分布：{dict(dist)}")
    print("範例：")
    for row in rows[:3]:
        print(f"  [{row['kind']}] {row['content']}")


if __name__ == "__main__":
    main()
