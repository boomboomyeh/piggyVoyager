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
- 异步格式转换：保留原图；所有照片异步生成 WebP 预览（长边 ≤ 2560）供前端展示；CR2 额外生成全尺寸 JPEG 标准图
- 批量上传（前端多选 + 自动分批）、单个/批量删除、批量下载 ZIP（用户选择统一格式）
- 元数据仍存 R2 `index.json`，不引入 D1（见第 6 节）

**暂不做**：多用户系统、公开分享、元数据编辑、相册分组、批量导入、真实流式上传。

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
| 取图 | **后端鉴权后从 R2 分块流式回传** | 不暴露 R2 公网地址，保持私密并控制内存占用 |
| 图片转换 | **Pillow + rawpy（LibRaw）+ pillow-heif** | WebP/JPEG 编码、佳能 CR2 解码、HEIC/HEIF 解码 |
| 批量下载 | **标准库 `zipfile` 写入不可 seek 流** | 流式生成 ZIP，不引入额外依赖、不整包缓存在内存 |
| 异步任务 | **容器内单 worker 队列 + 启动恢复** | 单实例约束下无需外部队列；CPU 密集工作在 `asyncio.to_thread` 中执行 |

---

## 4. 整体架构

### 4.1 部署拓扑

```
浏览器
  │  HTTPS
  ▼
Cloudflare Worker（src/index.ts，按环境部署为 piggyvoyager-production / piggyvoyager-test）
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
上传：浏览器 → POST /api/photos（或 /api/photos/batch）→ PhotoService → 校验并写原图到 R2 → 锁内更新 Album 并 PUT index.json（失败则回滚内存并删除照片对象）→ 入队异步转换
转换：ConversionService 队列 → 单 worker → Pillow/rawpy/pillow-heif（to_thread）→ 写 WebP（及 CR2 的 JPEG）→ 锁内更新 Photo 状态与派生 key 并 PUT index.json
列表：浏览器 → GET /api/photos → AlbumService → 内存 Album 搜索/排序 → 切片返回
取图：浏览器 → GET /api/photos/{id}/content?variant=webp|original|jpeg → PhotoService → R2 get_object → 分块 StreamingResponse
删除：浏览器 → DELETE /api/photos/{id} 或 POST /api/photos/batch-delete → 锁内移除元数据并保存索引 → 清理 R2 原图与派生对象
下载：浏览器 → POST /api/photos/download → PhotoService → 逐文件读取 R2 → 标准库 zipfile 流式 ZIP 响应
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
│   │   └── routes_photo.py              # 列表/搜索/上传/元数据/取图
│   ├── service/
│   │   ├── __init__.py                  # 包标识
│   │   ├── protocols/
│   │   │   ├── photo_storage.py         # PhotoStorageProtocol
│   │   │   ├── metadata_repository.py   # MetadataRepositoryProtocol
│   │   │   ├── image_converter.py       # ImageConverterProtocol（格式识别/图像转换）
│   │   │   └── auth.py                  # AuthProtocol
│   │   ├── photo_service.py             # 上传/校验/元数据/取图/删除/批量下载编排
│   │   ├── photo_archive.py             # 批量下载条目规划与流式 ZIP 生成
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
│       ├── r2_client.py                 # R2 S3 客户端封装（get / get_stream / put / delete）
│       ├── r2_photo_storage.py          # PhotoStorageProtocol 实现
│       ├── r2_metadata_repository.py    # MetadataRepositoryProtocol 实现
│       ├── cookie_auth.py               # AuthProtocol 实现
│       └── pillow_image_converter.py    # ImageConverterProtocol 实现（Pillow/rawpy/pillow-heif）
├── static/                              # index.html / app.js / style.css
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
| `taken_at` | `datetime \| None` | 否 | 拍摄时间（ISO8601 必须带时区；naive 时间校验失败返回 422） |
| `location` | `str \| None` | 否 | 地点（自由文本，如「东京·浅草寺」） |
| `tags` | `list[str]` | 否 | 标签列表，默认 `[]` |
| `caption` | `str` | 否 | 备注/说明，默认 `""` |
| `created_at` | `datetime` | 是 | 入库时间（UTC，默认当前时间） |
| `updated_at` | `datetime` | 是 | 最后修改时间（当前无编辑功能，等于创建时间） |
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
      "taken_at": "2024-08-15T10:30:00+09:00",
      "location": "东京·浅草寺",
      "tags": ["旅行", "寺庙"],
      "caption": "第一次一起看和服",
      "created_at": "2026-09-29T00:00:00Z",
      "updated_at": "2026-09-29T00:00:00Z"
    }
  ]
}
```

当前仅支持 `version: 1`；反序列化时校验 `version` 必须为 `1`，否则抛出 `ValueError` 拒绝加载。
新增的 `webp_key`、`jpeg_key`、`processing_status`、`processing_error` 均为可选/有默认值字段，旧索引可平滑加载。

