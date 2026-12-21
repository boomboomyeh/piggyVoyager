# PiggyVoyager 技术设计文档

> 本文档只描述项目设计与架构。开发进度、任务清单与已知待办见 `docs/development-plan.md`；
> 部署与运维步骤见 `docs/deploy.md`；架构与协作准则是 `.claude/CLAUDE.md`。

---

## 1. 目标与范围

PiggyVoyager 是仅两人使用的私密情侣旅游相册：

- 全球低延迟访问 → 部署在 Cloudflare 边缘网络
- 照片持久化存储 → Cloudflare R2
- 私密登录、上传照片、浏览照片、按关键词搜索
- 温馨可爱的静态前端

**MVP 范围**：共享口令登录、上传照片、浏览列表（每页 100 张，支持上一页/下一页）、查看原图、关键词搜索。
后端查询接口预留 `location` / `start` / `end` 过滤参数，但当前前端界面只提供关键词搜索；时间字段上传与地点/时间筛选 UI 留待后续迭代。

**M9 相册功能优化范围**：
- 上传限制：仅允许 `jpg/jpeg/png/webp/cr2/heif(heic)`，单文件最大 50MB，后端按文件头魔数校验
- 异步格式转换：保留原图；异步生成缩略图/浏览图两级 WebP 预览；CR2 额外生成全尺寸 JPEG 标准图
- 批量上传（前端多选 + 自动分批）、单个/批量删除、批量下载 ZIP
- 元数据仍存 R2 `index.json`，不引入 D1（见第 6 节）

**M10 前端体验与传输链路优化**：
- 前端展示只加载 WebP：网格使用缩略图（`thumb_url`，长边 ≤480），点击放大加载浏览图（`display_url`，长边 ≤2048）；旧照片不回填 WebP，无 WebP 时显示占位不加载原图
- 上传/下载直连 R2：后端只负责鉴权与签名（presigned PUT/GET URL），文件字节不经过 Container
- 前端整理模式支持批量编辑地点/删除/下载；下载弹窗承载多格式勾选（原图 / WebP 预览 / 标准 JPEG，默认原图），每张照片按所选格式各出一份（同图同 key 去重、无对应版本回退原图），前端基于 presigned GET 抓取后在浏览器生成 ZIP
- 列表支持按原始格式筛选（`format` 参数，基于 `Photo.source_format`）

**M14 前端叙事、移动端与 PWA**：
- 首页以「我们的旅行足迹」地点聚合为主叙事，点击地点查看该地照片流；未标记地点单独归档
- 照片区默认只展示缩略图与地点/日期/备注层级；点击「整理照片」进入整理模式后才显示勾选与批量操作
- 下载格式仅在下载弹窗中选择；上传面板展示已选摘要、批次进度与错误反馈，支持 HEIC/HEIF MIME
- 手机端地点弹窗为底部抽屉 + 固定操作栏，适配 iOS Safe Area；全局 toast 反馈上传/删除/下载/地点保存结果
- 支持 iPhone 添加到主屏幕以 standalone 方式打开：manifest、apple-touch-icon、`viewport-fit=cover`、theme-color；Worker 白名单放行 `/manifest.webmanifest`、`/icons/`、`/fonts/`、`/mascots/` 与 `/moods/`

**M15 / M16 足迹总览与清新视觉**：
- 地点仍按规范化后的地点文本精确聚合（非文本相似度、非坐标聚类）；坐标用于组内平均定位
- 「我们的旅行足迹」切换顺序为 `足迹总览 | 卡片`，默认进入足迹总览：统计（地点 / 照片 / 时间跨度 / 未标记照片）+ Google Maps 手账浅色地图 + 全部足迹列表兜底
- 地图按缩放级别和屏幕像素距离聚合地点（聚合数字为地点数量），放大自动拆分；点击聚合放大于该组；图钉尺寸随缩放级别分档变化（手机端略小）
- 地图图钉为明信片/拍立得样式（白边相纸、叠放层次、胶带、珊瑚数量角标、选中上浮/天蓝描边）；聚合标记为叠放圆照片 + 数量 +「N 个足迹」
- 默认未选足迹展示「全部回忆」：按 `created_at` 从早到晚分页拉取并顺序回放全部可预览照片，显示整体时间跨度与总照片数；照片超过 12 张时以 `当前 / 总数` 进度代替圆点；「查看全部照片」切回卡片视图并展示全部照片
- 选中足迹展示明信片式详情：该地点照片约每 3 秒缓慢回放（hover/focus/减少动态效果时暂停），显示地点、日期、数量与照片备注；「查看这 N 张照片」切回卡片视图并筛选照片流；足迹列表顶部「全部回忆」可随时切回全局回放
- 视觉：清新卡通风配色（雾青文字、奶油蓝主色、草地绿/奶油黄/腮红粉浅底、蜜桃珊瑚强调）；中文用自托管站酷快乐体，数字/日期/英文用 Nunito；字体与 OFL 许可位于 `static/fonts/`，Worker 放行 `/fonts/`
- 无新增后端接口：复用 `GET /api/places` 与 `GET /api/photos?location=...`；地图 Key 未配置或加载失败时降级为统计 + 足迹列表 + 详情

**M17 前端交互优化**：
- 开屏过渡：每次页面进入先显示约 0.72 秒的固定开场动画（`static/mascots/IMG_3992.gif`），与 `/api/session` 校验并行执行，结束后自动进入登录表单或应用；支持点击/按键跳过，`prefers-reduced-motion` 时缩短并关闭动画。
- 登录成功（含 TOTP 完成）后显示欢迎开屏：标题「世界很大，我们的小小足迹。」+ 最多 3 张明信片照片，优先展示收藏照片并在图片预加载完成后将「正在翻开我们的相册…」变为可点击按钮「进入我们的相册」；已有会话自动登录时跳过欢迎开屏。
- 足迹总览「全部足迹」列表使用等宽网格卡片，长地点名/日期自动省略。
- 照片信息编辑：单选「编辑信息」支持碎碎念、心情与地点（M18 初版文案为备注/标签，M20 统一改名）；多选保留「批量改地点」并新增「收藏所选 / 取消收藏」；照片卡片与灯箱提供收藏切换。
- 收藏优先：欢迎开屏、地点封面、图钉/聚合缩略图、单地点明信片回放优先展示收藏照片；「全部回忆」与主照片列表仍按 `created_at` 升序。
- 品牌图标：登录页与顶栏标题使用 `/icons/icon-192.png`，不再使用猪 emoji。
- 桌面宠物：登录后桌面端显示单只桌宠（默认 `static/mascots/IMG_3975.gif` 小摩托），自由漫游、移动方向翻转、点击随机台词/表情动作/爱心、可拖拽换位置；空闲 5 秒未点击时自动切换到新的 GIF 并短暂显示台词/爱心，新 GIF 保持到下一次 5 秒切换（点击仍按反应 GIF 约 1.9 秒后回到基础 GIF），点击或拖拽会重置空闲计时；点击瞬间若处于漫游动画中会冻结在当前视觉位置、不会跳到原漫游目的地，点击后等待反应结束（约 1.9 秒）再开始下一次漫游；不提供切换/重新放置/隐藏控件；窄屏或触屏设备自动隐藏；页面不可见时暂停漫游和自动互动；`prefers-reduced-motion` 时停止漫游、GIF 切换与自动互动，仅保留点击台词。
- 桌宠与开屏所需的 GIF 资源统一放在 `static/mascots/`，由 Worker 白名单放行 `/mascots/`。

**M19 首屏预取与即时交互**：
- 登录后首页数据（`/api/places` 与照片第一页）由 `startHomeLoad()` 统一启动；欢迎开屏优先请求收藏照片，不足 3 张时复用首页照片结果，避免重复请求。
- 关键图片预取：主动加载前 4 个地点封面与首页前 8 张缩略图（`new Image()` 保持引用，避免重复加载）；总览第一张图由页面自身加载，其余照片继续懒加载。
- 会话自动登录时，`/api/session` 成功后立即在登录前过渡动画下方启动首页数据与图片预取，过渡结束后直接展示已开始的页面。
- 收藏/取消收藏、批量收藏、编辑信息/批量改地点均改为乐观更新：立即更新本地状态与对应卡片/灯箱 DOM，后台提交 PATCH；失败时回滚并 toast 错误；成功时对 `/api/places` 做 250ms 防抖静默刷新，不再全量重绘照片网格或重新请求照片列表。

