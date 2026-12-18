# PiggyVoyager 开发计划与进度

> 本文档维护项目的开发里程碑、任务勾选、执行情况与待办事项。
> 项目设计与架构见 `docs/design.md`；部署与运维见 `docs/deploy.md`；架构与协作准则见 `.claude/CLAUDE.md`。
>
> **维护约定**：每次提交对应一个开发步骤，提交后同步更新本文件的任务勾选、执行情况列与 README 中的进度指针。

---

## 当前状态（2026-12-18）

- 线上生产：https://piggyvoyager.app （Worker `piggyvoyager-production`，R2 桶 `piggyvoyager-photos`）
- 线上测试：https://test.piggyvoyager.app （Worker `piggyvoyager-test`，R2 桶 `piggyvoyager-photos-test`）
- 长期分支：`develop`（测试，自动部署 CD Test）、`main`（生产，自动部署 CD Production）
- 当前开发分支：`feat/album-enhancements`（基于 `develop`，M9 相册功能优化已完成，待 push/PR/测试环境验证）
- 最近发布：M8 已合并 `develop`（`2ec2246`）并在测试环境验证；`main` 仍为 `18c5b89`（M7），M8 与 M9 一起择机发布生产
- 质量门禁：`ruff check .`、`ruff format --check .`、`mypy app main.py`、`pytest`（当前 95 passed）、`npx tsc --noEmit`
- 依赖已锁定：`requirements.txt` 加入 `pillow==13.0.0`、`pillow-heif==1.9.0`、`rawpy==0.28.0`（`numpy==2.5.5` 为 rawpy 依赖）

---

## 里程碑总览

| 阶段 | 内容 | 状态 | 说明 |
|------|------|------|------|
| M1 | 项目骨架：目录结构、配置、领域模型、Protocol | ✅ 已完成 | 2026-09-24 |
| M2 | 基础设施：R2 照片存储、R2 元数据仓库、Cookie 认证 | ✅ 已完成 | 2026-09-29 |
| M3 | 应用层：Photo/Album/Auth Service + 组合根 | ✅ 已完成 | 2026-09-29 |
| M4 | 接口层 + 静态前端：登录/上传/浏览/搜索 | ✅ 已完成 | 2026-09-29 |
| M5 | 首次上线：Dockerfile + Cloudflare Workers/Containers | ✅ 已完成 | 2026-09-29 首次部署，2026-12-18 修复线上登录 500 |
| M6 | 双环境与 CI/CD：production/test、自定义域名、GitHub Actions、分支保护 | ✅ 已完成 | 2026-12-18 |
| M7 | 架构与文档整理：组合根迁移、流式取图、会话过期、文档拆分、observability | ✅ 已完成 | 2026-12-18 经 PR #3 → `develop`、PR #4 → `main` 发布上线 |
| M8 | 待办修复与工程加固：Backlog 清理（时间时区、错误格式、前端交互、上传一致性、工程配置） | ✅ 已完成 | 2026-12-18 合并 `develop`（`2ec2246`）并在测试环境验证 |
| M9 | 相册功能优化：上传校验、异步格式转换（WebP/CR2→JPEG）、批量上传/下载、删除 | ✅ 已完成 | 2026-12-18 在 `feat/album-enhancements` 完成 6 步，95 passed + tsc 通过，待合并测试环境验证 |

---

## M1–M7 完成记录（摘要）

- [x] M1–M4 MVP 应用（上传、浏览、关键词搜索、私密登录）
- [x] 线上登录 500 修复：`bootstrap()` 注入 `app.state.settings`
- [x] 双环境拆分：`wrangler.jsonc` 的 `env.production` / `env.test`
- [x] 自定义域名：`piggyvoyager.app` / `test.piggyvoyager.app`
- [x] 独立 R2 桶与独立 Secret（每环境 4 个）
- [x] GitHub Actions：`ci.yml`（PR static-check/test）、`cd-prod.yml`、`cd-test.yml`
- [x] Ruleset：`Main Protection`（仅 merge commit）、`Develop Protection`（仅 rebase）、`CODEOWNERS`
- [x] 清理旧顶层 Worker 及其 Container 应用
- [x] M7 架构整理与文档拆分完成并发布生产（PR #3/#4，`main` = `18c5b89`）
- [x] 测试环境验证 observability 日志可见

---