**为什么暂不引入 D1**：两人使用、数千张照片时单个 `index.json` 仅数 MB，查询是内存过滤、写入由单实例 `asyncio.Lock` 串行化；D1 binding 位于 Worker 侧，容器内 FastAPI 需额外代理/HTTP 访问并引入表迁移，复杂度不划算。当照片达到数万张、需要多实例或复杂关系查询时，再通过 `MetadataRepositoryProtocol` 替换为 D1 实现或按年份分片。

### 6.3 读写策略

- **启动时**：`app/bootstrap.py::bootstrap()` 通过 `MetadataRepositoryProtocol.load()` 从 R2 拉取 `index.json`，反序列化为 `Album` 并注入服务
- **写入时**：上传成功后，在进程内 `asyncio.Lock` 保护下更新内存 `Album` 并序列化整个 `index.json` PUT 回 R2（R2 单对象 PUT 原子覆盖）
- **写入失败补偿**：若索引保存失败，从内存 `Album` 回滚该照片并尽力删除已上传的 R2 照片对象（删除失败记录 warning），再抛出原异常
- **并发**：进程内用同一把 `asyncio.Lock` 串行化索引修改与保存（上传、转换状态更新、删除共用）；因索引常驻内存，容器强制单实例
- **删除**：先在锁内从 `Album` 移除并保存索引，再清理 R2 中原图与所有派生对象；转换 worker 写回结果前检查照片是否仍存在，若已删除则清理刚生成的产物
- **排序**：`Album.all()` 按 `taken_at` 升序返回，`taken_at` 为空的照片排在最后

### 6.4 搜索语义

`Album.search(query)` 在内存中过滤，多个条件按 **AND** 组合：

| 条件 | 匹配规则 |
|------|---------|
| `keyword` | 大小写不敏感子串匹配 `filename` / `caption` / 任一 `tag` |
| `location` | 大小写不敏感子串匹配 `location` |
| `start` / `end` | `taken_at` 闭区间 `[start, end]`；`taken_at` 为空的照片不命中；必须带时区，naive 时间返回 422 |

搜索逻辑在领域层 `Album` 中实现，不涉及 IO。

---

## 7. 照片存储设计

- 照片二进制存 R2，key 方案：`photos/{YYYY}/{MM}/{id}.{ext}`（`YYYY`/`MM` 取 `taken_at`，缺失时取上传时的 UTC 时间；`ext` 取自原始文件名后缀，缺失则 `.jpg`）
- `Content-Type` 写入 R2 对象元数据，取图时透传
- **取图**：后端鉴权通过后，`R2Client.get_stream()` 按 64KB 分块异步读取 R2 对象，`StreamingResponse` 流式回传，不暴露公开 R2 URL；流结束/中断时在生成器 `finally` 中释放 S3 客户端连接
- **元数据索引读取**：仍使用一次性的 `R2Client.get()` 全量读入

### 7.1 上传校验

- 允许格式：`jpg/jpeg`、`png`、`webp`、`cr2`、`heif/heic`
- 单文件上限：50MB（`Settings.max_upload_bytes`）
- 后端按文件头魔数识别真实格式（JPEG/PNG/WebP/CR2/HEIF），不信任客户端 `Content-Type` 与扩展名；不支持的格式返回 422，超限返回 413
- 前端同时按 `accept` 与大小做预检提示，但不作为安全边界

### 7.2 异步转换管线

- **对象 key**：原图保留现有 `photos/{YYYY}/{MM}/{id}.{ext}`；WebP 预览 `photos/{YYYY}/{MM}/{id}.webp`；CR2 标准 JPEG `photos/{YYYY}/{MM}/{id}.jpg`
- **产物规格**：
  - WebP 预览：所有格式都生成；长边超过 `webp_max_edge`（默认 2560）等比缩小；`webp_quality` 默认 82
  - CR2 标准 JPEG：全尺寸，`jpeg_quality` 默认 92；HEIF/JPEG/PNG/WebP 不生成 `jpeg_key`
  - 解码时按 EXIF 方向校正（`ImageOps.exif_transpose`）；CR2 使用 `rawpy` + LibRaw 解码（相机白平衡），HEIF 通过 `pillow-heif` 注册 opener 后用 Pillow 解码
- **任务流**：上传先写原图并写入 `processing_status="pending"` 元数据，然后入队；后台单 worker 处理，状态 `pending → processing → ready/failed`；CPU 密集转换通过 `asyncio.to_thread` 执行，保证事件循环可响应
- **启动恢复**：容器启动加载索引后，把 `pending` / `processing` 状态的旧照片重新入队（照片原图仍在 R2，可重算）
- **失败处理**：转换异常时状态置为 `failed` 并记录 `processing_error`（截断保存），不删除原图，前端可展示失败状态
- **向后兼容**：已有照片没有 `webp_key`/`jpeg_key`，缺省 `processing_status="ready"`；不自动重处理，前端回退原图

---

## 8. 认证设计

无状态签名 Cookie 方案：