**M20 碎碎念、心情与地图搜索联动**：
- 界面语义统一：`备注` → `碎碎念`，`标签` → `心情`；上传面板、编辑信息弹窗、搜索框提示与空状态文案同步调整；数据层继续使用 `caption` / `tags` 保持旧数据兼容。
- 心情选择器：23 个固定预设（严格按约定顺序）+ 1 个自定义，共 24 个 SVG 表情，固定 4 行 × 6 列网格；单选，点击已选项可取消；自定义按钮展开输入框，允许输入任意不在预设中的心情（最长 30 字）；选中态使用淡雾青蓝描边与角标。
- 旧数据兼容：已有标签若为单个预设直接选中；非预设标签作为自定义值显示；未修改心情时 PATCH 省略 `tags`，保留旧照片的多标签数据。
- 资源：24 个 SVG 位于 `static/moods/`，Worker 白名单新增 `/moods/`；上传面板与编辑弹窗共用同一套心情组件。
- 地图搜索联动：地址输入框新增 350ms 防抖自动搜索（至少 2 个字符），保留 Enter 与「搜索」按钮；候选列表紧贴输入框显示加载中/无结果/错误状态，点击候选后填充地点文本、经纬度并移动地图和 marker。
- 收藏激活态：从珊瑚红改为淡雾青蓝（`--favorite-soft #EEF9FD`、`--favorite-border #8CCFE2`、`--favorite-ink #4F91A7`、`--favorite-hover #E6F6FC`）。

**M21 测试环境反馈修复**：
- 心情预设「焦躁」更名为「焦虑」（仍对应 `mood-22.svg`）。
- 照片卡片在碎碎念下方显示心情：小号心情表情（22px，移动端 20px）+ 心情文字；自定义心情使用自定义表情，旧照片多标签展示首个标签；编辑保存时局部更新。卡片主图样式限定为 `.photo-media-image`，避免 `img { width:100% }` 影响心情图标。
- 修复编辑弹窗内 `#location-search-results` 被 flex 压缩到不可见：为 `.location-modal-card .modal-body > *` 设置 `flex-shrink: 0`，由弹窗 body 统一滚动，候选列表保持完整高度。
- 收藏心形不再使用 Unicode `♥/♡`，改用内联 SVG + `currentColor`，避免 iOS 将其替换为红色 Emoji 导致 CSS 颜色失效。

**M24 回到顶部按钮（Issue #37）**：
- 页面滚动超过 420px 后显示悬浮「回到顶部」按钮，靠近顶部时隐藏；原生 `<button>` + `aria-label`，支持键盘操作与 `prefers-reduced-motion`（减少动态效果时直接跳转）。
- 桌面端固定左下角，避开桌宠默认右下角位置；移动端（≤640px）固定右下角，适配 `env(safe-area-inset-*)`，整理模式底部选择栏可见时自动上移到选择栏上方。
- 使用 `requestAnimationFrame` 合并滚动事件；登录/开屏切换、退出登录时同步隐藏按钮。

**M11 阶段 1 上传进度与阶段反馈（Issue #8）**：
- 保留现有批次上传流程（最多 20 个 / 80MB，批次内并发、批次间串行），R2 PUT 改为 `XMLHttpRequest` 以通过 `xhr.upload.onprogress` 获取真实上传字节进度。
- 上传面板展示总体进度条（已上传字节 / 总字节、百分比、已完成 / 总文件数）、阶段提示（准备 / 上传 / 保存）和单文件状态（等待、上传中 x%、已上传等待保存、保存中、已完成、失败）。
- 进度条使用 `role="progressbar"` 与 `aria-valuenow` / `aria-valuetext`；关闭面板或重新选择文件时清理进度状态；不涉及后端 API、重试队列、分片或转换状态轮询（由 Issue #8 后续阶段处理）。

**M26 隐藏照片（Issue #38）**：
- `Photo.hidden: bool = False`（兼容旧索引缺省未隐藏）；隐藏不删除原图与元数据；`SearchQuery.hidden` 默认 `false` 只返回未隐藏照片，`hidden=true` 只返回隐藏照片；`/api/places` 分组统计与封面默认排除隐藏照片；`GET /api/photos/{id}` 仍可直接访问隐藏照片；`PATCH /api/photos/{id}` 与 `PATCH /api/photos/batch` 支持 `hidden`。
- 前端足迹卡片新增「隐藏照片 / 返回正常照片」入口：隐藏视图按当前地点/全部回忆筛选并分页展示隐藏照片（卡片显示虚线边框与「显示」按钮）；单张可通过卡片或灯箱按钮隐藏/取消隐藏；多选工具栏「隐藏所选 / 取消隐藏」支持批量切换；隐藏或取消隐藏后刷新当前页与地点汇总。

**M25 统一批量编辑与上传元数据（Issue #36）**：
- 新增 `PATCH /api/photos/batch` 统一批量部分更新接口，支持碎碎念/心情/地点/收藏，字段省略=不修改、空值=清空、非空=设置；一次锁内原子保存索引，失败回滚；旧的 `batch-location` / `batch-favorite` 暂时保留兼容。
- 前端多选编辑弹窗对碎碎念/心情/地点提供「不修改 / 清空 / 设置」三态单选，默认不修改；单张编辑保持既有行为；批量收藏切换到统一接口。
- 上传面板不新增地点字段，继续由 EXIF/GPS 自动回填；地址/地点字段与 iPhone 地址提取专题见 Issue #46。

**暂不做**：多用户系统、公开分享、相册分组、通用批量导入 UI、拍摄时间字段与前端时间交互（Issue #24）、真实流式上传。

---

## 2. 关键约束

| 约束 | 说明 | 影响 |
|------|------|------|
| **容器本地磁盘是临时的** | Cloudflare Containers 的本地磁盘在容器停止/重启后数据丢失 | 任何持久数据（照片 + 元数据索引）必须放 R2，不能用本地文件或 SQLite |
| **R2 兼容 S3 API** | 容器内可用标准 S3 SDK 直连 | 使用 `aioboto3`，不依赖 outbound handler |
| **元数据索引常驻内存** | `index.json` 启动时一次性加载进内存，用于搜索 | 容器强制 `max_instances: 1`；多实例会读到过期索引并互相覆盖 |
| **无多用户系统** | 仅两人私密访问 | 认证使用共享口令 + 签名 Cookie，不做注册登录体系 |
| **异步优先** | 避免阻塞事件循环 | 使用 `aioboto3` 访问 R2；取图使用异步分块流式回传 |

---

## 3. 技术选型

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 元数据存储 | **R2 上的单个 JSON 索引** | 无数据库，最简单；两人数千张照片的内存搜索完全够用 |
| 前端 | **静态 HTML + 原生 JS** | 无框架/构建链，由 FastAPI 托管 |
| 认证 | **共享口令 + 签名 Cookie（itsdangerous）** | 无状态会话，契合容器 |
| 会话有效期 | **默认 7 天，可通过 `SESSION_MAX_AGE_SECONDS` 配置** | Cookie `Max-Age` 与服务端签名校验同时生效 |
| 部署 | **Cloudflare Workers + Containers，双环境（production/test）** | 边缘接入，容器承载 FastAPI，自定义域名分环境 |
| 取图/上传/下载 | **R2 Presigned URL 直连**（后端签名，文件不经过容器） | 使用前端带宽与 R2 边缘网络；桶保持私有，CORS 限定 prod/test 域名；兼容保留后端流式 `/content` 与 ZIP 接口 |
| 图片转换 | **Pillow + rawpy（LibRaw）+ pillow-heif** | 缩略/浏览两级 WebP、CR2 JPEG、HEIC 解码 |
| 下载格式 | **多格式勾选、前端组 ZIP** | 后端只返回 presigned GET URL 列表，前端 `static/zip.js` 生成 store 模式 ZIP |
| 异步任务 | **容器内单 worker 队列 + 启动恢复** | 单实例约束下无需外部队列；CPU 密集工作在 `asyncio.to_thread` 中执行 |

---

