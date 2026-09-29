# PiggyVoyager 技术设计文档

> 本文档是项目的工程蓝图，代码实现以此为准。
> 架构准则遵循 `.claude/CLAUDE.md`（DDD 四层 + Protocol-Factory-Infrastructure），代码规范遵循用户全局 `CLAUDE.md`。

---

## 1. 目标与范围

PiggyVoyager 是仅两人使用的私密情侣旅游相册：

- 全球低延迟访问 → 部署 Cloudflare 边缘网络
- 照片持久化存储 → Cloudflare R2
- 简单搜索（关键词 / 地点 / 时间）
- 温馨可爱的前端

**MVP 范围**：上传照片、浏览照片、按关键词/地点/时间搜索、私密登录。元数据编辑、相册分组、批量导入等留待后续迭代。

---

## 2. 关键约束

| 约束 | 说明 | 影响 |
|------|------|------|
| **容器本地磁盘是临时的** | Cloudflare Containers 的本地磁盘在容器停止/重启后数据丢失 | 任何持久数据必须放 R2，**不能**用本地文件或 SQLite 文件 |
| **R2 有原生 S3 API** | R2 兼容 S3，有公开 HTTP 端点 | 容器内可用标准 S3 SDK 直连，无需 outbound handler |
| **无多用户系统** | 仅两人私密访问 | 认证用共享口令，不建注册登录体系 |
| **异步优先** | 全局规范要求异步驱动 | 用 `aioboto3` 访问 R2，避免阻塞事件循环 |

> 结论：元数据与照片都落在 R2 上；容器无状态，可随意伸缩/重启。

---

## 3. 技术选型（已确认）

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 元数据存储 | **R2 JSON 索引** | 无数据库，最简单；两人数千张照片的内存搜索完全够用 |
| 前端 | **静态 HTML + 原生 JS** | 前后端分离但无框架，轻量；由 FastAPI 统一托管 |
| 认证 | **共享口令 + 签名 Cookie** | 简单私有，无状态会话契合容器 |

---

## 4. 整体架构

```
浏览器（静态 HTML + 原生 JS）
        │  HTTP（同源，由 FastAPI 托管）
        ▼
main.py（组合根：FastAPI + lifespan + bootstrap）
        │
        ├── app/api/          接口层：路由、参数校验、认证依赖、响应封装
        │        │ 依赖应用层服务
        │        ▼
        ├── app/service/      应用层：用例编排 + 装配注入
        │        │ 依赖 Protocol
        │        ▼
        ├── app/domain/       领域层：Photo、Album（聚合根）、SearchQuery
        │        ▲ 实现其接口
        ├── app/infrastructure/ 基建层：R2 存储、元数据仓库、Cookie 认证
        │
        └── static/           前端静态资源（HTML/JS/CSS）
```

数据流：

```
上传：浏览器 → POST /api/photos → service → R2（存照片二进制 + 更新 index.json）
浏览：浏览器 → GET /api/photos → service → 内存中的元数据索引 → JSON 响应
取图：浏览器 → GET /api/photos/{id}/content → service → R2 流式回传
搜索：浏览器 → GET /api/photos?keyword=... → service → Album.search() 内存过滤
```

---

## 5. 工程骨架

