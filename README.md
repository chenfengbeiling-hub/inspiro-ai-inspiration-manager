# ✨ Inspiro — AI 灵感管理与选题推荐系统

> **English intro**: Inspiro is a lightweight self-hosted inspiration manager for content creators. Capture ideas anytime, and a built-in multilingual AI engine auto-classifies them (10 categories, bilingual Chinese/English), clusters accumulated ideas into content topic suggestions with a 0–100 recommendation score, and a background scheduler auto-pushes new topics via browser notifications. Pure Python + Flask + SQLite, zero external AI APIs required.

> 随时记录灵感 · AI 自动分类 · 智能选题推荐 · 自动推送建议

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/chenfengbeiling-hub/inspiro-ai-inspiration-manager/pulls)

Inspiro 是一个轻量级的个人灵感管理工具，专为内容创作者设计。它帮助你：

- 📝 **随时记录灵感** — 快速捕捉每一个想法，支持中英文
- 🤖 **AI 自动分类** — 基于词典 + 频率分析的多语言文本分类引擎，自动打标签
- 🎯 **智能选题推荐** — 分析灵感积累，自动生成内容创作选题
- 🔔 **自动推送** — 后台调度器定期推送新选题建议，支持浏览器通知

## 🚀 快速开始

### 环境要求

- Python 3.8+

### 安装与运行

```bash
# 1. 克隆项目
git clone https://github.com/chenfengbeiling-hub/inspiro-ai-inspiration-manager.git
cd inspiro-ai-inspiration-manager

# 2. 创建虚拟环境（可选但推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 3. 安装依赖（仅需 Flask！）
pip install -r requirements.txt

# 4. 启动应用
python app.py
```

打开浏览器访问 **http://localhost:5000** 即可使用。

> 💡 端口被占用时可用环境变量指定：`PORT=8080 python app.py`（Windows PowerShell：`$env:PORT=8080; python app.py`）

## ✨ 功能特性

### 📝 灵感记录
- 极简输入界面，Ctrl+Enter 快速保存
- 支持标题 + 正文，最长 5000 字
- 记录后即时显示 AI 分类结果

### 🤖 AI 自动分类
纯 Python 实现的多语言文本分类引擎（无需外部 NLP 库）：

| 分类 | 关键词示例 |
|------|-----------|
| 🚀 科技创新 | AI、编程、大模型、算法、cloud... |
| 💼 商业创业 | 创业、营销、增长、融资、市场... |
| 🌱 生活感悟 | 成长、幸福、心态、选择、人生... |
| 📚 学习教育 | 读书、方法、认知、笔记、英语... |
| 💪 健康运动 | 健身、跑步、睡眠、饮食、冥想... |
| 🌍 旅行探索 | 旅行、攻略、徒步、风景、民宿... |
| 🍜 美食烹饪 | 烹饪、食谱、咖啡、烘焙、探店... |
| 💰 金融理财 | 投资、基金、定投、复利、财务自由... |
| 🎨 创意设计 | 设计、美学、配色、插画、摄影... |
| 🎯 职场发展 | 面试、晋升、跳槽、沟通、副业... |

分类引擎特点：
- **中英双语**关键词匹配（子串匹配 + 词边界匹配）
- **否定处理**与**强度修饰**
- **置信度评分**与**多标签**输出
- 自动提取 3-6 个标签

### 🎯 选题推荐
- 分析灵感密度、时效性、关键词多样性
- 10 个分类 × 6+ 模板，组合生成选题标题
- 推荐指数评分（0-100）
- 选题工作流：新推荐 → 采纳 → 已使用 / 忽略

### 🔔 自动推送
- 后台线程每 N 小时自动生成选题（可配置 1-24 小时）
- 浏览器桌面通知（Web Notification API）
- 仪表盘红点提醒 + 弹窗查看

## 📖 API 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/inspirations` | 获取灵感列表（支持筛选/搜索/分页） |
| `POST` | `/api/inspirations` | 新增灵感（自动分类） |
| `PUT` | `/api/inspirations/:id` | 更新灵感 |
| `DELETE` | `/api/inspirations/:id` | 删除灵感 |
| `GET` | `/api/topics` | 获取选题列表 |
| `POST` | `/api/topics/generate` | 手动触发生成选题 |
| `PUT` | `/api/topics/:id/status` | 更新选题状态 |
| `DELETE` | `/api/topics/:id` | 删除选题 |
| `GET` | `/api/stats` | 获取统计信息 |
| `GET`/`PUT` | `/api/settings` | 读取/更新设置 |
| `POST` | `/api/scheduler/trigger` | 手动触发推送 |
| `GET` | `/api/health` | 健康检查 |

### 使用示例

```bash
# 记录一条灵感
curl -X POST http://localhost:5000/api/inspirations \
  -H "Content-Type: application/json" \
  -d '{"content": "想写一篇关于大模型微调的入门教程"}'

# 响应示例
{
  "message": "灵感已记录",
  "classification": {
    "category": "科技创新",
    "confidence": 0.85,
    "tags": ["大模型", "教程"]
  }
}
```

## 🏗️ 项目结构

```
inspiro/
├── app.py               # Flask 应用与路由
├── models.py            # SQLite 数据层（无 ORM）
├── classifier.py        # AI 自动分类引擎
├── topic_generator.py   # 选题生成器
├── scheduler.py         # 后台自动推送调度器
├── templates/
│   └── index.html       # 单页应用
├── static/
│   ├── css/style.css    # 样式（支持暗黑模式）
│   └── js/main.js       # 前端逻辑
├── data/                # SQLite 数据库存储
├── requirements.txt     # 依赖（仅 Flask）
├── LICENSE
└── README.md
```

## 🛠️ 技术栈

- **后端**: Python + Flask + SQLite
- **前端**: 原生 HTML/CSS/JS（无框架依赖）
- **AI 引擎**: 纯 Python 实现的词典 + 统计分类器
- **调度**: Python threading 后台线程

## 📄 许可证

[MIT License](LICENSE)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

<div align="center">

**Inspiro — 让每一个灵感都被看见** ✨

</div>
