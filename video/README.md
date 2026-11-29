# YouTube Demo Video — Remotion 規劃（佔位）

形式：Remotion（React 產生影片），約 **3 分 30 秒**，1080p，繁體中文配音＋中英雙字幕。
配音：可用 Will 本人 ElevenLabs 克隆聲線「Will 保哥」（需 Will 確認授權使用）。
狀態：本目錄目前只有規劃，尚未建立 Remotion 專案；實測 benchmark 數字出來後再開工，
分鏡中的數字欄位一律留空待填，不預寫結論。

## 分鏡表

| 時間 | 畫面 | 旁白重點 | 素材 |
|---|---|---|---|
| 0:00–0:20 | 對話畫面重現：Agent 忘了使用者昨天說過的事 | Hook：你的 Agent 有金魚腦 | 對話 UI 動畫 |
| 0:20–0:40 | RAG 查文件 vs Agent 記憶的對比圖 | 記憶需要語意＋時間＋重要性，不只是搜尋 | 對比圖卡 |
| 0:40–1:00 | 架構圖動畫（同 README 的 Mermaid 圖） | 一個 AlloyDB 就搞定記憶層 | 架構圖 |
| 1:00–1:50 | Notebook 實跑加速畫面：建表、寫入繁中記憶、建索引 | 從零到 1,200 筆記憶 | Colab 錄影 |
| 1:50–2:30 | Benchmark 長條圖競速動畫 | Exact / HNSW / IVFFlat / SCaNN 的 Recall@10 與 p95（數字待實測回填） | `results/benchmark_chart.png` + CSV |
| 2:30–3:00 | 兩輪對話真實示範 | 第二輪正確引用第一輪偏好，它真的記得 | Notebook 第 6 節錄影 |
| 3:00–3:30 | 三個重點收尾 + Repo 連結 + #AlloyDBSprint | CTA：自己跑一次 Notebook | 結尾圖卡 |

## 素材清單

- [ ] `results/benchmark_chart.png`（Notebook 第 4 節產生）
- [ ] `results/benchmark_results.csv`（圖表動畫的數據來源）
- [ ] README 架構圖（Mermaid 匯出或重繪為 Remotion 元件）
- [ ] 兩輪對話示範錄影（Notebook 第 6 節）
- [ ] Colab 建表／寫入畫面錄影（Notebook 第 2–3 節）
- [ ] 配音稿（依分鏡表逐段撰寫，待 Will 審閱）
- [ ] 中英字幕檔（配音定稿後產生）

## 待辦

1. Notebook 在 Colab 跑通、benchmark 實測數字回填後，依本表建立 Remotion 專案。
2. 配音稿先給 Will 看過再錄製／合成。
3. 上架 YouTube 後，把連結回填 Google Sheets 的 Project List（由主任務處理，本 repo 不負責）。