```
piggyVoyager/
├── main.py                        # 组合根：FastAPI 实例 + lifespan + bootstrap
├── app/
│   ├── __init__.py
│   ├── config.py                  # Settings（Pydantic BaseSettings）
│   ├── api/                       # 接口层（依赖应用层服务，绝不 import infrastructure）
│   │   ├── __init__.py
│   │   ├── deps.py                # 认证依赖 + 服务访问器
│   │   ├── errors.py              # 统一错误响应封装
│   │   ├── routes_auth.py         # 登录/登出/会话
│   │   └── routes_photo.py        # 照片列表/搜索/上传/取图
│   ├── service/                   # 应用层
│   │   ├── __init__.py            # bootstrap() 组合根：手动装配并注入
│   │   ├── protocols/             # 协议定义（typing.Protocol）
│   │   │   ├── __init__.py
│   │   │   ├── photo_storage.py
│   │   │   ├── metadata_repository.py
│   │   │   └── auth.py
│   │   ├── photo_service.py       # PhotoService（上传/取图）
│   │   ├── album_service.py       # AlbumService（列表/搜索）
│   │   └── auth_service.py        # AuthService（登录/校验）
│   ├── domain/                    # 领域层（不依赖任何上层）
│   │   ├── __init__.py
│   │   ├── photo.py               # Photo 值对象（Pydantic）
│   │   ├── album.py               # Album 聚合根 + search()
│   │   └── search_query.py        # SearchQuery 值对象
│   └── infrastructure/            # 基建层（实现协议，不反向引用上层）
│       ├── __init__.py
│       ├── r2_client.py           # R2Client（S3 兼容访问封装，供存储与仓库共享）
│       ├── r2_photo_storage.py    # ConcretePhotoStorage
│       ├── r2_metadata_repository.py  # ConcreteMetadataRepository
│       └── cookie_auth.py         # ConcreteAuth
├── static/                        # 前端静态资源
│   ├── index.html
│   ├── app.js
│   └── style.css
├── tests/                         # 单元测试
├── requirements.txt               # 依赖（版本号搭建时锁定）
└── docs/
    └── design.md
```

### 各层职责

| 层 | 目录 | 职责 |
|----|------|------|
| 接口层 | `app/api/` | 路由、参数校验、认证依赖、响应封装；依赖应用层服务 |
| 应用层 | `app/service/` | 用例编排、装配注入（bootstrap）；不含业务逻辑 |
| 领域层 | `app/domain/` | 业务规则（搜索语义、聚合不变式）；不依赖任何上层 |
| 基建层 | `app/infrastructure/` | R2 读写、Cookie 签名验证；实现 Protocol |

---

## 6. 元数据设计

### 6.1 数据结构

单个照片的元数据（`Photo`）：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | `str`(UUID) | 是 | 照片唯一标识 |
| `r2_key` | `str` | 是 | 照片二进制在 R2 中的 key |
| `filename` | `str` | 是 | 原始文件名 |
| `taken_at` | `datetime` | 否 | 拍摄时间（ISO8601 带时区） |
| `location` | `str \| None` | 否 | 地点（自由文本，如「东京·浅草寺」） |
| `tags` | `list[str]` | 否 | 标签列表 |
| `caption` | `str` | 否 | 备注/说明 |
| `created_at` | `datetime` | 是 | 入库时间 |
| `updated_at` | `datetime` | 是 | 最后修改时间 |

### 6.2 存储格式

元数据以 **单个 JSON 文件** 存于 R2，key 固定为 `index.json`：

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

> 说明：
> - 单文件索引最简单，契合「简单优于复杂」。两人并发写入可忽略。
> - 若未来照片量增长到几万张，可拆分为按年份分片（`index-2024.json` 等），或迁移到 D1。当前不做。

### 6.3 读写策略

- **启动时**：`bootstrap()` 从 R2 拉取 `index.json`，反序列化为 `Album`，注入到 `app.state`。
- **写入时**：修改内存中的 `Album` → 序列化整个 `index.json` → `PUT` 回 R2（R2 单对象 PUT 原子，覆盖即生效）。
- **并发**：进程内用 `asyncio.Lock` 串行化索引写操作，避免两个请求同时写坏索引。

### 6.4 搜索语义

`Album.search(query)` 在内存中过滤，多个条件 **AND** 组合：

| 条件 | 匹配规则 |
|------|---------|
| `keyword` | 大小写不敏感子串匹配 `filename` / `caption` / 任一 `tag` |
| `location` | 大小写不敏感子串匹配 `location` |
| `start` / `end` | `taken_at` 落在 `[start, end]` 区间 |

搜索逻辑放在领域层 `Album`，作为纯函数式的内存过滤，不涉及 IO。

---

## 7. 照片存储设计

