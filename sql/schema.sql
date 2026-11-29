-- ============================================================
-- AlloyDB Agent Memory — Schema
-- 與 notebooks/alloydb_agent_memory_zhtw.ipynb 第 2 節一致。
-- 需在 AlloyDB for PostgreSQL（Express / 正式版）或
-- AlloyDB Omni 本地實例上執行。SCaNN 索引需要 alloydb_scann
-- 擴充功能；若環境不支援，請只建立 HNSW / IVFFlat 索引，
-- benchmark 會自動降級（詳見 notebook 第 1、4 節）。
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;
-- 以下兩個擴充功能僅 AlloyDB 提供；Omni / 標準 PostgreSQL 上可能不存在，
-- 執行失敗時請略過並依 notebook 的降級說明處理。
-- CREATE EXTENSION IF NOT EXISTS alloydb_scann;
-- CREATE EXTENSION IF NOT EXISTS google_ml_integration;

DROP TABLE IF EXISTS agent_memory;

CREATE TABLE agent_memory (
    id          BIGSERIAL PRIMARY KEY,
    agent_id    TEXT        NOT NULL,
    -- 記憶類型：episodic（事件）/ semantic（事實）/ preference（偏好）
    kind        TEXT        NOT NULL CHECK (kind IN ('episodic', 'semantic', 'preference')),
    content     TEXT        NOT NULL,               -- 繁體中文記憶原文
    embedding   vector(768),                        -- Gemini embedding，768 維
    metadata    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    importance  REAL        NOT NULL DEFAULT 0.5 CHECK (importance >= 0 AND importance <= 1),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE  agent_memory IS 'AI Agent 長期記憶：一列是一則記憶，向量與結構化欄位同表存放';
COMMENT ON COLUMN agent_memory.embedding IS 'Gemini embedding 向量（768 維，可於 notebook 設定 EMBED_DIM 調整）';

CREATE INDEX idx_agent_memory_agent_kind ON agent_memory (agent_id, kind);
CREATE INDEX idx_agent_memory_created_at ON agent_memory (created_at DESC);

-- ---------- 向量索引（三選一或依 benchmark 需要輪流建立） ----------
-- HNSW（pgvector）：通用、召回率高
-- CREATE INDEX idx_mem_hnsw ON agent_memory
--   USING hnsw (embedding vector_cosine_ops)
--   WITH (m = 16, ef_construction = 64);

-- IVFFlat（pgvector）：建索引快，適合先求有
-- CREATE INDEX idx_mem_ivfflat ON agent_memory
--   USING ivfflat (embedding vector_cosine_ops)
--   WITH (lists = 100);

-- SCaNN（AlloyDB 專屬，需要 alloydb_scann 擴充功能）：
-- 參數請依官方文件與資料量調整，以下為 notebook benchmark 使用的範例寫法。
-- CREATE INDEX idx_mem_scann ON agent_memory
--   USING scann (embedding)
--   WITH (num_leaves = 100);

-- 混合召回查詢範例（語意相似度 + 時近性 + 重要性）見 notebook 第 6 節。
