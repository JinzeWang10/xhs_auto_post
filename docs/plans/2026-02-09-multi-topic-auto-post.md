# Multi-Topic Auto-Post Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 建立一套可复用的多 topic 小红书自动发帖系统，支持 Claude 自动生成内容、添加 tag、设置定时发送。

**Architecture:** 每个 topic 用一个 JSON 配置文件描述（名称、图片目录、默认 tags、内容风格）。Claude 读取配置后自动生成标题+正文+tags，调用 MCP `publish_content` 发布。图片按 topic 分目录存放在 `images/` 下。

**Tech Stack:** JSON 配置 + Claude Code MCP 调用 + xiaohongshu-mcp

---

### Task 1: 创建现有甄嬛传角色的 topic 配置

**Files:**
- Create: `topics/zhenhuan.json`
- Create: `topics/huafei.json`
- Create: `topics/anlingrong.json`
- Create: `topics/shenmeizhuang.json`
- Create: `topics/huanghou.json`

**Step 1: 创建 5 个 topic 配置文件**

```json
// topics/zhenhuan.json
{
  "name": "甄嬛",
  "image_dir": "zhenhuan",
  "tags": ["甄嬛传", "甄嬛", "后宫", "古装剧", "国产剧"],
  "style": "角色深度分析，结合剧情细节",
  "notes": "甄嬛是核心主角，可从成长线、感情线、权谋线多角度切入"
}
```

```json
// topics/huafei.json
{
  "name": "华妃",
  "image_dir": "huafei",
  "tags": ["甄嬛传", "华妃", "年世兰", "后宫", "古装剧"],
  "style": "角色分析，霸气与悲情并存",
  "notes": "华妃是最受欢迎的反派角色之一，强调她的真性情和悲剧命运"
}
```

```json
// topics/anlingrong.json
{
  "name": "安陵容",
  "image_dir": "anlingrong",
  "tags": ["甄嬛传", "安陵容", "后宫", "古装剧", "角色分析"],
  "style": "角色心理分析，自卑与黑化",
  "notes": "安陵容的黑化过程是经典剧情，可从原生家庭、自卑心理角度分析"
}
```

```json
// topics/shenmeizhuang.json
{
  "name": "沈眉庄",
  "image_dir": "shenmeizhuang",
  "tags": ["甄嬛传", "沈眉庄", "后宫", "古装剧", "闺蜜"],
  "style": "角色分析，端庄与清醒",
  "notes": "沈眉庄是甄嬛最好的闺蜜，强调她的清醒和骨气"
}
```

```json
// topics/huanghou.json
{
  "name": "皇后",
  "image_dir": "huanghou",
  "tags": ["甄嬛传", "皇后", "宜修", "后宫", "古装剧"],
  "style": "角色分析，隐忍与毒辣",
  "notes": "皇后是幕后大boss，表面端庄实则心狠手辣"
}
```

**Step 2: 验证配置文件**

确认每个 JSON 文件格式正确，`image_dir` 与 `images/` 下的实际目录对应。

**Step 3: Commit**

```bash
git add topics/
git commit -m "feat: add topic configs for 甄嬛传 characters"
```

---

### Task 2: 更新 CLAUDE.md 和 .gitignore

**Files:**
- Modify: `CLAUDE.md`
- Modify: `.gitignore`

**Step 1: 确认 CLAUDE.md 已更新**

CLAUDE.md 应包含：项目结构说明、发帖流程、内容生成规则、topic 配置格式。（已在本次对话中完成）

**Step 2: 更新 .gitignore（如需要）**

确保 `docs/plans/` 不被忽略，`topics/` 不被忽略。

**Step 3: Commit**

```bash
git add CLAUDE.md .gitignore
git commit -m "docs: update CLAUDE.md with multi-topic workflow"
```

---

### Task 3: 发帖工作流验证

**目标:** 用一个现有 topic（如华妃）走通完整流程。

**Step 1: 检查 MCP 登录状态**

调用 `check_login_status` 确认已登录。

**Step 2: 读取 topic 配置**

读取 `topics/huafei.json`，获取 name、tags、style、notes。

**Step 3: Claude 生成内容**

根据配置自动生成：
- 标题（≤20字）
- 正文（≤1000字，小红书风格）
- Tags（配置中的 tags + 额外相关 tags）

**Step 4: 调用 publish_content 发布**

使用 `images/huafei/` 下的图片绝对路径 + 生成的标题/正文/tags 调用 MCP。

**Step 5: 确认定时发送参数**

测试 `publish_content` 是否支持设置发送时间参数，记录实际可用的参数名。

---

### Task 4: 新 Topic 添加模板

**目标:** 文档化新增 topic 的标准流程，方便后续扩展。

当用户说"我要发一个关于 XXX 的帖子"时，Claude 应：

1. 确认 `images/<topic_dir>/` 下有图片
2. 创建 `topics/<topic_dir>.json` 配置
3. 根据配置生成内容
4. 调用 MCP 发布

无需额外代码，只需 Claude 按 CLAUDE.md 中的流程操作即可。

---

## 执行说明

这个计划主要是配置和文档工作，不涉及复杂代码。核心操作：

1. 创建 topic JSON 配置文件
2. 更新项目文档
3. 验证发帖流程
4. 记录定时发送的实际参数

所有发帖逻辑由 Claude Code + MCP 工具直接完成，不需要额外的 Python 脚本。