## 4. 整体架构

### 4.1 部署拓扑

```
浏览器
  │  HTTPS
  ▼
Cloudflare Worker（src/index.ts，按环境部署为 piggyvoyager-production / piggyvoyager-test）
  │  syncEnvironment(envVars, fingerprint) 通过 Durable Object RPC 同步环境变量；
  │  container.fetch(request) 全量代理到 Durable Object 上的单实例容器
  ▼
Container（Dockerfile，uvicorn main:app --host 0.0.0.0 --port 8080）
  │  FastAPI：托管 static/ 前端 + /api/* 接口
  ▼
Cloudflare R2（照片二进制 + index.json 元数据索引）
```

- **production**：Worker `piggyvoyager-production`，自定义域名 `piggyvoyager.app`，R2 桶 `piggyvoyager-photos`
- **test**：Worker `piggyvoyager-test`，自定义域名 `test.piggyvoyager.app`，R2 桶 `piggyvoyager-photos-test`
- 两个环境都设置 `workers_dev: false`、`preview_urls: false`，各自拥有独立 Container 应用与独立 Secret，且 `max_instances: 1`
- 容器镜像只安装运行时依赖（`requirements.txt`），进程以非 root 用户 `appuser`（UID 10001）运行
- Worker 每次请求把当前 `envVars` 的 SHA-256 指纹通过 DO RPC 同步给 `PiggyVoyagerContainer`；指纹变化且容器运行中时销毁旧容器，下一次请求用最新环境变量启动新容器（更新 Secret 后无需额外部署）

### 4.2 应用分层（DDD 四层）

```
接口层（api） → 应用层（service） → 领域层（domain） ← 基础设施层（infrastructure）
```

| 层次 | 目录 | 职责 |
|------|------|------|
| 接口层 | `app/api/` | HTTP 路由、参数校验、认证依赖、响应封装、错误处理 |
| 应用层 | `app/service/` | 用例编排（上传校验、查询、异步转换、删除、批量下载、登录）与基础设施能力协议 |
| 领域层 | `app/domain/` | 纯业务模型与规则：`Photo`、`Album`（聚合根与搜索）、`SearchQuery`、`AwareDatetime`、`ImageFormat` |
| 基础设施层 | `app/infrastructure/` | R2 读写、元数据仓库、图像转换（Pillow/rawpy/pillow-heif）、Cookie 认证；以结构子类型实现协议 |

依赖倒置落地方式：**Service 消费 Protocol（`app/service/protocols/`）→ 组合根 `app/bootstrap.py` 注入具体实现 → Infrastructure 结构上满足 Protocol**。

- `app/service/protocols/` 只由 Service 消费；API 与 Domain 都不导入它
- `app/service/__init__.py` 只是包标识，不装配对象
- `app/bootstrap.py` 是唯一组合根：创建 `R2Client`、存储/仓库/认证/图像转换实现，加载 `index.json` 并初始化 `Album`，把 `settings`、应用服务与转换服务注入 `app.state`（转换 worker 在 main lifespan 中启动/停止）
- 服务为进程级长生命周期对象，挂在 `app.state`，由 `app/api/deps.py` 获取；本项目没有请求级装配或中间件

### 4.3 数据流

```
登录：浏览器 → POST /api/login → AuthService → CookieAuth 校验口令/签发签名 Cookie
直传准备：浏览器 → POST /api/photos/presign → PhotoService 校验扩展名/大小 → 生成 photo_id、R2 key 与 presigned PUT URL（签名 Content-Type）
直传：浏览器 → PUT presigned URL 直接上传原图到 R2（不经过容器）
确认：浏览器 → POST /api/photos/confirm → PhotoService HEAD 校验大小 + 读取文件头魔数校验格式（不合格删除对象）→ 锁内写入 Album 并 PUT index.json → 入队异步转换
（兼容保留：POST /api/photos 与 /api/photos/batch 经容器接收上传）
转换：ConversionService 队列 → 单 worker → Pillow/rawpy/pillow-heif（to_thread）→ 写缩略图/浏览图 WebP（及 CR2 的 JPEG）→ 锁内更新 Photo 状态与派生 key 并 PUT index.json
列表：浏览器 → GET /api/photos（可带 keyword/location/unplaced/start/end/format/favorite）→ AlbumService → 内存搜索/排序/切片 → PhotoService 附加 thumb_url/display_url 的 presigned GET URL
展示：浏览器 `<img>` 直接加载 thumb_url（网格）或 display_url（灯箱）← R2 边缘网络；旧/无 WebP 照片显示占位
兼容取图：浏览器 → GET /api/photos/{id}/content?variant=original|thumb|webp|jpeg → PhotoService → R2 get_object → 分块 StreamingResponse
删除：浏览器 → DELETE /api/photos/{id} 或 POST /api/photos/batch-delete → 锁内移除元数据并保存索引 → 清理 R2 原图与派生对象
下载：浏览器 → POST /api/photos/download-links（多格式）→ 返回 presigned GET URL 列表 → 浏览器直连 R2 抓取并在前端生成 ZIP（兼容保留：POST /api/photos/download 后端流式 ZIP）
```

---

## 5. 工程骨架

```
piggyVoyager/
├── main.py                              # FastAPI 入口：lifespan 调用 bootstrap，注册错误处理器/路由/静态文件
├── src/index.ts                         # Cloudflare Worker 入口：转发请求到 Container
├── Dockerfile                           # 容器镜像（Python 3.12-slim + uvicorn）
├── wrangler.jsonc                       # production / test 两个 Wrangler 环境
├── package.json / package-lock.json / tsconfig.json
├── requirements.txt / pyproject.toml    # Python 依赖与 ruff/mypy/pytest 配置
├── .env.example
├── app/
│   ├── bootstrap.py                     # 组合根
│   ├── config.py                        # Settings（Pydantic BaseSettings）
│   ├── api/
│   │   ├── deps.py                      # 从 app.state 获取服务 + 会话认证依赖
│   │   ├── errors.py                    # 统一错误响应封装
│   │   ├── routes_auth.py               # 登录/登出/会话
│   │   └── routes_photo.py              # 列表/搜索/上传/presign/confirm/删除/下载/取图
│   ├── service/
│   │   ├── __init__.py                  # 包标识
│   │   ├── protocols/
│   │   │   ├── photo_storage.py         # PhotoStorageProtocol
│   │   │   ├── metadata_repository.py   # MetadataRepositoryProtocol
│   │   │   ├── image_converter.py       # ImageConverterProtocol（格式识别/图像转换）
│   │   │   └── auth.py                  # AuthProtocol
│   │   ├── photo_service.py             # 上传/presign/confirm/校验/元数据/取图/删除/下载链接/展示 URL
│   │   ├── photo_archive.py             # 多格式下载条目规划（回退/去重）与流式 ZIP 生成
│   │   ├── conversion_service.py        # 异步转换队列、worker 与启动恢复
│   │   ├── album_service.py             # 列表/搜索（含分页切片）
│   │   └── auth_service.py              # 登录/校验
│   ├── domain/
│   │   ├── photo.py                     # Photo 模型
│   │   ├── album.py                     # Album 聚合根 + 排序/搜索规则
│   │   ├── search_query.py              # SearchQuery 值对象
│   │   ├── datetime_types.py            # AwareDatetime（强制带时区）
│   │   └── image_format.py              # 格式魔数识别、上传校验与错误类型
│   └── infrastructure/
│       ├── r2_client.py                 # R2 S3 客户端封装（get / get_stream / put / delete / head / get_prefix / presign）
│       ├── r2_photo_storage.py          # PhotoStorageProtocol 实现
│       ├── r2_metadata_repository.py    # MetadataRepositoryProtocol 实现
│       ├── cookie_auth.py               # AuthProtocol 实现
│       └── pillow_image_converter.py    # ImageConverterProtocol 实现（Pillow/rawpy/pillow-heif）
├── static/                              # index.html / app.js / zip.js / style.css / manifest.webmanifest / icons/ / fonts/ / mascots/ / moods/
├── tests/                               # 单元测试
├── docs/
│   ├── design.md                        # 本文档
│   ├── deploy.md                        # 部署与运维手册
│   └── development-plan.md              # 开发计划与进度
└── .github/
    ├── workflows/                       # ci.yml / cd-prod.yml / cd-test.yml
    └── CODEOWNERS
```

