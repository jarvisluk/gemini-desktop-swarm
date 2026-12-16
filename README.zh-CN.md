# Gemini Desktop Swarm (`swarm`)

[English](./README.md) | **简体中文**

将 Google Antigravity 原生 `/swarm` 的多 Agent 协作体验完整移植到 **Gemini Desktop 与 Gemini 网页端**（`gemini.google.com` / macOS / Mobile Tasks），支持 5–12+ 高并发原生子代理（Subagents）、文件持久化 `#seq` 共享消息板、独立 Verifier 交叉验收，以及在 **Canvas** 侧栏渲染的中英文双语交互式 Swarm 看板。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/board-graph-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/board-zh-feed.png">
    <img src="docs/assets/board-zh-feed.png" alt="Gemini Desktop Swarm 双语交互式看板" width="100%">
  </picture>
</p>

<details>
<summary>更多预览：英文概览视图 &amp; 暗色模式关系图回放（顶栏支持 EN / 中文一键切换）</summary>
<p align="center">
  <img src="docs/assets/board-overview-light.png" alt="Swarm Board 英文概览视图" width="49%">
  <img src="docs/assets/board-graph-dark.png" alt="Swarm Board 暗色关系图回放" width="49%">
</p>
</details>

## 为什么做这个项目

Antigravity 内置的 `/swarm` 插件强依赖引擎专属工具（`swarm`、`post_message`、`read_board`、`swarm_wait`）和本地 Node.js Sidecar 进程（`swarm_board`），无法直接安装到 Gemini Desktop。

**`swarm`** 将这套完整的多 Agent 调度方法论映射到 Gemini Desktop 原生能力上——**零外部依赖、无需 Sidecar、零轮询开销**：

| Antigravity `/swarm` 原生能力 | `swarm` 在 Gemini Desktop 的实现 |
| --- | --- |
| `swarm add` 并发派生命名 Worker | 原生并发 **Subagents**，按职能命名（`parser`、`verifier`、`researcher`）并通过 `send_message` 复用与纠偏 |
| `post_message` / `read_board` / `#seq` | `scripts/swarm_board.py` 维护持久化 `state.json` + `board.jsonl`（递增 `#seq`、频道与状态标签） |
| `swarm_wait` 零 Token 休眠 | 事件驱动子代理唤醒（零轮询），按批次统一回收并更新看板 |
| Sidecar `swarm_board` 实时看板 | `scripts/render_board.py` 生成单文件离线 HTML 看板并在 **Canvas** 展示，1:1 复刻 Antigravity 原版单色 Hub 风格（`Overview` / `Board` / `Members` / `Graph` 时间轴回放 / `Raw` 检查器） |
| `native_swarm_sizing` / `coordination` | 内置高并发分级（`Solo` / `Focused 2-3+1` / `Standard 5-8 + 1-2 Verifiers` / `Large 8-12+ + 2-3 Verifiers`），默认 Wave-1 宽扇出并避免阻塞式前置 scout |
| `workspace:"share"` 文件隔离 | Connected Folders 严格文件所有权边界 + Git 仓库 `git worktree` 并行开发与主控合并 |
| `swarm_narrator` / `swarm_monitor` | 零额外 Token 消耗的确定性脚本 + 上下文压缩与停滞恢复协议 |

## 项目结构

```text
gemini-desktop-swarm/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── scripts/
│   └── package_skill.sh                # 一键打包 skills/swarm 为 dist/swarm.zip
└── skills/
    └── swarm/                          # 可直接导入或上传的完整 Skill 目录
        ├── SKILL.md                    # 核心协调器指令与 Gemini Desktop 路由规则
        ├── references/
        │   ├── worker-briefs.md        # 5 类角色标准冷启动 Brief 模板
        │   └── board-protocol.md       # 消息板数据结构、#seq 引用与压缩/停滞恢复协议
        └── scripts/
            ├── swarm_board.py          # 持久化 Board & Roster CLI
            └── render_board.py         # 复刻原版样式的 Canvas 交互式 HTML 看板生成器
```

## 安装方法

### 方式 1：打包后在 Gemini Desktop 上传（推荐）

1. 生成 Skill 安装包：

   ```bash
   ./scripts/package_skill.sh
   ```

2. 打开 Gemini Desktop 左侧栏 **Customize → Skills → Create → Upload**。
3. 上传生成的 `dist/swarm.zip`（或直接上传 `skills/swarm/` 目录）。

### 方式 2：在对话中直接保存

直接在 Gemini Desktop 对话中让 Gemini 将 `skills/swarm/` 保存为个人 Skill，之后即可用 `/swarm` 随时触发。

## 使用示例

- **多模块并行开发与验收**
  > `/swarm 并行重构鉴权中间件、API 路由和集成测试，安排一个独立 verifier 审核 diff 和测试输出后再汇总。`
- **多路并行调研与事实核查**
  > `/swarm 并行调研三个主流 Go QUIC 库的性能、生态和 TLS 1.3 支持情况，配一个 verifier 核对所有数据并展示 Swarm 看板。`
- **多方案并行赛马（Horse-Racing）**
  > `/swarm 同时派 3 个 builder 做三套不同风格的仪表盘原型（极简杂志风、高密度数据风、移动优先风），对比优劣后输出推荐方案。`

## Canvas 交互式看板

`scripts/render_board.py` 生成零外部 CDN 依赖的单文件 HTML，自动适配系统浅色/深色主题：

- **Overview**：Goal 卡片、`Needs attention` 告警分支、Workstreams 实时列表与可展开进度环。
- **Board**：原版安静对话流布局，支持 `#seq` 引用标签、`#channel` 频道条、关键词搜索以及按发送者/标签/成员筛选。
- **Members**：成员状态点（`working` / `waiting` / `blocked` / `done` / `retired`）、角色、负责路径与最新 `#seq`。
- **Graph**：交互式 SVG 协作图，带时间轴进度条、播放/暂停与倍速（`0.5×`–`4×`）回放、`Expand @all` 开关。
- **Raw**：内置 `state.json` / `board.jsonl` 查看器与一键复制。

## 本地验证

```bash
TMP_SWARM=$(mktemp -d)
python3 skills/swarm/scripts/swarm_board.py init \
  --dir "$TMP_SWARM" --title "Demo Swarm" --goal "Verify board CLI and Canvas renderer" \
  --channel backend --channel qa

python3 skills/swarm/scripts/swarm_board.py add-member \
  --dir "$TMP_SWARM" --name parser --role "Parser Author" --channel backend \
  --owns src/parser.py --workstream ws-parser --brief "Implement parser slice and pass unit tests."

python3 skills/swarm/scripts/swarm_board.py post \
  --dir "$TMP_SWARM" --from parser --to coordinator --channel backend --tag done \
  --workstream ws-parser --ws-state done --text "Implemented parser; 12/12 tests passed."

python3 skills/swarm/scripts/render_board.py \
  --dir "$TMP_SWARM" --out "$TMP_SWARM/swarm_board.html"

open "$TMP_SWARM/swarm_board.html"
```

## 相关项目

- **[Pebble Bot](https://github.com/jarvisluk/Pebble-Bot)**（[项目主页](https://jarvisluk.github.io/Pebble-Bot/)）— 本地优先的分布式多 Agent 编排器，通过纯 Go QUIC Mesh 与原生 macOS / iOS / Android / Web 客户端，零重复计费复用已有的 Claude Code、Codex、OpenCode、Antigravity 等 10 款 AI 编程工具订阅。

## 开源协议

[MIT](./LICENSE)
