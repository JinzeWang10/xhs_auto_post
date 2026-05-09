---
name: review-batch
description: Display all drafts in a run as a single readable view for human review. Use when the user wants to审稿 a batch produced by /post-batch (e.g. "/review-batch 2026-05-09-apology-001"). Read-only — for edits, the user edits draft.md files directly.
---

# /review-batch

把一次 run 的全部草稿拢成一页，方便人工过目。**只读**，不改文件。

## 用法

```
/review-batch <run_id>
```

`run_id` 不传时：列出 `drafts/` 下所有 run，按时间倒序。

## 步骤

1. Read `drafts/<run_id>/manifest.json`。
2. 按 post 顺序，依次读：
   - `drafts/<run_id>/post-<k>/brief.md`
   - `drafts/<run_id>/post-<k>/draft.md`
   - `drafts/<run_id>/post-<k>/images.json`
3. 用以下格式打印（不要写文件）：

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RUN: <run_id>   topic: <name>   status: pending_review
created: <created_at>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

POST 1 / N    ▸ ready    ▸ schedule: 2026-05-10 20:00
─────────────────────────────────────────
ANGLE: <brief.angle>

TITLE: <draft.title>

<draft.body>

TAGS: #tag1 #tag2 ...
IMAGES (<n>): file1.jpg, file2.jpg, ...
CRITIC: 42/50, rounds=1
─────────────────────────────────────────

POST 2 / N    ▸ needs_human    ...
```

4. 末尾给操作提示：
   - 想改某篇：直接编辑 `drafts/<run_id>/post-<k>/draft.md`（修改 title/body/tags/images 任一字段后保存）
   - 想发布：`/publish-batch <run_id>`
   - 想重写一篇：手动删 post-<k>/ 后用 /post-batch 重跑（暂不支持单篇重跑）

## 不做的事

- 不修改任何文件
- 不调任何 subagent
- 不调 MCP