---

## 6. 元数据设计

### 6.1 Photo 模型

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | `UUID` | 是 | 照片唯一标识（JSON 中为字符串） |
| `r2_key` | `str` | 是 | 照片二进制在 R2 中的 key |
| `filename` | `str` | 是 | 原始文件名 |
| `location` | `str \| None` | 否 | 地点（自由文本，如「东京·浅草寺」） |
| `geo` | `GeoPoint \| None` | 否 | 经纬度，用于足迹地图定位（见第 12.1 节） |
| `location_source` | `Literal["exif", "map", "manual"] \| None` | 否 | 地点来源（见第 12.1 节） |
| `tags` | `list[str]` | 否 | 心情标签列表（界面单选，保留旧多标签数据兼容），默认 `[]` |
| `caption` | `str` | 否 | 碎碎念/说明（界面文案为「碎碎念」），默认 `""` |
| `favorite` | `bool` | 否 | 是否收藏，默认 `false`；旧索引缺省自动为未收藏 |
| `hidden` | `bool` | 否 | 是否隐藏，默认 `false`；旧索引缺省自动为未隐藏；隐藏不删除原图与元数据 |
| `created_at` | `AwareDatetime` | 是 | 上传/入库时间（UTC，必须带时区）；全站统一作为照片时间戳 |
| `updated_at` | `AwareDatetime` | 是 | 最后修改时间（必须带时区） |
| `source_format` | `ImageFormat \| None` | 否 | 原始上传格式（`jpeg/png/webp/cr2/heif`）；旧记录为 `None` |
| `thumb_key` | `str \| None` | 否 | 缩略图 WebP（网格展示，长边 ≤480）的 key |
| `webp_key` | `str \| None` | 否 | 浏览图 WebP（点击放大，长边 ≤2048）的 key；未生成时为 `None` |
| `jpeg_key` | `str \| None` | 否 | CR2 转换出的全尺寸 JPEG key（仅 CR2 生成） |
| `processing_status` | `Literal["pending", "processing", "ready", "failed"]` | 是 | 转换状态；旧索引缺省视为 `ready` |
| `processing_error` | `str \| None` | 否 | 转换失败原因 |

> `r2_key` 始终指向**原始上传文件**（原图），不会被转换产物覆盖。

### 6.2 存储格式

元数据以单个 JSON 文件存于 R2，key 为 `index.json`（`METADATA_INDEX_KEY` 可覆盖）：

```json
{
  "version": 1,
  "photos": [
    {
      "id": "3f2a...",
      "r2_key": "photos/2024/08/3f2a....jpg",
      "filename": "IMG_1234.jpg",
      "location": "东京·浅草寺",
      "tags": ["旅行", "寺庙"],
      "caption": "第一次一起看和服",
      "favorite": false,
      "created_at": "2026-09-29T00:00:00Z",
      "updated_at": "2026-09-29T00:00:00Z"
    }
  ]
}
```

当前仅支持 `version: 1`；反序列化时校验 `version` 必须为 `1`，否则抛出 `ValueError` 拒绝加载。
新增的 `favorite`、`webp_key`、`jpeg_key`、`processing_status`、`processing_error` 均为可选/有默认值字段，旧索引可平滑加载。

**为什么暂不引入 D1**：两人使用、数千张照片时单个 `index.json` 仅数 MB，查询是内存过滤、写入由单实例 `asyncio.Lock` 串行化；D1 binding 位于 Worker 侧，容器内 FastAPI 需额外代理/HTTP 访问并引入表迁移，复杂度不划算。当照片达到数万张、需要多实例或复杂关系查询时，再通过 `MetadataRepositoryProtocol` 替换为 D1 实现或按年份分片。

### 6.3 读写策略

- **启动时**：`app/bootstrap.py::bootstrap()` 通过 `MetadataRepositoryProtocol.load()` 从 R2 拉取 `index.json`，反序列化为 `Album` 并注入服务
- **写入时**：上传成功后，在进程内 `asyncio.Lock` 保护下更新内存 `Album` 并序列化整个 `index.json` PUT 回 R2（R2 单对象 PUT 原子覆盖）
- **写入失败补偿**：若索引保存失败，从内存 `Album` 回滚该照片并尽力删除已上传的 R2 照片对象（删除失败记录 warning），再抛出原异常
- **并发**：进程内用同一把 `asyncio.Lock` 串行化索引修改与保存（上传、转换状态更新、删除共用）；因索引常驻内存，容器强制单实例
- **删除**：先在锁内从 `Album` 移除并保存索引，再清理 R2 中原图与所有派生对象；转换 worker 写回结果前检查照片是否仍存在，若已删除则清理刚生成的产物
- **排序**：`Album.all()` 按 `created_at`（上传时间）升序返回

### 6.4 搜索语义

`Album.search(query)` 在内存中过滤，多个条件按 **AND** 组合：

| 条件 | 匹配规则 |
|------|---------|
| `keyword` | 大小写不敏感子串匹配 `filename` / `caption`（碎碎念） / `location` / 任一 `tag`（心情） |
| `location` | 大小写不敏感子串匹配 `location` |
| `unplaced` | `true` 时仅匹配 `location` 为空或纯空白的照片 |
| `start` / `end` | `created_at` 闭区间 `[start, end]`；必须带时区，naive 时间返回 422 |
| `source_format` | 原始上传格式精确匹配（API 参数名 `format`：`jpeg/png/webp/cr2/heif`）；旧照片为 `None` 不命中格式筛选 |
| `favorite` | `true` 仅收藏照片，`false` 仅未收藏照片；不传则不过滤 |

搜索逻辑在领域层 `Album` 中实现，不涉及 IO。

---

## 7. 照片存储设计

- 照片二进制存 R2，原图 key：`photos/{YYYY}/{MM}/{id}.{ext}`（`YYYY`/`MM` 取上传/入库时的 UTC 时间；`ext` 由魔数检测的格式决定：`jpg/png/webp/cr2/heic`）
- 派生对象 key：缩略图 `photos/{YYYY}/{MM}/{id}.thumb.webp`、浏览图 `photos/{YYYY}/{MM}/{id}.webp`、CR2 标准图 `photos/{YYYY}/{MM}/{id}.jpg`
- `Content-Type` 写入 R2 对象元数据；浏览器直连使用 presigned GET/PUT URL（默认有效期 3600 秒，`Settings.presigned_url_expires_seconds`），R2 桶保持私有，两个桶配置 CORS 允许 prod/test 域名（及本地 dev localhost）与 `GET/HEAD/PUT` + `Content-Type/Range`
- **前端展示**：网格 `<img>` 直接加载 `thumb_url`（presigned GET），点击打开灯箱加载 `display_url`；不经过容器
- **直传**：`POST /api/photos/presign` 返回按扩展名确定 `Content-Type` 的 presigned PUT URL；前端 PUT 后调用 `/api/photos/confirm`，后端 `HEAD` 校验大小、`Range` 读文件头校验魔数，不合格删除对象
- **兼容取图**：`GET /api/photos/{id}/content` 仍经后端 `R2Client.get_stream()` 64KB 分块 `StreamingResponse`，支持 `variant=original|thumb|webp|jpeg`
- **元数据索引读取**：仍使用一次性的 `R2Client.get()` 全量读入

### 7.1 上传校验

- 允许格式：`jpg/jpeg`、`png`、`webp`、`cr2`、`heif/heic`
- 单文件上限：50MB（`Settings.max_upload_bytes`）
- 后端按文件头魔数识别真实格式（JPEG/PNG/WebP/CR2/HEIF），不信任客户端 `Content-Type` 与扩展名；不支持的格式返回 422，超限返回 413
- 前端同时按 `accept` 与大小做预检提示，但不作为安全边界

### 7.2 异步转换管线