- 照片二进制存 R2，key 方案：`photos/{YYYY}/{MM}/{id}.{ext}`（`ext` 取自原始文件后缀）。
- 内容类型（`Content-Type`）存 R2 对象的元数据，取图时透传。
- **取图方式**：后端鉴权通过后，从 R2 流式回传（不暴露公开 R2 URL，保持私密）。
  - 优化项（后续）：改用 R2 预签名 URL 直连，减轻后端带宽，但会短暂暴露 R2 URL，暂不做。

---

## 8. 认证设计

无状态签名 Cookie 方案：

1. 共享口令存于环境变量/Secret（`AUTH_PASSWORD`），不硬编码。
2. 登录：`POST /api/login` 提交口令 → `hmac.compare_digest` 常数时间比较 → 通过则用 `itsdangerous` 签发签名 Cookie。
3. 会话校验：接口层认证依赖解析并验证 Cookie 签名（签名无效即 401）。
4. Cookie 属性：`HttpOnly` + `SameSite=Lax` +（生产）`Secure`。
5. 无服务器端会话存储 → 容器无状态，天然契合 Containers。

依赖：`itsdangerous`（Flask 同源的签名工具，轻量）。

---

## 9. API 设计

所有 `/api/*` 除登录外均需认证（携带会话 Cookie）。

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/login` | 提交 `{password}`，成功设置 Cookie |
| POST | `/api/logout` | 清除 Cookie |
| GET | `/api/session` | 返回 200 表示已登录（前端启动时探测） |

### 照片

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/photos` | 列表；查询参数 `keyword` / `location` / `start` / `end` / `limit` / `offset` |
| GET | `/api/photos/{id}` | 单条元数据 |
| GET | `/api/photos/{id}/content` | 照片二进制（流式，`Content-Type` 透传） |
| POST | `/api/photos` | 上传；`multipart/form-data`：文件 + 元数据字段 |

响应统一为 `{"data": ...}` 或 `{"error": {"code": ..., "message": ...}}`。

---

## 10. 配置设计

`app/config.py` 用 Pydantic `BaseSettings`，字段：

| 字段 | 说明 |
|------|------|
| `R2_ACCOUNT_ID` | Cloudflare 账户 ID |
| `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY` | R2 API Token |
| `R2_BUCKET_NAME` | 照片桶名 |
| `R2_ENDPOINT_URL` | R2 S3 端点，`https://{account_id}.r2.cloudflarestorage.com` |
| `METADATA_INDEX_KEY` | 默认 `index.json` |
| `AUTH_PASSWORD` | 共享口令（Secret） |
| `SESSION_SECRET_KEY` | Cookie 签名密钥（Secret） |

---

## 11. 依赖清单

| 包 | 用途 |
|----|------|
| `fastapi` | Web 框架 |
| `uvicorn` | ASGI 服务器 |
| `aioboto3` | 异步访问 R2（S3 兼容） |
| `itsdangerous` | Cookie 签名 |
| `pydantic` + `pydantic-settings` | 配置与值对象 |
| `python-multipart` | multipart 上传解析 |
| `pytest` + `pytest-asyncio` + `httpx` | 测试 |

> 版本号在实际搭建时用 `pip list --format=freeze` 锁定到 requirements.txt。

---

## 12. 实施里程碑

| 阶段 | 内容 | 产出 |
|------|------|------|
| **M1 骨架** | 目录结构、`config.py`、领域层模型（`Photo`/`Album`/`SearchQuery`）、协议定义 | 可 import 的空骨架 |
| **M2 基建** | `r2_photo_storage`、`r2_metadata_repository`、`cookie_auth` | 通过 UT |
| **M3 应用** | `photo_service`/`album_service`/`auth_service` + `bootstrap()` | 通过 UT |
| **M4 接口+前端** | API 路由、静态页面（登录/浏览/上传/搜索） | 本地跑通 |
| **M5 部署** | Dockerfile、Cloudflare Containers 配置、R2 建桶、Secret 配置 | 上线可用 |

每个阶段完成后运行 `ruff check` + `ruff format --check` + `mypy` + `pytest` 全绿再进入下一阶段。
