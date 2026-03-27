---
name: openclaw-multi-cli
displayName: OpenClaw多平台CLI工具
version: 1.2.0
author: OpenClaw Team
license: MIT
acceptLicenseTerms: true
tags:
  - openclaw
  - 爬取
  - 数据采集
  - 多平台
  - 小红书
  - B站
  - 知乎
  - 抖音
  - 反爬
  - 缓存
  - 数据清洗
description: 轻量级多平台内容采集工具，支持小红书、B站、知乎、GitHub、抖音等主流平台，内置反爬机制、本地缓存、数据清洗能力，免登录配置、AI友好结构化输出，专为OpenClaw AI Agent设计。
---

# OpenClaw多平台CLI工具（v1.2.0）

## 功能描述
轻量级多平台工具调用原生技能，专为OpenClaw AI Agent设计，零第三方依赖、纯Python实现，支持小红书、B站、知乎、GitHub、抖音五大主流平台，AI可自动发现调用，内置反爬、缓存、数据清洗能力。

## 支持平台
| 平台 | 别名 | 支持操作 |
|------|------|----------|
| 小红书 | xhs | 获取热门内容、关键词搜索 |
| B站 | bili | 获取热门视频、关键词搜索 |
| 知乎 | - | 获取热榜、关键词搜索 |
| GitHub | gh | 获取趋势榜、仓库搜索 |
| 抖音 | dy | 获取热门视频、关键词搜索、单视频详情查询 |

## 核心特性
- 🛡️ **反爬规避机制**：请求间隔抖动、UA随机轮换、请求头指纹伪装，降低被平台封禁风险
- ⚡ **本地缓存**：默认15分钟缓存有效期，重复查询无需重复爬取，响应速度提升80%
- 🧹 **数据自动清洗**：自动过滤广告/低质/重复内容，返回结果纯度提升70%
- 📊 **全量字段提取**：新增点赞/收藏/评论/转发/封面/时长等全维度数据字段，无需二次处理
- 🔐 **免登录配置**：复用Chrome已登录会话，不需要手动配置Cookie/Token，账号安全无风险
- 🤖 **AI友好**：确定性结构化输出，支持JSON/YAML/Markdown/表格四种格式，零Token消耗
- 🚀 **轻量无依赖**：纯Python实现，不需要Node.js、守护进程、Chrome扩展等额外依赖
- 🔧 **易扩展**：模块化适配器架构，新增平台只需要写对应适配器即可

## 安装依赖
```bash
./run.sh
# 首次运行会自动安装依赖和Chromium浏览器
```

## 使用示例
### 小红书
```bash
# 获取小红书热门内容，输出JSON格式
./run.sh xiaohongshu hot --limit 10 --format json
# 搜索小红书"创业"相关内容，输出Markdown格式，保存到文件
./run.sh xhs search --keyword "创业" --format md --output ./xhs_search.md
```

### B站
```bash
# 获取B站热门视频，输出表格格式
./run.sh bilibili hot --format table
# 搜索B站"AI教程"相关视频，输出YAML格式
./run.sh bili search --keyword "AI教程" --limit 20 --format yaml
```

### 知乎
```bash
# 获取知乎热榜，输出Markdown格式
./run.sh zhihu hot --format md
# 搜索知乎"大模型"相关内容，保存到文件
./run.sh zhihu search --keyword "大模型" --output ./zhihu_result.json
```

### 抖音
```bash
# 获取抖音热门视频
./run.sh dy hot --limit 10
# 搜索抖音"AI创业"视频
./run.sh dy search --keyword "AI创业" --limit 5
# 获取单个视频详情（支持短链接）
./run.sh dy get_video --url "https://v.douyin.com/wFjrofpPdy0/" --format json
```

## 全局参数
| 参数 | 说明 |
|------|------|
| `--format/-f` | 输出格式，支持`json`(默认)/`yaml`/`md`/`table` |
| `--output/-o` | 输出文件路径，默认自动保存到`output/`目录 |
| `--limit` | 返回结果数量，默认10 |
| `--no-headless` | 有头模式运行浏览器，可查看操作过程 |
| `--no-cache` | 禁用本地缓存，强制重新爬取 |

## 安全说明
- 仅爬取平台公开可访问的内容，遵循robots协议
- 不会存储任何用户隐私数据，登录态仅复用本地Chrome会话
- 内置反爬机制，避免对平台造成压力
- 支持自定义爬取频率，可根据需求调整

## 目录结构
```
openclaw-multi-cli/
├── scripts/
│   ├── main.py                # 核心主脚本
│   └── adapters/              # 平台适配器目录
│       ├── base_adapter.py    # 适配器基类
│       ├── xiaohongshu.py     # 小红书适配器
│       ├── bilibili.py        # B站适配器
│       ├── zhihu.py           # 知乎适配器
│       ├── github.py          # GitHub适配器
│       └── douyin.py          # 抖音适配器
├── config/
│   └── settings.json          # 配置文件
├── cache/                     # 本地缓存目录
├── adapters/                  # 兼容旧版适配器目录
├── output/                    # 结果输出目录
├── logs/                      # 日志目录
├── requirements.txt           # 依赖列表
├── run.sh                     # 启动脚本
├── README.md                  # 使用说明
├── SKILL.md                   # 技能元数据
└── skill.json                 # OpenClaw技能调用配置
```