- **对象 key**：原图保留现有 `photos/{YYYY}/{MM}/{id}.{ext}`；缩略图 `photos/{YYYY}/{MM}/{id}.thumb.webp`；浏览图 `photos/{YYYY}/{MM}/{id}.webp`；CR2 标准 JPEG `photos/{YYYY}/{MM}/{id}.jpg`
- **产物规格**：
  - 缩略图 WebP（网格）：所有格式都生成；长边超过 `thumb_max_edge`（默认 480）等比缩小；`thumb_quality` 默认 75
  - 浏览图 WebP（点击放大）：所有格式都生成；长边超过 `webp_max_edge`（默认 2048）等比缩小；`webp_quality` 默认 82
  - CR2 标准 JPEG：全尺寸，`jpeg_quality` 默认 92；HEIF/JPEG/PNG/WebP 不生成 `jpeg_key`
  - 解码时按 EXIF 方向校正（`ImageOps.exif_transpose`）；CR2 使用 `rawpy` + LibRaw 解码（相机白平衡），HEIF 通过 `pillow-heif` 注册 opener 后用 Pillow 解码
- **任务流**：上传先写原图并写入 `processing_status="pending"` 元数据，然后入队；后台单 worker 处理，状态 `pending → processing → ready/failed`；CPU 密集转换通过 `asyncio.to_thread` 执行，保证事件循环可响应
- **启动恢复**：容器启动加载索引后，把 `pending` / `processing` 状态的旧照片重新入队（照片原图仍在 R2，可重算）
- **失败处理**：转换异常时状态置为 `failed` 并记录 `processing_error`（截断保存），不删除原图，前端可展示失败状态
- **向后兼容**：已有旧照片没有 `thumb_key`/`webp_key`/`jpeg_key`/`source_format`，缺省 `processing_status="ready"`；**不回填 WebP**，前端显示占位不加载原图（仍可勾选下载/删除）

---

## 8. 认证设计

无状态签名 Cookie 方案：

1. 共享口令与签名密钥分别通过 `AUTH_PASSWORD`、`SESSION_SECRET_KEY` 配置
2. 登录：`POST /api/login` 校验 `{password}`；未配置 `TOTP_SECRET` 时直接签发正式会话 Cookie；已配置时签发有效期为 `totp_pending_max_age_seconds`（默认 300 秒）的待验证 Cookie `piggyvoyager_2fa`，返回 `{"data": {"requires_totp": true, "authenticated": false}}`
3. 二次验证：`POST /api/login/totp` 提交 `{"code": "123456"}`，结合待验证 Cookie 验签并校验 TOTP（`pyotp`，RFC 6238，±1 个 30 秒时间片）；校验通过后签发正式会话 Cookie 并清除待验证 Cookie；重复使用已用时间片会被拒绝
4. 会话校验：`app/api/deps.py::get_current_session` 解析 Cookie，验证签名与有效期（`max_age=session_max_age_seconds`，默认 7 天）
5. Cookie 属性：`HttpOnly` + `SameSite=Lax` + `Secure`（由 `COOKIE_SECURE` 控制，线上双环境为 `true`）+ `Max-Age=session_max_age_seconds`
6. 登出：`POST /api/logout` 清除正式会话与待验证 Cookie，不要求已登录（幂等）
7. 需要认证的接口：`/api/session`、`/api/config`、`/api/geo/*` 与 `/api/photos/*`（全部由路由依赖校验）；`/api/login`、`/api/login/totp`、`/api/logout` 不需要认证
8. 登录限流：按 `CF-Connecting-IP`（缺失时回退客户端地址）做内存滑动窗口限流，默认 5 次失败 / 300 秒，超限返回 429 并带 `Retry-After`
9. 安全加固：关闭 FastAPI `/docs`、`/redoc`、`/openapi.json`；Worker 仅放行静态文件白名单与 `/api/*`，其余路径在边缘直接返回 404；响应附加 `X-Content-Type-Options`、`X-Frame-Options`、`Referrer-Policy`、`Permissions-Policy`、HSTS，`/api/*` 附加 `Cache-Control: no-store`

---

## 9. API 设计

### 9.1 认证

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| POST | `/api/login` | 否 | 提交 `{"password": "..."}`；未开启 TOTP 时成功设置会话 Cookie 并返回 `{"data": {"authenticated": true}}`；已开启 TOTP 时设置待验证 Cookie 并返回 `{"data": {"requires_totp": true, "authenticated": false}}`；错误返回 401，超限 429 |
| POST | `/api/login/totp` | 否 | 提交 `{"code": "123456"}` + 待验证 Cookie；验证通过设置正式会话 Cookie 并返回 `{"data": {"authenticated": true}}`；验证码错误或挑战过期返回 401，超限 429 |
| POST | `/api/logout` | 否 | 清除会话与待验证 Cookie，返回 `{"data": {"authenticated": false}}` |
| GET | `/api/session` | 是 | 返回 200 `{"data": {"authenticated": true}}`；未登录 401 |

### 9.2 照片

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| GET | `/api/photos` | 是 | 列表/搜索；查询参数：`keyword`、`location`、`location_exact`（`true` 时按规范化地点文本忽略大小写精确匹配，默认 `false` 为子串匹配）、`unplaced`、`start`/`end`（ISO8601 带时区 datetime）、`format`（`jpeg/png/webp/cr2/heif`，匹配 `source_format`）、`favorite`（`true`/`false`，按收藏过滤）、`hidden`（默认 `false` 只返回未隐藏照片；`true` 只返回隐藏照片）、`limit`（默认 100）、`offset`（默认 0）；响应头 `X-Total-Count` 返回过滤后的照片总数，响应体 `{"data": [...]}`；按 `created_at`（上传时间）升序返回，每项包含 `favorite`/`hidden`/`geo`/`location`/`location_source` 并附加 `thumb_url`/`display_url`（presigned GET URL 或 `null`）；`/api/places` 统计与封面默认排除隐藏照片，`GET /api/photos/{id}` 仍可直接访问隐藏照片 |
| GET | `/api/photos/{id}` | 是 | 单条元数据（含 `thumb_url`/`display_url`）；不存在返回 404 |
| GET | `/api/photos/{id}/content` | 是 | 兼容取图：二进制流式返回并透传 `Content-Type`；`variant=original`（默认）\| `thumb` \| `webp` \| `jpeg`；对应版本不存在返回 404 |
| POST | `/api/photos/presign` | 是 | 直传准备：JSON `{"files": [{"index", "filename", "size"}, ...]}`；校验扩展名/大小，返回 `{"data": {"items": [{"index", "filename", "photo_id", "key", "upload_url", "headers", "expires_in"}], "errors": [{"index", "filename", "code", "message"}]}}`；`upload_url` 为绑定 `Content-Type` 的 presigned PUT URL |
| POST | `/api/photos/confirm` | 是 | 直传确认：JSON `{"items": [{"photo_id", "key", "filename"}], "location"?, "tags"?, "caption"?}`；逐项校验 key 归属、HEAD 大小、文件头魔数，非法对象删除；返回 201 `{"data": {"photos": [...], "errors": [...]}}` |
| POST | `/api/photos` | 是 | 兼容保留的单文件上传（经容器），字段同前；返回 201 + Photo（`processing_status="pending"`） |
| POST | `/api/photos/batch` | 是 | 兼容保留的批量上传（经容器）；返回 201 + `{"data": {"photos": [...], "errors": [...]}}` |
| DELETE | `/api/photos/{id}` | 是 | 删除单张照片：移除元数据并清理 R2 原图及所有派生对象；不存在返回 404；返回 `{"data": {"deleted": true}}` |
| POST | `/api/photos/batch-delete` | 是 | 批量删除，JSON `{"ids": ["uuid", ...]}`；返回 `{"data": {"deleted": ["uuid", ...], "missing": ["uuid", ...]}}` |
| POST | `/api/photos/download-links` | 是 | 直连下载链接：JSON `{"ids": ["uuid", ...], "formats": ["original" \| "webp" \| "jpeg"]}`（默认 `["original"]`，可多选）；每张照片按所选格式生成条目，同图同 key 去重，非 CR2 的 `jpeg` 或缺失的 `webp` 回退原图；返回 `{"data": {"files": [{"filename", "url"}]}}`（presigned GET URL）；无有效照片返回 404 |
| POST | `/api/photos/download` | 是 | 兼容保留的后端流式 ZIP 接口：JSON `{"ids": [...], "format": "original" \| "webp" \| "jpeg"}`，返回 `application/zip` |
| PATCH | `/api/photos/{id}` | 是 | 单张部分更新：JSON 可包含 `location`/`geo`/`source`、`caption`、`tags`、`favorite`、`hidden`；省略字段保持不变；`location` 与 `geo` 同时为空时清空地点/坐标/来源，否则必须指定 `source`；`caption` 最长 500 字符，`tags` 自动裁剪去重；返回更新后的 Photo（含 URL）；不存在返回 404 |
| PATCH | `/api/photos/batch` | 是 | 统一批量部分更新：JSON `{"ids": [...], "caption"?, "tags"?, "favorite"?, "hidden"?, "location"?, "geo"?, "source"?}`；省略字段保持不变；`caption: ""/null` 清空、`tags: []/null` 清空，地点字段同时为空时清空地点/坐标/来源，否则必须提供 `source`；一次锁内原子保存索引，失败回滚；返回 `{"data": {"updated": [...], "missing": [...]}}`；`ids` 去重且不可为空 |
| PATCH | `/api/photos/batch-location` | 是 | 批量统一更新地点（兼容保留）：JSON `{"ids": [...], "location": ..., "geo": ..., "source": ...}`，字段语义同单张地点；`ids` 不可为空；返回 `{"data": {"updated": [...], "missing": [...]}}` |
| PATCH | `/api/photos/batch-favorite` | 是 | 批量收藏或取消收藏（兼容保留）：JSON `{"ids": [...], "favorite": true \| false}`；`ids` 不可为空；返回 `{"data": {"updated": [...], "missing": [...]}}` |

