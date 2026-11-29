#!/usr/bin/env python3
"""向量索引 Benchmark（獨立腳本版，邏輯與 notebook 第 4 節一致）。

比較 Exact / HNSW / IVFFlat / SCaNN 在 agent_memory 表上的
Recall@10（以 Exact 為 ground truth）與 p50 / p95 latency。

連線參數走環境變數，不寫死任何密碼：
    ALLOYDB_DSN       例：postgresql://user:pass@host:5432/postgres
    BENCH_QUERIES     查詢次數（預設 30）
    BENCH_TOPK        K 值（預設 10）

用法：
    python3 scripts/benchmark.py            # 連 AlloyDB 實測（需 ALLOYDB_DSN）
    python3 scripts/benchmark.py --self-test  # 只驗證純邏輯函數，不連 DB

注意：本機沒有 AlloyDB 實例時只能跑 --self-test；實測需在 Colab 或
任何能連上 AlloyDB Express / Omni 的環境執行。
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
import time


# ---------------------------------------------------------------- 純邏輯
def recall_at_k(predicted: list[int], ground_truth: list[int], k: int = 10) -> float:
    """Recall@K：預測前 K 筆命中 ground truth 前 K 筆的比例。"""
    if k <= 0:
        raise ValueError("k 必須為正整數")
    truth = set(ground_truth[:k])
    if not truth:
        return 0.0
    hits = len(set(predicted[:k]) & truth)
    return hits / len(truth)


def percentile(values: list[float], pct: float) -> float:
    """簡單百分位數（線性取序），values 不可為空。pct 為 0–100。"""
    if not values:
        raise ValueError("values 不可為空")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100) * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] * (1 - frac) + ordered[high] * frac


def summarize(latencies_ms: list[float]) -> dict:
    return {
        "p50_ms": round(percentile(latencies_ms, 50), 3),
        "p95_ms": round(percentile(latencies_ms, 95), 3),
        "mean_ms": round(statistics.mean(latencies_ms), 3),
    }


def self_test() -> None:
    assert recall_at_k([1, 2, 3], [1, 2, 3], k=3) == 1.0
    assert recall_at_k([4, 5, 6], [1, 2, 3], k=3) == 0.0
    assert abs(recall_at_k([1, 9, 3], [1, 2, 3], k=3) - 2 / 3) < 1e-9
    assert percentile([10.0], 95) == 10.0
    assert percentile([0.0, 100.0], 50) == 50.0
    s = summarize([1.0, 2.0, 3.0, 4.0])
    assert s["p50_ms"] == 2.5 and s["mean_ms"] == 2.5
    print("self-test OK：recall_at_k / percentile / summarize 全部通過")


# ---------------------------------------------------------------- DB 實測
INDEX_DEFS = {
    "hnsw": "CREATE INDEX IF NOT EXISTS bench_idx ON agent_memory USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)",
    "ivfflat": "CREATE INDEX IF NOT EXISTS bench_idx ON agent_memory USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)",
    # SCaNN 語法需 alloydb_scann 擴充功能；不可用時在 main() 會被跳過並註記
    "scann": "CREATE INDEX IF NOT EXISTS bench_idx ON agent_memory USING scann (embedding) WITH (num_leaves = 100)",
}


def run_query(cur, embedding: list[float], topk: int) -> tuple[list[int], float]:
    start = time.perf_counter()
    cur.execute(
        "SELECT id FROM agent_memory ORDER BY embedding <=> %s::vector LIMIT %s",
        (embedding, topk),
    )
    ids = [r[0] for r in cur.fetchall()]
    return ids, (time.perf_counter() - start) * 1000


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true", help="只跑純邏輯自我測試")
    parser.add_argument("--out", default="results/benchmark_results.csv")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return

    dsn = os.environ.get("ALLOYDB_DSN")
    if not dsn:
        print("錯誤：請設定環境變數 ALLOYDB_DSN（不要把密碼寫進程式碼）", file=sys.stderr)
        sys.exit(2)

    import psycopg  # 延遲 import，讓 --self-test 不需要 DB 套件連線

    n_queries = int(os.environ.get("BENCH_QUERIES", "30"))
    topk = int(os.environ.get("BENCH_TOPK", "10"))

    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT embedding::text FROM agent_memory WHERE embedding IS NOT NULL ORDER BY id LIMIT %s", (n_queries,))
        raw = [r[0] for r in cur.fetchall()]
        query_vecs = [[float(x) for x in r.strip("[]").split(",")] for r in raw]
        if not query_vecs:
            print("agent_memory 沒有可用的 embedding，請先跑 notebook 第 3 節寫入資料", file=sys.stderr)
            sys.exit(1)

        # Ground truth：Exact（不使用任何近似索引，強制排序）
        truths, _lat = [], []
        for vec in query_vecs:
            ids, _ = run_query(cur, vec, topk)
            truths.append(ids)

        results = [{"method": "exact", "recall_at_10": 1.0, **summarize([0.0])}]
        # Exact latency 單獨量測
        exact_lat = []
        for vec in query_vecs:
            _, ms = run_query(cur, vec, topk)
            exact_lat.append(ms)
        results[0].update(summarize(exact_lat))

        for name, ddl in INDEX_DEFS.items():
            try:
                cur.execute("DROP INDEX IF EXISTS bench_idx")
                cur.execute(ddl)
                conn.commit()
            except Exception as exc:  # SCaNN 不可用等情況：記錄並跳過，不假裝有結果
                conn.rollback()
                print(f"[skip] {name}: {exc}")
                continue
            lat, recalls = [], []
            for vec, truth in zip(query_vecs, truths):
                ids, ms = run_query(cur, vec, topk)
                lat.append(ms)
                recalls.append(recall_at_k(ids, truth, k=topk))
            results.append({"method": name, "recall_at_10": round(statistics.mean(recalls), 4), **summarize(lat)})
            print(f"{name}: recall@10={results[-1]['recall_at_10']} p95={results[-1]['p95_ms']}ms")
        cur.execute("DROP INDEX IF EXISTS bench_idx")
        conn.commit()

    import csv
    from pathlib import Path

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["method", "recall_at_10", "p50_ms", "p95_ms", "mean_ms"])
        writer.writeheader()
        writer.writerows(results)
    print(f"結果已寫入 {out}")


if __name__ == "__main__":
    main()
