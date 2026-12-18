<img src="assets/banner.svg" width="100%" alt="PiggyVoyager 我们的旅行相册" />

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<img align="right" width="110" hspace="20" src="assets/IMG_3968.gif" alt="封面动画" />

> 💕 属于我们两个人的旅行相册 —— 把一起去过的地方、看过的风景、留下的回忆，都装进这里。

## 📖 项目简介

<img align="right" width="150" hspace="20" src="assets/IMG_3969.gif" alt="旅行插画" />

PiggyVoyager 是一个情侣旅游相册应用，源于一个真实的痛点：出国旅行时，我们希望随时随地访问自己的照片服务，并把照片安全、长久地保存下来。因此项目部署在 Cloudflare 边缘网络，实现全球低延迟访问。

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🛠️ 技术栈

- **后端**：Python 3.12 / FastAPI
- **架构**：领域驱动设计（DDD）四层架构 + Protocol-Factory-Infrastructure 依赖注入
- **前端**：静态 HTML + 原生 JS（由 FastAPI 托管，无框架）
- **存储**：Cloudflare R2（照片二进制 + `index.json` 元数据索引）
- **部署**：Cloudflare Workers + Cloudflare Containers

<p align="center">🌸 ── ✈️ ── 🌸</p>

## ✨ 功能特性

<img align="right" width="150" hspace="20" src="assets/IMG_3980.gif" alt="功能插画" />

- 🔒 **私密访问**：完全私有，仅我们两人可访问，不对外开放
- 🌍 **全球访问**：部署在 Cloudflare 边缘网络，出国旅行也能低延迟访问
- 📦 **照片持久化存储**：照片安全、长久地保存在云端（Cloudflare R2）
- 🔍 **简单搜索**：按关键词、地点或时间快速找到想看的照片
- 🧸 **温馨可爱的前端**：温暖治愈的视觉风格

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🏗️ 架构设计

采用 DDD 四层架构，依赖由外向内单向流动：

```
接口层（api） → 应用层（service） → 领域层（domain） ← 基础设施层（infrastructure）
```

- 领域层是核心，不依赖任何上层
- 基础设施层实现领域层定义的接口（依赖倒置）
- 应用层只做编排，不包含业务逻辑

具体设计准则与检查清单见 `.claude/CLAUDE.md`。

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 📁 目录结构

```
app/
  api/              # 接口层：HTTP 路由、参数校验、认证依赖、响应封装
  service/          # 应用层：用例编排 + 工厂函数 + bootstrap 自动发现
    protocols/      # 协议定义（typing.Protocol）
  domain/           # 领域层：Photo、Album（聚合根）、SearchQuery
  infrastructure/   # 基础设施层：R2 存储、元数据仓库、Cookie 认证
static/             # 前端静态资源（HTML / JS / CSS）
tests/              # 单元测试
src/                # Cloudflare Worker 入口（代理到容器）
docs/               # 设计文档与部署手册
```

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🚀 快速开始

### 本地开发

```bash
cp .env.example .env          # 填入 R2 凭据、AUTH_PASSWORD、SESSION_SECRET_KEY
pip install -r requirements.txt
uvicorn main:app --reload
```

### 部署到 Cloudflare

完整步骤见 [docs/deploy.md](docs/deploy.md)，技术设计见 [docs/design.md](docs/design.md)。

### 质量检查

```bash
ruff check .
ruff format --check .
mypy app main.py
pytest
```

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 📝 开发规范

<img align="right" width="150" hspace="20" src="assets/IMG_3992.gif" alt="结尾插画" />

- 架构准则：见 `.claude/CLAUDE.md`
- 代码规范：见用户全局 `CLAUDE.md`（类型注解、绝对导入、字典分发等）
