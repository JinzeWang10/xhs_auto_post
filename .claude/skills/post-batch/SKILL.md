---
name: post-batch
description: Generate a batch of N xiaohongshu drafts for one topic via the planner→writer↔critic→visual pipeline. Use when the user asks to plan a content batch (e.g. "本周发 5 篇道歉小人", "/post-batch 道歉小人 5"). Outputs to drafts/<run-id>/ for human review. Does NOT publish — that's /publish-batch.
---

# /post-batch

把一个 topic 扇出成 N 篇定时发布的草稿。**不发布**，只产出 `drafts/<run-id>/` 供人工审稿。

## 用法

```
/post-batch <topic> <count>
```

例：`/post-batch 道歉小人 3`

`topic` 必须能匹配到 `topics/<topic>.json`（按 `name` 字段或文件名匹配，模糊匹配优先文件名）。

## 编排步骤

### Step 1 — 解析 + 校验

1. 把 `<topic>` 映射到具体配置：先尝试 `topics/<topic>.json`，再 Glob `topics/*.json` 读 `name` 字段匹配。
2. 校验 `<count>` 是 1-10 的整数。
3. 校验 `topics/<topic>.json` 中的 `image_dir` 在 `images/` 下确实存在且有图。

任一失败：直接报错给用户，不创建 run。

### Step 2 — 生成 run_id 并建目录

`run_id = YYYY-MM-DD-<image_dir>-NNN`，NNN 是当天该 image_dir 下递增序号（扫 `drafts/` 下同前缀目录确定）。

创建 `drafts/<run_id>/`。

### Step 3 — 调 planner

用 Agent 工具（subagent_type=planner）调一次。Prompt 里给：
- topic 配置文件绝对路径
- count
- 历史摘要：扫 `posts/` 下最近 30 天的记录，提取每条的 angle 字段拼成简短列表（无记录时明确告诉 planner "无历史，首次运行"）
- 时间窗口：从明天 20:00 起，每天一个时段，间隔 24h，时区 +08:00

把 planner 返回的 JSON 数组保存为 `drafts/<run_id>/_briefs.json`。

### Step 4 — 对每个 brief，跑 writer ↔ critic 循环

for k in 1..N:
1. mkdir `drafts/<run_id>/post-<k>/`
2. 把对应 brief 写入 `brief.md`（人类可读 YAML/markdown 形式）
3. **轮 1**: 调 writer subagent，prompt 含 brief + topic 路径。保存原始返回到 `draft.json`。
4. 调 critic subagent，prompt 含 draft.json 内容 + topic 路径。保存到 `critic.md`（追加，不覆盖）。
5. 如 `pass=true`：写最终 `draft.md`（人类可读：title / body / tags），continue。
6. 如 `pass=false`：**轮 2**: 再调 writer，prompt 加上 critic 的 fixes。再调 critic 评一次。
7. 仍 fail：保留 draft.md，但在 manifest 里把这篇标记 `status: needs_human`。

**重要**：循环中每一轮 writer/critic 调用都把完整请求和返回追加进 `critic.md`，方便复盘。

### Step 5 — 配图（按 topic.image_strategy 分支）

读 `topic.image_strategy`：

- **`"ai_gen"`**：调 image_gen subagent，prompt 含 brief + topic 路径 + run_id + k + 输出绝对路径 `images/<image_dir>/_generated/<run_id>-<k>.png`。返回的本地路径写进 `images.json`：`{"images": ["<path>"], "reason": "ai-generated", "prompt_used": "...", "model": "..."}`
- **`"local"` 或缺省**：调 visual subagent，从 `images/<image_dir>/` 选 3-9 张本地图，写 `images.json`

结果都写到 `drafts/<run_id>/post-<k>/images.json`，下游 publish-batch 不区分来源。

### Step 6 — 写 manifest

`drafts/<run_id>/manifest.json`：

```json
{
  "run_id": "2026-05-09-apology-001",
  "topic": "道歉小人",
  "topic_config": "topics/daoqian.json",
  "count": 3,
  "created_at": "2026-05-09T12:00:00+08:00",
  "status": "pending_review",
  "posts": [
    {
      "k": 1,
      "status": "ready",
      "schedule_at": "2026-05-10T20:00:00+08:00",
      "title": "...",
      "tags": ["..."],
      "images": ["..."],
      "critic_score": 42,
      "critic_rounds": 1
    }
  ]
}
```

`status: needs_human` 表示 critic 仍未通过；`ready` 表示可以发布。

### Step 7 — 提示用户

输出一个简短摘要：
- run_id
- 每篇的 title + schedule_at + status
- 提示运行 `/review-batch <run_id>` 审稿

## 错误处理

- planner 返回 < N 个 brief：报错让用户重跑，不要凑数。
- writer/critic 调用失败（API 错误等）：当前篇标 `status: failed` + 报错信息，继续后面的 post，不阻塞。
- visual 返回空数组：当前篇标 `status: needs_images`，但仍写入 manifest。

## 不做的事

- 不调 MCP，不发布，不调用 `publish_content`
- 不删除已有 drafts 目录
- 不读 images/ 下图片内容（只看文件名）