1. 共享口令与签名密钥分别通过 `AUTH_PASSWORD`、`SESSION_SECRET_KEY` 配置
2. 登录：`POST /api/login` 提交 `{password}` → `hmac.compare_digest` 常数时间比较 → 通过则用 `itsdangerous.URLSafeTimedSerializer` 签发带时间戳的签名 Cookie
3. 会话校验：`app/api/deps.py::get_current_session` 解析 Cookie，验证签名与有效期（`max_age=session_max_age_seconds`，默认 7 天）
4. Cookie 属性：`HttpOnly` + `SameSite=Lax` + `Secure`（由 `COOKIE_SECURE` 控制，线上双环境为 `true`）+ `Max-Age=session_max_age_seconds`
5. 登出：`POST /api/logout` 清除 Cookie，不要求已登录（幂等）
6. 需要认证的接口：`/api/session` 与 `/api/photos/*`（全部由路由依赖校验）；`/api/login`、`/api/logout` 不需要认证

---

## 9. API 设计

### 9.1 认证

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| POST | `/api/login` | 否 | 提交 `{"password": "..."}`；成功设置 Cookie 并返回 `{"data": {"authenticated": true}}`；错误返回 401 |
| POST | `/api/logout` | 否 | 清除 Cookie，返回 `{"data": {"authenticated": false}}` |
| GET | `/api/session` | 是 | 返回 200 `{"data": {"authenticated": true}}`；未登录 401 |

### 9.2 照片

| 方法 | 路径 | 需认证 | 说明 |
|------|------|--------|------|
| GET | `/api/photos` | 是 | 列表/搜索；查询参数：`keyword`、`location`、`start`（ISO8601 datetime）、`end`（ISO8601 datetime）、`limit`（默认 100）、`offset`（默认 0）；按 `taken_at` 升序返回列表（`{"data": [...]}`） |
| GET | `/api/photos/{id}` | 是 | 单条元数据；不存在返回 404 |
| GET | `/api/photos/{id}/content` | 是 | 照片二进制流式返回并透传 `Content-Type`；查询参数 `variant=original`（默认）\| `webp` \| `jpeg`；对应版本不存在返回 404 |
| POST | `/api/photos` | 是 | 单文件上传，`multipart/form-data`：`file`（必填）；`taken_at`（可选 ISO8601 带时区 datetime）；`location`（可选）；`tags`（可选，逗号分隔字符串）；`caption`（可选，默认空字符串）；格式/大小校验失败返回 422/413；成功返回 201 + `{"data": Photo}`（初始 `processing_status="pending"`） |
| POST | `/api/photos/batch` | 是 | 批量上传，`multipart/form-data`：`files`（多个文件，必填）；其余元数据字段同单文件上传，应用于本批全部文件；返回 201 + `{"data": {"photos": [Photo, ...], "errors": [{"filename", "code", "message"}, ...]}}`（逐文件结果，部分成功不整体回滚） |
| DELETE | `/api/photos/{id}` | 是 | 删除单张照片：移除元数据并清理 R2 原图及所有派生对象；不存在返回 404；返回 `{"data": {"deleted": true}}` |
| POST | `/api/photos/batch-delete` | 是 | 批量删除，JSON `{"ids": ["uuid", ...]}`；返回 `{"data": {"deleted": ["uuid", ...], "missing": ["uuid", ...]}}` |
| POST | `/api/photos/download` | 是 | 批量下载 ZIP，JSON `{"ids": ["uuid", ...], "format": "original" \| "webp" \| "jpeg"}`；流式返回 `application/zip`；`jpeg` 对无标准图的照片回退原图，`webp` 未生成时回退原图；ZIP 内文件名按格式调整后缀并去重；无有效照片返回 404 |

### 9.3 响应与错误格式

- 成功响应：`{"data": ...}`
- 业务/校验错误：`{"error": {"code": "...", "message": "..."}}`
  - 状态码映射：401 → `unauthorized`，404 → `not_found`，405 → `method_not_allowed`，413 → `payload_too_large`，422 → `validation_error`，其他 HTTPException → `error`
  - 未捕获异常统一返回 500：`{"error": {"code": "internal_error", "message": "服务器内部错误"}}`（堆栈只记录在服务端日志）
- 统一错误处理器覆盖 FastAPI/Starlette `HTTPException`（含未知路由 404、方法不允许 405）、请求校验错误与兜底 500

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

> 线上 Worker 当前通过 `src/index.ts` 转发 `R2_ACCOUNT_ID`、`R2_BUCKET_NAME`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`AUTH_PASSWORD`、`SESSION_SECRET_KEY`、`COOKIE_SECURE`；
> `R2_ENDPOINT_URL`、`METADATA_INDEX_KEY`、`SESSION_MAX_AGE_SECONDS` 在线上使用默认值，如需自定义需同时在 `src/index.ts` 的 `Env` 与 `envVars` 中转发。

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

开发/测试依赖（`requirements-dev.txt`）：

| 包 | 用途 |
|----|------|
| `pytest` / `pytest-asyncio` / `httpx` | 单元测试 |
| `ruff` / `mypy` | 静态检查与类型检查 |

部署相关（`package.json`）：`@cloudflare/containers` / `wrangler` / `typescript`。

---

## 12. 相关文档

- 开发计划、进度与待办：`docs/development-plan.md`
- 部署、CI/CD 与运维：`docs/deploy.md`
- 架构与协作准则：`.claude/CLAUDE.md`
