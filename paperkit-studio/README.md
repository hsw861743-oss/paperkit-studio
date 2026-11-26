# PaperKit Studio (`v3.5 Hybrid` & `v2.9 Pro`)

**Code-driven Hand-Torn Paper-Craft Documentary Video Engine & AI Agent Skill**
**纯代码驱动的手撕立体剪纸纪录片视频引擎 × 通用 AI Agent 技能包（Skill）**

[![License: MIT](https://img.shields.io/badge/License-MIT-gold.svg)](./LICENSE)
[![Output: 1080p 30fps](https://img.shields.io/badge/Output-1920x1080%20%40%2030fps-crimson.svg)]()
[![Cross-Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-222222.svg)]()

---

## ✨ 成片视觉预览 | Visual Showcase

| PaperKit v3.5 Hybrid（定制立体纸雕 + 2.5D 视差） | 热点金融旗舰正片（4 真实精抠人物 + 8 独立实景版画） |
| :---: | :---: |
| ![Gold Rollercoaster Cover](./docs/showcase/cover_gold_v35_16x9.jpg) | ![Nvidia Reversal Cover](./docs/showcase/cover_nvidia_16x9.jpg) |

| 金融奇案史诗风格（v2.9 Pro 节拍同步） | 16 幕零复用全片预览网格 |
| :---: | :---: |
| ![1955 Onion King Cover](./docs/showcase/cover_onion_16x9.jpg) | ![16-Scene Grid](./docs/showcase/preview_grid_16.jpg) |

---

## 🎯 核心特性 | Key Features

- **电影级手撕纸雕视觉美学**：4 层炭黑皱纸底纹 + 厚斜边暖米白 / 芥末黄 / 暗红手撕纸边 + 3 平面 GPU 光学散景景深（Rack Focus 拉焦）+ 自适应 4x 快门运动模糊。
- **说一句、动一句（Zero Static Dead Air）**：[build_audio.py](./scripts/build_audio.py) 自动将每一幕拆分为 3–4 个短分句节拍，导出精确时间戳 `beats[]` 注入场景，配合 `PKP.evalBeatCam` 节拍运镜、手撕丝带箭头（`drawTornRibbonArrow`）、精准指向标注（`drawLogicCallout`）与实时滚动数据牌，彻底告别“旁白在讲、画面不动”。
- **PaperKit v3.5 Hybrid 立体纸雕混排**：支持把 AI 生成的 3D 微缩纸雕自动剥离炭黑底色并提取 **2.5D 明黄前景视差层**，配合 10fps 定格微沸腾（Stop-Motion Boil）无缝融入炭黑舞台。
- **一键真实素材管线**：[asset_toolkit.py](./scripts/asset_toolkit.py) 内置 Wikimedia 原图抓取、MediaPipe 神经网络人像精抠（银盐手撕立牌）、高反差版画烘焙与复古英文金融旧报生成器。
- **零杂音古典室内乐混音**：[classical_audio.py](./scripts/classical_audio.py) 纯算法合成巴洛克 D 小调 / 沙龙 C 小调室内弦乐 + 音乐会三角钢琴 + **柔和棉纸摩擦声（沙沙声）**，无版权风险、无刺耳爆音。
- **4 路并发渲染 + 双比例无水印封面**：[render_engine.py](./scripts/render_engine.py) 自动调度多路无头 Chrome 直推 FFmpeg 压制 `1080p 30fps` 成片，并同步导出 **16:9 (`1920×1080`)** 与 **4:3 (`1600×1200`)** 双封面。

---

## 🤖 作为 AI Agent Skill 使用 | Use as an AI Agent Skill

本仓库根目录自带符合规范的 [`SKILL.md`](./SKILL.md)，可无缝接入 **Antigravity / Claude Code / Cursor / Codex** 等支持 Skill 的 AI 编程助手：

### 方式 A：装进 Antigravity（推荐）
将整个 `paperkit-studio` 文件夹复制到以下任一位置：
- **全局生效（所有新对话自动识别）**：`~/.gemini/config/skills/paperkit-studio/`
- **单项目生效**：`<你的项目>/.agents/skills/paperkit-studio/`

之后只需在新对话里对 AI 说：
> “用 `paperkit-studio` 帮我制作一期关于《XXX 金融/历史事件》的 16 幕剪纸科普视频，附带 16:9 和 4:3 双封面。”

AI 会自动读取 [`SKILL.md`](./SKILL.md) 和 [`references/paperkit-api.md`](./references/paperkit-api.md)，完整跑完 **事实核查 → 48 节拍配音 → 抓图抠图 → 16 幕场景编排 → 预览图核验 → 4 路并发出片 → 音画同步抽检**！

### 方式 B：装进 Claude Code / Cursor / 其他 Agent
直接克隆仓库，把整个目录放入 `.claude/skills/paperkit-studio/`（或让 Agent 先读取 `SKILL.md` 即可）。

---

## 🚀 环境安装与快速上手 | Quickstart

### 1. 系统前提
- **Python 3.10+**
- **Google Chrome**（或 Chromium / Edge，可通过环境变量 `CHROME_PATH` 自定义路径）
- **FFmpeg & FFprobe**（已加入系统 `PATH`）

### 2. 安装 Python 依赖
```bash
pip install -r requirements.txt
```

### 3. 四条命令跑通一集视频
```bash
# 1) 生成 48 节拍配音 + 古典室内乐混音
python scripts/build_audio.py --project ./my-episode --script ./my-episode/script.json

# 2) 自动抓取人物/地标并精抠、烘焙版画与旧报
python scripts/asset_toolkit.py --project ./my-episode --manifest ./my-episode/assets_manifest.json

# 3) 渲染 16 幕高潮预览图 + 16:9 / 4:3 无水印双封面
python scripts/render_engine.py preview --project ./my-episode --cover-prefix my_episode

# 4) 4 路并发渲染完整 1080p 30fps 成片 + 自动 ffprobe 抽检
python scripts/render_engine.py full --project ./my-episode --out-name my_episode_1080p30.mp4 --workers 4
python scripts/render_engine.py verify --project ./my-episode --out-name my_episode_1080p30.mp4
```

---

## 📁 目录结构 | Repository Layout

```text
paperkit-studio/
├── SKILL.md                    # 给 AI Agent 看的标准导演 SOP（Skill 入口）
├── README.md                   # 项目说明与效果展示
├── requirements.txt            # Python 依赖清单
├── LICENSE                     # MIT 开源协议
├── engine/
│   ├── paperkit_v35hybrid.js   # 最新主力引擎（含 2.5D 纸雕抠图、撕纸丝带、指向标注）
│   └── paperkit_v29pro.js      # 经典稳定版引擎（节拍同步 + 3 平面景深）
├── scripts/
│   ├── common.py               # Windows / macOS / Linux 跨平台 Chrome/字体/FFmpeg 探测
│   ├── classical_audio.py      # 古典室内乐 + 柔和纸面摩擦声合成器
│   ├── build_audio.py          # Edge-TTS 分句节拍对齐 CLI
│   ├── asset_toolkit.py        # 抓图、MediaPipe 精抠、版画、旧报与 2.5D 纸雕抠图 CLI
│   └── render_engine.py        # 4 路并发渲染、双封面导出与 ffprobe 抽检 CLI
├── templates/                  # 开箱即用的舞台、封面、脚本与场景模板
├── references/
│   └── paperkit-api.md         # PaperKit JS API 速查手册
└── docs/showcase/              # 轻量展示预览图
```

---

## 📄 开源协议 | License

本项目基于 [MIT License](./LICENSE) 开源，欢迎自由二次开发、制作原创科普视频或扩展专属剪纸道具库！