### 9.3 响应与错误格式

- 成功响应：`{"data": ...}`
- 业务/校验错误：`{"error": {"code": "...", "message": "..."}}`
  - 状态码映射：401 → `unauthorized`，404 → `not_found`，405 → `method_not_allowed`，413 → `payload_too_large`，422 → `validation_error`，429 → `too_many_requests`，其他 HTTPException → `error`
  - 未捕获异常统一返回 500：`{"error": {"code": "internal_error", "message": "服务器内部错误"}}`（堆栈只记录在服务端日志）
- 统一错误处理器覆盖 FastAPI/Starlette `HTTPException`（含未知路由 404、方法不允许 405）、请求校验错误与兜底 500

### 9.4 配置与地理

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| GET | `/api/config` | 是 | 返回浏览器运行时配置：`{"data": {"google_maps_api_key": str \| null}}` |
| POST | `/api/geo/search` | 是 | 地址搜索：JSON `{"query": str}`（去除首尾空格后 1–200 字符）；返回 `{"data": {"candidates": [{"location", "geo": {"latitude", "longitude"}}]}}`，最多 5 条；上游失败降级为空列表 |
| POST | `/api/geo/reverse` | 是 | 逆地理编码：JSON `{"latitude", "longitude"}`；返回 `{"data": {"location": str \| null}}`（`language=zh-CN`）；上游失败降级为 `null` |

### 9.5 地点汇总

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| GET | `/api/places` | 是 | 返回按 `location` 分组的 `places` 列表：`location`（无地点为 `null`）、`photo_count`、`geo`（组内平均坐标或 `null`）、`start_at`/`end_at`、`cover_photo_id`、`cover_thumb_url`（presigned GET 或 `null`）；封面优先选择组内收藏且已有缩略图的照片，否则最新有缩略图的照片；分组按最近时间倒序，无地点分组排最后 |

---

## 10. 配置设计

`app/config.py` 使用 Pydantic `BaseSettings`，加载 `.env`（本地）与进程环境变量（线上由 Worker 经 `src/index.ts` 的 `envVars` 注入）：

| Settings 字段 | 环境变量 | 默认值 | 说明 |
|---------------|----------|--------|------|
| `r2_account_id` | `R2_ACCOUNT_ID` | 无（必填） | Cloudflare 账户 ID |
| `r2_access_key_id` | `R2_ACCESS_KEY_ID` | 无（必填） | R2 API Token Access Key ID |
| `r2_secret_access_key` | `R2_SECRET_ACCESS_KEY` | 无（必填） | R2 API Token Secret Access Key |
| `r2_bucket_name` | `R2_BUCKET_NAME` | 无（必填） | R2 桶名（production: `piggyvoyager-photos`；test: `piggyvoyager-photos-test`） |
| `r2_endpoint_url` | `R2_ENDPOINT_URL` | `None` | 可选；为空时由 `r2_endpoint` 属性推导为 `https://<account_id>.r2.cloudflarestorage.com` |
| `metadata_index_key` | `METADATA_INDEX_KEY` | `index.json` | 元数据索引对象 key |
| `auth_password` | `AUTH_PASSWORD` | 无（必填） | 共享登录口令 |
| `session_secret_key` | `SESSION_SECRET_KEY` | 无（必填） | Cookie 签名密钥 |
| `session_max_age_seconds` | `SESSION_MAX_AGE_SECONDS` | `604800`（7 天） | 会话有效期（秒），必须 > 0；Cookie Max-Age 与服务端校验一致 |
| `cookie_secure` | `COOKIE_SECURE` | `false` | 本地 HTTP 为 `false`，线上为 `true` |
| `max_upload_bytes` | —（使用默认值） | `52428800`（50MB） | 单文件上传上限 |
| `thumb_max_edge` | —（使用默认值） | `480` | 缩略图 WebP 最大长边像素 |
| `thumb_quality` | —（使用默认值） | `75` | 缩略图 WebP 编码质量 |
| `webp_max_edge` | —（使用默认值） | `2048` | 浏览图 WebP 最大长边像素 |
| `webp_quality` | —（使用默认值） | `82` | 浏览图 WebP 编码质量 |
| `jpeg_quality` | —（使用默认值） | `92` | CR2 标准 JPEG 编码质量 |
| `presigned_url_expires_seconds` | —（使用默认值） | `3600` | R2 presigned URL 有效期（1 秒–7 天） |
| `google_maps_api_key` | `GOOGLE_MAPS_API_KEY` | `None` | 浏览器 Google Maps Key，经 `GET /api/config` 下发；未配置时前端仅手动输入 |
| `google_geocoding_api_key` | `GOOGLE_GEOCODING_API_KEY` | `None` | 服务端 Google Geocoding API Key；未配置时搜索/逆地理编码返回空结果 |
| `google_geocoding_timeout_seconds` | `GOOGLE_GEOCODING_TIMEOUT_SECONDS` | `5.0` | Geocoding 请求超时（0–30 秒） |
| `login_max_failed_attempts` | `LOGIN_MAX_FAILED_ATTEMPTS` | `5` | 登录限流窗口内最大失败次数（≥ 1） |
| `login_failure_window_seconds` | `LOGIN_FAILURE_WINDOW_SECONDS` | `300` | 登录失败限流滑动窗口（秒） |
| `totp_secret` | `TOTP_SECRET` | `None` | TOTP 共享 Base32 Secret；未配置时关闭 TOTP 二次验证 |
| `totp_pending_max_age_seconds` | `TOTP_PENDING_MAX_AGE_SECONDS` | `300` | 密码验证通过后待验证 Cookie 有效期（秒） |

> 线上 Worker 当前通过 `src/index.ts` 转发 `R2_ACCOUNT_ID`、`R2_BUCKET_NAME`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`AUTH_PASSWORD`、`SESSION_SECRET_KEY`、`COOKIE_SECURE`、`GOOGLE_MAPS_API_KEY`、`GOOGLE_GEOCODING_API_KEY`、`TOTP_SECRET`；
> `R2_ENDPOINT_URL`、`METADATA_INDEX_KEY`、`SESSION_MAX_AGE_SECONDS`、`GOOGLE_GEOCODING_TIMEOUT_SECONDS`、`TOTP_PENDING_MAX_AGE_SECONDS`、`LOGIN_MAX_FAILED_ATTEMPTS`、`LOGIN_FAILURE_WINDOW_SECONDS` 在线上使用默认值，如需自定义需同时在 `src/index.ts` 的 `Env` 与 `envVars` 中转发。

---

## 11. 依赖清单

| 包 | 用途 |
|----|------|
运行时依赖（`requirements.txt`）：