## M7 架构与文档整理（已完成，分支 `feat/observability` 已合并删除）

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 7.1 | 组合根迁移到 `app/bootstrap.py`，`app/service/__init__.py` 仅保留包标识 | ✅ 已完成 | 新增 `app/bootstrap.py`；`main.py` 改从 `app.bootstrap` 导入；测试改为 `tests/test_bootstrap.py` |
| 7.2 | 流式取图：R2 分块读取 + `StreamingResponse` | ✅ 已完成 | `R2Client.get_stream()` 64KB 分块，生成器 `finally` 释放连接；协议/存储/服务/路由/测试同步 |
| 7.3 | 会话过期：默认 7 天可配置 | ✅ 已完成 | `Settings.session_max_age_seconds=604800`（`SESSION_MAX_AGE_SECONDS`）；`CookieAuth.loads(max_age=...)` 与 `set_cookie(max_age=...)` 同步；补过期测试 |
| 7.4 | 拆分并重写文档：`design.md` 只留设计；新建 `development-plan.md`；重写 `CLAUDE.md`、`deploy.md`、`README.md` | ✅ 已完成 | `design.md` 只留设计；新建 `development-plan.md`；`CLAUDE.md`/`deploy.md`/`README.md` 按实际结构重写；`.env.example` 补可选配置 |
| 7.5 | 双环境启用 `observability.enabled`（Worker/Container 日志采集） | ✅ 已完成 | `wrangler.jsonc` 的 production/test 环境均加 `observability: { enabled: true }`；`--dry-run` 校验通过 |
| 7.6 | `package.json` 脚本显式 `--env` 等小配置 | ✅ 已完成 | `dev` → `wrangler dev --env test`；`deploy:test`/`deploy:prod` 显式环境，移除裸 `deploy` |

---

## M8 待办修复与工程加固（当前分支 `feat/backlog-fixes`）

已确认的实现选择：naive datetime 拒绝并返回 422；上传索引保存失败时回滚内存并删除 R2 照片；前端采用页码分页；范围包含全部 7 项。

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 8.1 | 时间时区校验：naive datetime 拒绝（422），补 UT | ✅ 已完成 | 新增领域类型 `AwareDatetime`（`Photo.taken_at`、`SearchQuery.start/end`、接口 Query/Form 共用）；naive 输入返回 422；补 Query/上传/搜索 UT |
| 8.2 | 统一错误格式：Starlette 404/405 与未捕获 500 统一 JSON | ✅ 已完成 | `errors.py` 改注册 StarletteHTTPException（含 405 映射）并增加兜底 500 处理器（记录日志、返回通用错误）；补未知路由/405/500 UT |
| 8.3 | 索引 `version` 校验 | ✅ 已完成 | `deserialize_album` 校验 `version == 1`，不匹配/缺失抛 `ValueError`；补 UT |
| 8.4 | 上传一致性：索引保存失败回滚内存并删除 R2 照片 | ✅ 已完成 | 协议/客户端/存储新增 `delete`/`delete_photo`；`Album.remove`；保存失败时移除内存照片并尽力删除 R2 对象、失败记 warning；补 UT |
| 8.5 | AlbumService 统一列表/分页职责 | ✅ 已完成 | 新增 `AlbumService.list_photos(query, limit, offset)`，路由改用该方法；补分页 UT |
| 8.6 | 前端交互与分页：登录错误展示、上传/登出提示、placeholder、页码分页 | ✅ 已完成 | `api()` 401 时保留后端 message（登录失败显示「口令错误」）；上传/登出/列表错误提示；搜索 placeholder 改为关键词；新增每页 100 张的上一页/下一页页码分页（多取 1 条判断是否有下一页） |
| 8.7 | 工程配置：依赖拆分与显式 `botocore`、Dockerfile 非 root、CI 增加 TS 检查 | ✅ 已完成 | 拆分 `requirements.txt`（运行时，显式 `botocore==1.40.61`）与 `requirements-dev.txt`；Dockerfile 使用 `appuser`（UID 10001）；`src/index.ts` 通过 `declare global Cloudflare.Env` 补齐类型；CI `static-check` 增加 `npx tsc --noEmit`；补 Cookie 属性与分页 UT |

---

## M9 相册功能优化（当前分支 `feat/album-enhancements`）

已确认的规格与实现选择（详见 `docs/design.md`）：

