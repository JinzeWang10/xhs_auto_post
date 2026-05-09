---
name: publish-batch
description: Publish all ready posts in a run to xiaohongshu via MCP, using each post's schedule_at. Use after the user approved drafts via /review-batch (e.g. "/publish-batch 2026-05-09-apology-001"). Skips posts marked needs_human or failed unless --force.
---

# /publish-batch

把 run 里所有 `status: ready` 的 post 发布到小红书。需要用户**显式确认**才执行 MCP 调用。

## 用法

```
/publish-batch <run_id>
```

## 前置检查

1. Read `drafts/<run_id>/manifest.json`，校验存在。
2. 如果 manifest.status 是 `published`：报错"已发布过，不重复"。中止。
3. 调 `mcp__xiaohongshu__check_login_status`。未登录 → 报错让用户去 MCP 服务端扫码。中止。

## 确认门

打印将要发布的清单（标题 + schedule_at + 图片数）+ 跳过的 post（needs_human / needs_images / failed），然后**停下问用户**：

> "确认发布以上 N 篇？(yes / no)"

收到 `yes` 之外的回答就中止，不发任何东西。

## 发布

确认后，逐篇处理 status=ready 的 post（按 k 顺序）：

1. Read `drafts/<run_id>/post-<k>/draft.md` 拿到当前 title/body/tags（用户可能改过）。
2. Read `drafts/<run_id>/post-<k>/images.json` 拿图片绝对路径数组。
3. 调 `mcp__xiaohongshu__publish_content`，参数：
   - `title`: draft.title
   - `content`: draft.body
   - `images`: images.json 里的路径数组
   - `tags`: draft.tags
   - `schedule_at`: manifest.posts[k-1].schedule_at
4. 从 MCP 返回里**尽力提取** `feed_id` 和 `xsec_token`（这俩是后续调 `get_feed_detail` 采集互动数据的凭证，没有就采不到任何 metrics）。常见出现位置（按优先级试）：
   - `mcp_response.feed_id` / `mcp_response.xsec_token`
   - `mcp_response.data.feed_id` / `mcp_response.data.xsec_token`
   - `mcp_response.url` 里的 query/path 片段（兜底用正则提）

   找不到也不报错——存 `null` 即可，记录 `mcp_response` 全文供后续 reconcile 用。

5. 把记录写入 `posts/<run_id>-post-<k>.json`：

```json
{
  "run_id": "...",
  "k": 1,
  "topic": "道歉小人",
  "title": "...",
  "tags": ["..."],
  "images": ["..."],
  "schedule_at": "2026-05-10T20:00:00+08:00",
  "published_at": "2026-05-09T12:34:56+08:00",
  "feed_id": "<extracted or null>",
  "xsec_token": "<extracted or null>",
  "mcp_response": { ... },
  "metrics_history": []
}
```

字段语义：
- `feed_id` / `xsec_token`：互动数据采集凭证。值为 `null` 表示发布时没拿到，需要后续 reconcile（比如等 schedule_at 过后调 `user_profile` 按 title 匹配回填）。
- `metrics_history`：append-only 快照列表，由 `tools/collect_metrics.py`（Phase 1）按衰减曲线追加 `{ts, likes, collects, comments, views}`。空数组 = 还没采过。

6. 单篇失败：写一条 `posts/<run_id>-post-<k>.error.json` 含错误信息，**继续下一篇**。

## 收尾

全部发完后：
1. 更新 `drafts/<run_id>/manifest.json` 的 `status` 为 `published`（或部分失败时 `partial_published`），追加 `published_at` 字段。
2. 输出汇总：成功 X 篇 / 失败 Y 篇 / 跳过 Z 篇，列出每篇的 schedule_at。

## 不做的事

- 未经用户确认绝不调 MCP
- 不修改 draft.md（用户改过的内容直接发）
- 不重发已发布过的 run