| 包 | 用途 |
|----|------|
| `fastapi` / `uvicorn` | Web 框架与 ASGI 服务器 |
| `aioboto3` / `botocore` | 异步访问 R2（S3 兼容）；`botocore` 显式声明用于异常类型 |
| `itsdangerous` | Cookie 签名与时间戳校验 |
| `pydantic` / `pydantic-settings` | 配置加载与领域值对象 |
| `python-multipart` | multipart 上传解析 |
| `Pillow` | 图像解码、缩放、WebP/JPEG 编码 |
| `pillow-heif` | HEIC/HEIF 解码（注册 Pillow opener） |
| `rawpy`（依赖 `numpy`） | 佳能 CR2 RAW 解码（LibRaw） |
| `httpx` | 异步调用 Google Geocoding API |
| `pyotp` | RFC 6238 TOTP 动态码校验 |

开发/测试依赖（`requirements-dev.txt`）：

| 包 | 用途 |
|----|------|
| `pytest` / `pytest-asyncio` / `httpx` | 单元测试 |
| `ruff` / `mypy` | 静态检查与类型检查 |

部署相关（`package.json`）：`@cloudflare/containers` / `wrangler` / `typescript`。

---

## 12. 地理位置设计（M12，已实现）

### 12.1 数据模型

- 领域值对象 `GeoPoint(BaseModel, frozen=True)`：`latitude: float`（`-90..90`）、`longitude: float`（`-180..180`）
- `Photo` 新增：
  - `geo: GeoPoint | None = None`
  - `location_source: Literal["exif", "map", "manual"] | None = None`
- `location: str | None` 继续保存可读地点文本（用于搜索/展示），旧照片全部字段缺省为 `None`

### 12.2 用户旅程：上传无感解析 + 后期地图编辑

**上传阶段（无感）**：

1. 苹果手机照片（HEIC/JPEG）：上传后异步转换 worker 用 Pillow / pillow-heif 读取 EXIF GPS IFD，DMS 转十进制；转换完成置 `ready` 时写入 `geo` 并标记 `location_source="exif"`，随后 best-effort 调用 `GoogleGeocoder.reverse` 回填地点文本（失败/超时不阻塞转换，已有地点或用户已手动编辑则不覆盖）
2. 佳能相机照片（CR2，通常无 GPS）：上传过程不弹出地图或地点步骤，`geo` 保持 `None`，照片正常入库展示；CR2 不解析 EXIF GPS，后续用地图编辑补录
3. 上传表单移除现有「地点」文本输入框（只保留文件/碎碎念/心情），不提供地图选点/坐标输入；地点完全由 EXIF 自动填入或上传后地图编辑；EXIF 解析失败或没有 GPS 不影响上传与转换
4. 当前不解析 EXIF 拍摄时间；系统统一使用上传/入库时间 `created_at` 作为时间戳

**上传后编辑（手动）**：

1. 单张编辑：照片卡片/灯箱「编辑地点」打开地图选点弹窗，保存后 `PATCH /api/photos/{id}`
2. 批量编辑：列表勾选多张照片后，选择栏「编辑地点」打开同一个地图弹窗，保存后调用批量地点编辑接口，对选中照片统一写入 `geo` / `location`（覆盖原 EXIF 或地图位置；标记 `location_source="map"`，手动输入经纬度标 `manual`）
3. 地图弹窗支持点击/拖拽 marker、地址搜索、逆地理编码回填可编辑地点文本；支持清除地点/坐标；Google Maps 加载失败时降级为手动地点文本 + 经纬度输入

### 12.3 后端地理能力

- 协议（`app/service/protocols/`）：`ExifExtractorProtocol.extract(content, image_format) -> GeoPoint | None`；`GeocoderProtocol.search(query) / reverse(geo)`
- 基础设施：`PillowExifExtractor`（只依赖 Pillow/pillow-heif，仅 JPEG/HEIC/PNG/WebP 等，不解析 CR2）；`GoogleGeocoder`（`httpx` 异步调用 Google Geocoding API，搜索最多返回 5 条候选，逆地理编码 `language=zh-CN`，默认超时 5 秒可配，失败/超时/未配置 Key 统一降级为空结果且不记录含 Key 的 URL）
- 应用服务：`GeoService` 封装搜索/逆地理编码供 API 与转换管线消费；`ConversionService` 在转换完成后的地点回填为 best-effort，不覆盖已有地点
- 配置：
  - `GOOGLE_MAPS_API_KEY`：浏览器地图 key（HTTP Referrer 限制 prod/test 域名），通过 `GET /api/config`（需登录）下发给前端
  - `GOOGLE_GEOCODING_API_KEY`：服务端 key（限制 Geocoding API），仅容器内使用
- 地图组件加载失败或未配置 key 时降级：前端隐藏地图，保留地点文本输入与手动经纬度输入；逆地理编码失败只保留坐标不阻塞
- API 扩展：
  - `PATCH /api/photos/{id}`：全量更新单张的 `location` / `geo` / `source`（`location` 与 `geo` 均为空时清空地点、坐标与 `location_source`；否则 `source` 必须为 `map` 或 `manual`，`location_source` 随来源更新）
  - `PATCH /api/photos/batch-location`：请求体 `{"ids": [...], "location": str | null, "geo": GeoPoint | null, "source": "map" | "manual" | null}`，对选中照片统一覆盖并原子保存，返回 `updated` 与 `missing`；`ids` 去重，须非空
  - `POST /api/geo/search`（地址→候选地点，最多 5 条）、`POST /api/geo/reverse`（坐标→地点文本）经后端代理 Google Geocoding API
  - `GET /api/config` 返回浏览器地图 Key；`GET /api/photos`、`GET /api/photos/{id}` 返回 `geo`、`location`、`location_source`
  - 上传 `confirm` 保持无地理输入；已有的 `location` 字段为兼容保留，不作为本次地图编辑入口

---

## 13. 照片浏览体验与性能优化方案（规划中，Issue #39）

> 状态：设计方案已确认；23.1–23.5 均已实施，待提交并部署测试环境验证。原 Issue #32 / #35 / #39 统一由 Issue #39 跟踪；搜索能力调整见 Issue #41。
> 本节为规划内容，落地时同步更新第 1 节、第 6 节、第 7 节、第 9 节及相关历史描述。

### 13.1 背景与目标

线上 1200+ 张照片场景暴露出的问题：

- `GET /api/photos?limit=101` 需要顺序生成 202 个 presigned GET URL，当前每次调用都新建 aioboto3 S3 client，线上耗时约 5.3–7.5 秒。
- 欢迎开屏读取收藏明信片后在不足 3 张时会等待首页 100+ 张照片请求，叠加 7 秒超时后明信片区域为空。
- 全部回忆回放会循环拉取全部分页，单地点回放固定截断 12 张；右侧明信片每次切换都直接请求新的 `display_url`，缺少稳定缓存。
- 照片列表每页 100 张，图片加载压力大；足迹总览与照片管理区混在同一页面，选中状态互相独立导致错位。

目标：明确两个页签的职责、给照片列表加分页、让开屏明信片与首页大列表解耦、给足迹总览加懒加载与预取，并通过后端单例客户端 + presigned URL 缓存 + 浏览器缓存降低重复签名和图片请求成本。

### 13.2 前端信息架构与选择模型

- 默认页签为「足迹总览」：只展示统计、地图、全部足迹列表、右侧明信片轮播/详情；不显示照片管理区（照片网格、整理工具栏、分页等）。初始进入总览时只加载地点汇总和总览数据，不预先加载照片列表。
- 第二个页签改名为「足迹卡片」：
  - 提供明确的「全部回忆」选择项和各地点卡片；
  - 点击地点/「全部回忆」即选中对应目标，不再通过再次点击已选地点回到全部回忆；
  - 下方展示对应照片列表，支持查看、编辑、整理、批量操作、下载、删除和分页。
- 两个页签共享同一个选中目标（「全部回忆」或某个地点）：
  - 足迹总览中的选择带入足迹卡片，切换后直接展示同一目标的照片；如果当前卡片列表已经是该目标且仍然有效，复用已有列表，不重复请求；
  - 足迹卡片中的选择同步更新足迹总览，切回总览时直接显示对应地点/全部回忆和轮播；
  - 总览右侧「查看这 X 张照片」按钮只负责切换到足迹卡片并定位到照片区，不再单独维护一套桥接状态；
  - 「未标记地点」只在足迹卡片中可选；在该状态下切到足迹总览时回落到「全部回忆」。
