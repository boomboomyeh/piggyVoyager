<img src="assets/banner.svg" width="100%" alt="PiggyVoyager 我们的旅行相册" />

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<img align="right" width="110" hspace="20" src="assets/IMG_3968.gif" alt="封面动画" />

> 💕 属于我们两个人的旅行相册 —— 把一起去过的地方、看过的风景、留下的回忆，都装进这里。

## 📖 项目简介

<img align="right" width="150" hspace="20" src="assets/IMG_3969.gif" alt="旅行插画" />

PiggyVoyager 是一个情侣旅游相册应用，源于一个真实的痛点：出国旅行时，我们希望随时随地访问自己的照片服务，并把照片安全、长久地保存下来。因此项目部署在 Cloudflare 边缘网络，实现全球低延迟访问。

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🛠️ 技术栈

- **后端**：Python 3.12 / FastAPI（托管静态前端与 `/api/*`）
- **架构**：DDD 四层架构 + Protocol + Composition Root 依赖注入
- **前端**：静态 HTML + 原生 JS（无框架 / 无构建链）
- **存储**：Cloudflare R2（照片二进制 + `index.json` 元数据索引）
- **图片处理**：Pillow + rawpy（佳能 CR2）+ pillow-heif（HEIC），异步生成缩略图/浏览图两级 WebP 与 CR2 标准 JPEG
- **地理位置**：Pillow/pillow-heif 自动读取照片 EXIF GPS；Google Maps JavaScript API 地图选点 + 服务端 Google Geocoding API 地址搜索/逆地理编码，不可用时降级为手动输入
- **传输**：R2 Presigned URL 直连（后端只签名，图片/上传/下载不经过容器），浏览器端生成 ZIP
- **部署**：Cloudflare Workers + Cloudflare Containers（production / test 双环境，自定义域名）

<p align="center">🌸 ── ✈️ ── 🌸</p>

## ✨ 功能特性

<img align="right" width="150" hspace="20" src="assets/IMG_3980.gif" alt="功能插画" />

- 🔒 **私密访问**：共享口令 + 签名 Cookie，完全私有
- 🛡️ **双因素验证与安全加固**：共享口令 + TOTP Authenticator 动态验证码；登录失败限流；关闭 API 文档、Worker 路径白名单边缘拦截、安全响应头与 API no-store
- 🌍 **全球访问**：部署在 Cloudflare 边缘网络，出国旅行也能低延迟访问
- 📦 **照片持久化存储**：照片保存在 Cloudflare R2，前端通过鉴权接口获取 presigned URL 直连读取
- 🖼️ **多格式上传与自动转换**：支持 `jpg/jpeg/png/webp/cr2/heic/heif`（含 HEIC MIME，单文件 ≤ 50MB）；上传面板展示已选摘要、碎碎念/心情、总体字节进度条与单文件上传/保存状态；前端只加载 WebP（网格缩略图 + 点击灯箱浏览图），CR2 额外转换为全尺寸 JPEG；旧照片无 WebP 时显示占位
- ☑️ **批量上传 / 整理 / 下载**：多选自动分批直传 R2；整理模式支持批量编辑碎碎念、心情、地点与删除（多选字段默认不修改，可清空或统一设置）；下载弹窗中选择原图 / WebP 浏览图 / 标准 JPEG（支持多选与回退说明），由浏览器生成 ZIP
- 🗺️ **旅行足迹首页**：按地点聚合照片，展示地点封面、照片数量与时间范围，点击地点即可查看该地照片流；未标记地点单独归档
- 🧭 **足迹总览**：默认进入总览（`足迹总览 | 卡片` 切换），展示地点/照片/时间跨度统计与全部足迹列表；未选足迹时默认「全部回忆」按时间从早到晚顺序回放全部照片，选中足迹后回放该地点照片并可一键查看；地图随比例尺聚合/拆分地点与缩放图钉尺寸，明信片风格照片图钉
- 🔍 **搜索与整理**：关键词搜索同时匹配地点、碎碎念、心情与文件名（后端接口还支持 `location` / `unplaced` / `start` / `end` / `format` / `favorite` 查询）
- 📍 **地理信息**：上传后自动读取 iPhone/JPEG/HEIC EXIF GPS 并静默回填坐标与地点；上传后可单张或批量通过地图弹窗编辑地点（地图点选/拖拽、地址搜索、手动文本/经纬度降级、清除地点）
- 🧸 **圆润清新的前端**：从 `assets` 插画提取的雾青/奶油蓝/草地绿/奶油黄/腮红粉/蜜桃珊瑚色系；中文使用自托管站酷快乐体，数字/英文使用 Nunito，圆润可爱且层级清晰；登录页与顶栏使用情侣插画品牌图标；登录成功后展示收藏优先的明信片欢迎页，图片加载完成后点击「进入我们的相册」进入
- ✏️ **信息编辑与收藏**：单选照片可编辑碎碎念、心情与地点；多选支持批量编辑碎碎念/心情/地点（三态：不修改/清空/设置）与批量收藏/取消收藏；心情提供 23 个预设表情 + 自定义（4×6 单选网格）；卡片与灯箱可单张收藏；开屏、地点封面、图钉与单地点回放优先展示收藏照片
- 🙈 **隐藏照片**：默认列表、足迹统计/封面、开屏与总览回放排除隐藏照片；足迹卡片提供「隐藏照片 / 返回正常照片」入口，卡片、灯箱与多选工具栏支持单张/批量隐藏与取消隐藏，隐藏不删除原图与元数据
- 🗺️ **地点搜索联动**：编辑地点时输入地址自动防抖搜索，显示候选列表；点击候选回填地点文本、经纬度并移动地图和 marker
- 🐻 **桌面宠物**：登录后桌面端显示一只自由漫游的「一二布布」桌宠，支持点击台词/表情动作、拖拽换位置，空闲 5 秒自动切换 GIF 并短暂显示台词/爱心且保持到下一轮切换；窄屏与触屏自动隐藏，减少动态效果时停止漫游与自动互动
- 📁 **静态资源**：前端位于 `static/`，开屏与桌宠 GIF 等角色资源位于 `static/mascots/`
- 📱 **主屏幕 Web App**：支持 iPhone Safari 添加到主屏幕，以独立 standalone 窗口打开，配备应用图标与主题色
- ⬆️ **回到顶部**：页面滚动超过阈值显示悬浮按钮，点击平滑回顶（减少动态效果时直接跳转）；桌面端避开桌宠、移动端适配安全区与整理选择栏

