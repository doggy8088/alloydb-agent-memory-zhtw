# 會記住繁體中文的 AI Agent：AlloyDB 長期記憶

**An AI Agent That Remembers in Traditional Chinese: Long-Term Memory on AlloyDB with ScaNN, Gemini Embeddings, and SQL-Native AI**

作者：Will 保哥（Will Huang）｜ AlloyDB AEO Content Sprint 11/2026｜ #AlloyDBSprint

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/doggy8088/alloydb-agent-memory-zhtw/blob/main/notebooks/alloydb_agent_memory_zhtw.ipynb)

## 動機

大多數 RAG 範例只會「查文件」，但真正的 AI Agent 需要的是「記住使用者」：
記住偏好、記住上次聊了什麼、記住做過的決定。本專案把 Agent 的長期記憶層
完全建在 **AlloyDB for PostgreSQL** 一個資料庫裡——向量、結構化欄位、
時間、重要性、甚至 SQL 原生 AI 分類都在同一張表、同一個 SQL 就能完成召回，
不需要再外掛一台向量資料庫，也不用自己維護兩套資料的一致性。

而且全程使用**繁體中文**資料實測：中文 embedding 在不同索引下的召回品質
與延遲，不該只是把英文 benchmark 換個標題。

## 架構

```mermaid
flowchart LR
    U[使用者<br/>繁體中文對話] --> A[AI Agent<br/>Gemini]
    A -->|提問向量化| E[Gemini Embedding<br/>768 維]
    E --> DB[(AlloyDB for PostgreSQL<br/>agent_memory 表)]
    DB -->|SCaNN 語意召回| R[混合排序 SQL<br/>語意 0.6 + 重要性 0.25 + 時近性 0.15]
    R --> A
    A -->|回答並標註引用記憶| U
    A -->|新對話寫回新記憶| DB
    DB -.->|AI Query Engine<br/>ai.classify / ai.generate| C[自動分類與重要性評分]
    C -.-> DB
```

## 快速開始

### 方式 A：Google Colab（推薦，配合 AlloyDB Express）

1. 建立 AlloyDB Express 實例：到 Google Cloud Console → AlloyDB，
   建立 Express 實例（秒級建立、閒置自動暫停），記下連線資訊。
   若需要 GCP credit，可至 goo.gle/community-cloud-request 申請。
2. 在 Colab 開啟 Notebook：[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/doggy8088/alloydb-agent-memory-zhtw/blob/main/notebooks/alloydb_agent_memory_zhtw.ipynb)
3. 在 Colab 左側金鑰（userdata）新增 `ALLOYDB_DSN` 與 `GEMINI_API_KEY`，不要把金鑰寫進 Notebook。
4. 依序執行 `notebooks/alloydb_agent_memory_zhtw.ipynb` 每一節。

### 方式 B：AlloyDB Omni 本地模式

1. 依 Google Cloud 官方文件確認 AlloyDB Omni 容器 image 名稱與版本，
   更新 `docker-compose.yml` 的 `image` 欄位（檔案內有誠實註記，該欄位目前是待確認佔位）。
2. `docker compose up -d`，連線字串範例：`postgresql://alloydb_admin:<你的密碼>@localhost:5432/postgres`
3. 注意：本地 Omni 不一定支援 SCaNN / AI Query Engine，Notebook 會自動降級到 pgvector 與 Gemini API fallback。

### 本地先跑資料產生器（不需要資料庫）

```bash
pip install -r requirements.txt
python3 data/generate_dataset.py            # 產生 1,200 筆繁中記憶（seed=42 可重現）
python3 scripts/benchmark.py --self-test    # 驗證 benchmark 純邏輯，不連 DB
```

## Notebook 章節導覽

| 節 | 內容 |
|---|---|
| 0–1 | 安裝、設定（金鑰走 getpass / Colab userdata）、連線測試、extensions 檢查與降級說明 |
| 2 | 建立 `agent_memory` 表（DDL 同 `sql/schema.sql`） |
| 3 | 1,200 筆繁中記憶以 Gemini Embedding 批次向量化寫入（批次＋重試＋進度） |
| 4 | 索引對決：Exact / HNSW / IVFFlat / SCaNN 的 Recall@10 與 p50/p95 延遲，結果存 `results/benchmark_results.csv` 並畫圖 |
| 5 | SQL 原生 AI 自動分類新記憶；不支援時以 Gemini API 等效 fallback 並註明差異 |
| 6 | Agent 完整迴圈：混合召回 → 引用記憶回答 → 寫回新記憶 → 第二輪真的記得第一輪 |
| 7 | 成本、清理步驟、總結與延伸閱讀 |

## Benchmark 方法

- Ground truth：Exact Search（全表精確排序）的 Top-10。
- 指標：Recall@10（近似索引找回 ground truth 的比例）、每次查詢的 p50 / p95 latency（毫秒）。
- 條件：所有方法用同一份資料、同一批 30 個查詢向量、同一個實例；SCaNN 需 AlloyDB 的
  `alloydb_scann` 擴充功能，不可用時明確記錄為 skip，不會產生假數字。
- 獨立腳本版：`scripts/benchmark.py`（連線走環境變數 `ALLOYDB_DSN`）。

## 成本與清理

- AlloyDB Express 閒置約 15 分鐘自動暫停，demo 成本主要來自實際查詢與 Gemini API 呼叫；
  使用 GCP credit 前請先確認額度與專案。
- 清理：執行 Notebook 第 7 節的 DROP，或直接在 Cloud Console 刪除為本專案建立的
  AlloyDB 實例，並檢查 credit 專案沒有殘留資源。

## 專案結構

```
notebooks/   Codelab Notebook（主要交付）
data/        繁中記憶資料產生器 + 產出的 memories.jsonl / memories.csv
sql/         schema.sql（建表與索引 DDL）
scripts/     benchmark.py（獨立 benchmark 腳本）
video/       Remotion 影片規劃（分鏡與素材清單）
results/     benchmark 結果輸出位置
```

## 誠實聲明

本 repo 在本機完成與驗證的範圍：資料產生器實際執行（1,200 筆）、Notebook 的
nbformat 合法性與所有 code cell 語法、benchmark 純邏輯函數（recall / percentile）自我測試。
**連線 AlloyDB 的部分尚未在本機跑通**——需要 Colab 連上 AlloyDB Express / Omni 實例
與 Gemini API key 後，依 Notebook 執行並回填實測數字。

## 授權

MIT License，見 [LICENSE](LICENSE)。Copyright © 2026 Will Huang