- 上传面板移出照片管理区，两个页签都能从顶部「上传照片」打开；上传完成后刷新地点与总览，若当前在足迹卡片再刷新当前照片列表。
- 移除顶部「查看全部足迹」按钮，统一由足迹卡片的「全部回忆」承担。
- 本阶段隐藏顶部搜索框和搜索按钮并停用前端搜索触发逻辑；后端搜索接口与参数保留，搜索入口、范围和交互由 Issue #41 统一设计。
- 照片转换中轮询仅在足迹卡片可见时刷新照片列表；切到总览后不继续刷新隐藏的照片列表。

### 13.3 后端 presigned URL 与三层缓存

有效期与缓存分为三层：

| 层 | 设计 |
|---|---|
| R2 签名有效期 | 保持现有 `presigned_url_expires_seconds=3600` 秒（1 小时） |
| 后端 presigned URL 缓存 | `R2Client` 内存 LRU，默认 `presigned_url_cache_ttl_seconds=1800` 秒、最多 `presigned_url_cache_max_entries=4096` 条；key 为 `(r2_key, expires_in)` |
| 浏览器缓存 | presigned GET 附带 `ResponseCacheControl="private, max-age=<cache_ttl>"`，`private` 避免共享缓存，`max-age` 不超过缓存窗口并为签名到期留安全余量 |

实现要点：

- `R2Client` 懒加载并复用同一个 aioboto3 S3 client；首次创建加锁，`put` / `delete` / `head` / `get_prefix` / `get` / `get_stream` / `presign_get` / `presign_put` 复用该 client；`get_stream` 结束时只关闭响应 body，不关闭共享 client。
- `bootstrap` 把 `r2_client` 挂到 `app.state`，`main.py` lifespan 关闭时调用 `await r2_client.close()`。
- 缓存窗口按 `min(cache_ttl, expires_in - margin)` 计算，`margin=min(300, expires_in // 4)`；例如 `expires_in=3600` 时缓存 1800 秒、`ResponseCacheControl="private, max-age=1800"`。缓存过期条目按需清除，超出上限按 LRU 淘汰。presigned PUT 不缓存。
- 新增配置项使用 Pydantic Settings 默认值，不新增 Worker Secret；默认值在容器内直接生效。
- 预期效果：同一批照片在缓存窗口内返回稳定 URL，浏览器直接复用已下载的图片；后端重复请求不再重复签名。本地基准中共享 client 生成 200 个 presign 约 0.25 秒，单次新建 client 约 1.56 秒。

### 13.4 API 契约变更（规划）

- `GET /api/photos` 新增可选查询参数 `location_exact: bool = false`：
  - `false` / 省略：保持现有地点子串匹配（大小写不敏感）；
  - `true`：按规范化后的地点文本精确匹配（去除首尾空白后忽略大小写），供足迹总览选中地点时精准拉取。
- `GET /api/photos` 新增响应头 `X-Total-Count`，值为应用全部查询条件后的照片总数；响应体仍为 `{"data": [...]}`，不改变调用方结构。
- 排序保持 `created_at` 升序；`limit` / `offset` 语义不变。`AlbumService` 增加 `count_photos(query)` 供路由写入总数响应头。
- 其他 API 契约不变。

### 13.5 照片列表分页（Issue #35）

- 仅作用于「足迹卡片」的照片列表：默认每页 10 张，可选 10 / 20 / 50 张。
- 前端读取 `X-Total-Count` 计算总页数，渲染紧凑页码（如 `1 … 4 5 [6] 7 8 … 121`），当前页高亮并设置 `aria-current="page"`；保留上一页/下一页和“第 X / Y 页”提示。
- 只要有照片就显示分页栏；只有 1 页时下拉框仍可用、页码与翻页按钮禁用；没有照片时隐藏。
- 切换选中目标（全部回忆/地点）、修改每页数量时回到第 1 页并清空选择；转换中轮询刷新时保留当前页、当前每页数量和选择状态。
- `loadPhotos` 增加请求序号，快速切页时丢弃旧响应，避免旧页面覆盖新页面；删除后的空页回退逻辑保留。
- 排序继续使用 `created_at` 升序。

### 13.6 欢迎开屏明信片（Issue #32）

- 登录成功后的欢迎开屏不再等待首页照片列表，独立发起小请求：
  1. `GET /api/photos?favorite=true&limit=3&offset=0`，取可预览照片，最多 3 张；
  2. 不足 3 张时再请求 `GET /api/photos?limit=6&offset=0`，用未重复的可预览照片补齐。
- 明信片图片优先 `display_url`，没有时才回退 `thumb_url`；保留图片预加载、7 秒兜底超时、「进入我们的相册」手动按钮和会话恢复跳过欢迎开屏的逻辑。
- 首页地点/总览加载与开屏并行启动，但开屏不依赖首页照片列表的 Promise。

### 13.7 足迹总览懒加载与预取（Issue #39）

- 轮播间隔保持 3 秒；首屏只加载 5 张明信片，后续每次追加 5 张。
- 全部回忆：
  - 按全局 `created_at` 升序通过 `limit=5` + `offset` 分页拉取；
  - 过滤不可预览照片；若某一小批不足 5 张可预览照片，继续翻下一小批直到凑够或没有更多数据；
  - 首屏即全局最早的前 5 张可预览照片。
- 单地点：
  - 使用 `location_exact=true` 精确匹配地点，避免前缀相同的地点互相干扰；
  - 保持收藏优先：先按 `favorite=true` 分页加载收藏照片，收藏加载完后再按 `favorite=false` 加载普通照片；
  - 移除原有 12 张上限，与全部回忆一样按 5 张分批加载直到没有更多数据，地点内按 `created_at` 升序。
- 预取策略：
  - 当前幻灯片之后剩余已加载幻灯片不超过 2 张（约 6 秒轮播提前量）时，异步预取下一批 5 张，追加到列表末尾且不重置当前索引；
  - 预取当前之后 1–2 张的 `display_url`（保留小范围引用，浏览器 HTTP 缓存配合稳定 URL 复用）；
  - 正常 3 秒自动轮播不应让用户感知翻页等待。
- 交互与稳定性：
  - 用户快速连续点击超过已加载范围时，触发加载并短暂显示“加载中…”，加载完成后继续；正常自动播放通过提前预取避免等待；
  - 切换地点/视图时递增 token 丢弃旧请求结果；
  - 悬停暂停、聚焦暂停、减少动态效果时暂停自动播放等现有行为保留；
  - 圆点最多显示 12 个，超过 12 张切换为 `当前 / 已加载总数` 进度文字，追加批次后同步更新；批次加载后同步更新圆点、进度和总数显示；
  - 切换目标后仍保留当前照片位置（若已在新加载集合中）。

### 13.8 实施拆分与验证

1. **后端 presigned URL 优化**：`R2Client` 单例、LRU、`ResponseCacheControl`、配置、lifespan 关闭与单测。
2. **欢迎开屏独立请求（#32）**：独立小请求、`display_url`、预加载与超时；Playwright mock 延迟 `/api/photos?limit=101` 验证明信片仍显示。
3. **前端页签职责拆分 + 隐藏搜索**：改名「足迹卡片」、总览隐藏照片区、共享选中目标、上传面板移出、隐藏搜索入口与触发逻辑、移除顶部「查看全部足迹」。
4. **照片列表分页（#35）**：后端 `X-Total-Count` + 前端 10/20/50、页码、重置与请求防竞态。
5. **足迹总览懒加载与预取（#39）**：首屏 5 张、批量 5 张、提前 2 张预取、全部回忆/单地点策略、快速点击加载态与过期请求丢弃。

每一步完成后运行 `ruff`、`mypy`、`pytest`、`node --check`、`npx tsc --noEmit`，并同步更新开发计划与 README；Playwright mock 覆盖开屏延迟、分页、懒加载预取、快速点击和地点切换等场景。

---

## 14. 相关文档

- 开发计划、进度与待办：`docs/development-plan.md`
- 部署、CI/CD 与运维：`docs/deploy.md`
- 架构与协作准则：`.claude/CLAUDE.md`