**规划中（Issue #39，合并 #32 / #35 / #39）**：

- 「足迹总览」只负责地图、全部足迹和右侧明信片浏览；新增「足迹卡片」页签负责选择全部回忆/地点并查看、编辑照片，两个页签共享选中目标
- 照片列表分页（默认 10 张，可选 20 / 50 张，显示页码）；欢迎开屏明信片独立小请求；足迹总览首批 5 张懒加载与预取
- 后端 presigned URL 单例 S3 客户端 + 内存 LRU 缓存 + 浏览器 `ResponseCacheControl` 缓存
- 本阶段隐藏顶部搜索入口，搜索体验专题见 Issue #41；详细设计见 [docs/design.md](docs/design.md) 第 13 节

> 访问地址：生产 https://piggyvoyager.app ｜ 测试 https://test.piggyvoyager.app

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🏗️ 架构设计

采用 DDD 四层架构，依赖由外向内单向流动：

```
接口层（api） → 应用层（service） → 领域层（domain） ← 基础设施层（infrastructure）
```

- 领域层是核心（`Photo`、`Album`、`SearchQuery`、`GeoPoint`），不依赖任何上层
- 基础设施能力协议定义在 `app/service/protocols/`，由 Service 消费
- 基础设施层以结构子类型实现协议（R2 存储/仓库、Cookie 认证、Pillow EXIF 提取、Google Geocoding）
- 组合根 `app/bootstrap.py` 负责创建实现、加载索引并注入 `app.state`
- 应用层只做用例编排，不包含业务逻辑

完整设计见 [docs/design.md](docs/design.md)，架构与协作准则见 `.claude/CLAUDE.md`。

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 📁 目录结构

```
app/
  bootstrap.py        # 组合根：创建并注入基础设施与服务
  config.py           # Settings（Pydantic BaseSettings）
  api/                # 接口层：路由、认证依赖、错误处理（含 /api/config 与 /api/geo/*）
  service/            # 应用层：用例编排 + protocols/ 能力协议（含地理服务）
  domain/             # 领域层：Photo、Album（聚合根）、SearchQuery、GeoPoint
  infrastructure/     # 基础设施层：R2、Cookie 认证、Pillow EXIF、Google Geocoding
static/               # 前端静态资源（HTML / JS / CSS，zip.js 浏览器端 ZIP 生成）
src/                  # Cloudflare Worker 入口（代理到 Container）
tests/                # 单元测试
docs/
  design.md           # 技术设计（架构、数据模型、API、配置）
  deploy.md           # 部署、CI/CD 与运维手册
  development-plan.md # 开发计划、进度与待办
.github/              # CI/CD 工作流与 CODEOWNERS
main.py               # FastAPI 入口
wrangler.jsonc        # Cloudflare Workers/Containers 双环境配置
Dockerfile            # 容器镜像定义
assets/               # README 插图等资源
```

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 🚀 快速开始

### 本地开发

```bash
cp .env.example .env          # 填入 R2 凭据、AUTH_PASSWORD、SESSION_SECRET_KEY 等
pip install -r requirements.txt -r requirements-dev.txt
uvicorn main:app --reload
```

`requirements.txt` 为运行时依赖，`requirements-dev.txt` 为测试与静态检查工具。

### 部署与分支

- 完整部署步骤见 [docs/deploy.md](docs/deploy.md)
- 长期分支：`develop` → 测试环境（push 自动部署）；`main` → 生产环境（push 自动部署）
- 日常开发：从 `develop` 拉 feature 分支 → PR 到 `develop`（rebase 合并）→ 验证后 PR `develop` → `main`（merge commit）

### 质量检查

```bash
ruff check .
ruff format --check .
mypy app main.py
pytest
npx tsc --noEmit
node --check static/app.js
node --check static/zip.js
```

<p align="center">🌸 ── ✈️ ── 🌸</p>

## 📝 开发规范与进度

<img align="right" width="150" hspace="20" src="assets/IMG_3992.gif" alt="结尾插画" />

- 架构与协作准则：见 `.claude/CLAUDE.md`
- 代码规范：见用户全局 `CLAUDE.md`（类型注解、绝对导入、字典分发等）
- 开发进度与待办：见 [docs/development-plan.md](docs/development-plan.md)（M1–M21 已完成并发布生产；容器环境变量同步修复见 PR #25–#28；生产已导入 1207 张历史 CR2；M23 / Issue #39、M24 / Issue #37 已完成并验证；M11 / Issue #8 阶段 1 上传进度已完成并验证；M25 / Issue #36 统一批量编辑与 M26 / Issue #38 隐藏照片已完成并验证，相关 Issue 已关闭；当前开放 Issue #8、#24、#41、#46）
