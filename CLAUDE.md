# 小红书自动发帖项目

通过 [xiaohongshu-mcp](https://github.com/xpzouying/xiaohongshu-mcp) 让 Claude Code 直接调用 MCP 工具发布小红书笔记。

## MCP 服务

- 地址: `http://localhost:18060/mcp`
- 需先运行 `xiaohongshu-mcp-windows-amd64.exe` 启动服务

## 可用工具

| 工具 | 用途 | 限制 |
|------|------|------|
| `check_login_status` | 检查登录状态 | - |
| `publish_content` | 发布图文笔记 | 见下方参数详情 |
| `publish_with_video` | 发布视频笔记 | 仅支持本地文件路径 |
| `search_feeds` | 搜索笔记 | - |
| `list_feeds` | 获取推荐流 | - |
| `get_feed_detail` | 获取笔记详情 | 需要 feed_id + xsec_token |
| `post_comment_to_feed` | 评论笔记 | 需要 feed_id + xsec_token |
| `user_profile` | 获取用户信息 | 需要 user_id + xsec_token |

## publish_content 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | 是 | 标题，≤20字 |
| `content` | string | 是 | 正文，≤1000字，不要在正文里写 `#tag#`，tag 用下面的参数传 |
| `images` | string[] | 是 | 图片路径列表（本地绝对路径推荐，也支持 HTTP URL） |
| `tags` | string[] | 否 | 话题标签，如 `["美食", "旅行"]` |
| `schedule_at` | string | 否 | 定时发布，ISO8601 格式如 `2025-02-10T10:30:00+08:00`，支持 1 小时至 14 天内 |

## 项目结构

```
images/                    # 图片素材，按 topic 分子目录
  <topic-name>/            # 任意 topic，目录名自定
topics/                    # topic 配置文件 (JSON)，可选
docs/plans/                # 实施计划文档
```

## 发帖流程

1. 确认 MCP 服务已启动（`check_login_status`）
2. 用户给出 topic，Claude 自动生成标题、正文、tags
3. 图片来源灵活：可以是 `images/` 下已有的，也可以用户临时指定或从网上找
4. 调用 `publish_content` 发布
5. 如需定时发送，在发布时设置发送时间

## 内容规范

- **标题**: ≤20字
- **正文**: ≤1000字，小红书风格，不要在正文中写 `#tag#`
- **Tags**: 通过 `tags` 参数传入，不要写在正文里
- **图片**: 本地绝对路径优先，也支持网络 URL

## Topic 配置（可选）

对于反复发的系列 topic，可以在 `topics/` 下建 JSON 文件记录默认 tags 和风格提示：

```json
{
  "name": "甄嬛",
  "image_dir": "zhenhuan",
  "tags": ["甄嬛传", "后宫", "古装剧"],
  "style": "角色深度分析",
  "notes": "任意补充信息"
}
```

不建配置也行——用户直接告诉 Claude topic 是什么，Claude 自行决定内容和 tags。

## 注意事项

- 登录后不要在其他浏览器网页端登录小红书，否则会话会失效（手机 App 不受影响）
- 首次运行 MCP 会自动下载 headless 浏览器（约 150MB）
- 发布前务必检查登录状态
- 图片路径必须使用本地绝对路径