- 上传白名单：`jpg/jpeg/png/webp/cr2/heif(heic)`，单文件最大 50MB，后端按魔数校验
- 转换产物：保留原图；所有照片异步生成 WebP 预览（长边 ≤ 2560）；CR2 额外生成全尺寸 JPEG；旧照片默认 `ready`、前端回退原图
- 异步转换：容器内单 worker 队列 + `asyncio.to_thread`；状态 `pending/processing/ready/failed`；启动时恢复未完成任务
- 批量上传：后端 `POST /api/photos/batch` 多文件 + 前端按总大小自动分批（避开 Cloudflare ~100MB 请求上限）
- 批量下载：`POST /api/photos/download` 流式 ZIP；整批统一选 `original/webp/jpeg`；普通照片无标准 JPEG 时回退原图
- 删除：单个 `DELETE /api/photos/{id}` + 批量 `POST /api/photos/batch-delete`，前端勾选删除，清理元数据与全部 R2 对象
- 元数据存储：继续使用 R2 `index.json`（不引入 D1；D1/分片评估阈值记入后续迭代）

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 9.1 | 依赖锁定与基础模型：锁定 Pillow/rawpy/pillow-heif 版本；`Settings` 上传/转换参数；`Photo` 增加派生 key 与状态字段；存储协议补原图字节读取 | ✅ 已完成 | `requirements.txt` 锁定 `pillow==13.0.0`、`pillow-heif==1.9.0`、`rawpy==0.28.0`；`Settings` 增加上传/转换参数；`Photo` 增加 `webp_key/jpeg_key/processing_status/processing_error`（旧索引默认 `ready`）；`PhotoStorageProtocol.read_photo` 补齐；补 UT |
| 9.2 | 上传校验 + 异步转换管线：魔数校验器；Pillow/rawpy/pillow-heif 转换器；ConversionService 队列/worker/启动恢复；`content?variant=`；补 UT | ✅ 已完成 | 新增 `domain/image_format.py`（魔数识别/校验/错误类型）；`PillowImageConverter`（WebP 缩放/alpha/EXIF、CR2→JPEG+WebP、HEIF 解码）；`ConversionService` 队列/单 worker/启动恢复/失败状态/删除回滚；`PhotoService` 校验上传、入队转换、`variant` 取图；bootstrap/main 启停 worker；补 UT |
| 9.3 | 批量上传：`POST /api/photos/batch`（逐文件结果）+ 前端多选、预检、自动分批、处理中轮询；补 UT | ✅ 已完成 | 新增批量上传接口（逐文件成功/失败结果）；前端支持 `multiple` 多选、格式/50MB 预检、按 80MB/20 个自动分批、上传状态提示、转换中占位与 3 秒轮询、WebP 预览展示；补 UT |
| 9.4 | 删除能力：单个/批量删除接口 + 前端勾选确认 + R2 全对象清理 + 转换竞态处理；补 UT | ✅ 已完成 | `PhotoService.delete_photos` 锁内移除元数据并保存、锁外清理原图与派生对象（失败记 warning，保存失败回滚内存）；新增 `DELETE /api/photos/{id}` 与 `POST /api/photos/batch-delete`；前端勾选/全选、单张与批量删除确认；转换 worker 写回前检查照片存在性并在删除竞态时清理产物；补 UT |
| 9.5 | 批量下载：流式 ZIP 接口（格式选择与回退、文件名去重）+ 前端勾选与格式选择；补测试 | ✅ 已完成 | 新增 `photo_archive.py`（ZIP 内文件名按格式转换并去重、webp/jpeg 缺失时回退原图、标准库 `zipfile` 写不可 seek 流）+ `POST /api/photos/download`；前端批量下载栏统一格式选择（原图/WebP/标准 JPEG）并下载 ZIP；补 UT |
| 9.6 | 文档同步与收尾：更新 design/deploy/README/development-plan；全量质量门禁；测试环境验证 | ✅ 已完成 | `design.md`、`deploy.md`、`README.md`、`CLAUDE.md` 同步 M9 结构/功能/依赖；全量 ruff/format/mypy/pytest（95 passed）/tsc 通过；Docker 镜像构建验证 Linux 依赖；测试环境验证待合并后执行 |

---

## 待办与已知问题（Backlog）

以下问题来自 2026-12-18 的代码/文档一致性 Review，作为 M8 候选任务池；具体排期与拆解确认后同步到 M8 任务表：

### 功能与契约
- [x] **naive/aware 时间比较导致 500**：通过 `AwareDatetime` 拒绝 naive 时间并返回 422（M8.1 已完成）
- [x] **统一错误格式未覆盖所有出口**：已覆盖 Starlette 404/405 与兜底 500（M8.2 已完成）
- [x] **前端交互**（M8.6 已完成）：
  - [x] 登录失败 401 展示后端 `error.message`
  - [x] 上传/登出/列表错误提示
  - [x] 搜索 placeholder 改为「搜索关键词...」
  - [x] 列表页码分页（每页 100 张，上一页/下一页）
  - [ ] 前端地点/时间筛选、`taken_at` 上传留待后续迭代
- [x] **上传一致性**：索引保存失败时回滚内存并尽力删除已上传 R2 对象（M8.4 已完成）
- [x] **索引版本校验**：`R2MetadataRepository.deserialize_album` 仅接受 `version: 1`（M8.3 已完成）
- [x] **AlbumService 职责**：已统一提供 `search()` 与 `list_photos(query, limit, offset)`（M8.5 已完成）

### 工程与配置
- [x] 拆分运行依赖与开发依赖并显式声明 `botocore`（M8.7 已完成）
- [x] `Dockerfile` 使用非 root 用户 `appuser`（M8.7 已完成）
- [x] CI 增加 TypeScript 类型检查 `npx tsc --noEmit`（M8.7 已完成）
- [x] `.env.prod` / `.env.test` 使用说明已写入 `docs/deploy.md`；本地 `.env.test` 文件头已修正（M8 文档阶段已完成）
- [x] 补充测试：location/start/end 搜索、`taken_at` 上传、Cookie 属性、未知路由/405/500 错误格式、索引 version/保存失败分支、分页（M8 各步骤已完成）

---

## 后续迭代方向

- 元数据编辑
- 相册分组
- 批量导入
- 前端地点/时间筛选、时间字段上传
- 回滚流程完善（release tag 规范、`workflow_dispatch inputs.ref` 使用文档化）
- 元数据存储评估：当照片达到数万张、需要多实例或复杂关系查询时，通过 `MetadataRepositoryProtocol` 迁移 D1 或按年份分片 `index.json`
- 图片格式扩展：Live Photo（HEIC/JPEG + MOV）、ProRAW DNG、GIF 动图等按需评估
