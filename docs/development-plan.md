# PiggyVoyager 开发计划与进度

> 本文档维护项目的开发里程碑、任务勾选、执行情况与待办事项。
> 项目设计与架构见 `docs/design.md`；部署与运维见 `docs/deploy.md`；架构与协作准则见 `.claude/CLAUDE.md`。
>
> **维护约定**：每次提交对应一个开发步骤，提交后同步更新本文件的任务勾选、执行情况列与 README 中的进度指针。

---

## 当前状态（2026-12-21）

- 线上生产：https://piggyvoyager.app （Worker `piggyvoyager-production`，R2 桶 `piggyvoyager-photos`）
- 线上测试：https://test.piggyvoyager.app （Worker `piggyvoyager-test`，R2 桶 `piggyvoyager-photos-test`）
- 长期分支：`develop`（测试，自动部署 CD Test）、`main`（生产，自动部署 CD Production）
- 当前开发分支：`feat/36-batch-metadata`（M25 / Issue #36 统一批量编辑已提交 `646f7be`；M26 / Issue #38 隐藏照片同分支开发中）
- 最近发布：`main` 已发布至 `9f67bce`；PR #23 将 M8–M22 发布生产（2026-12-20），PR #25/#26 与 PR #27/#28 修复容器环境变量同步并支持 Secret 变更后自动重启容器
- 线上修复（2026-12-20）：生产 `GOOGLE_MAPS_API_KEY` 更新为 GCP 有效 Key，地图恢复正常；Worker 每次请求通过 DO RPC 同步 `envVars` 与指纹，Secret 变更后下一次请求自动重启容器并加载新环境
- 生产历史数据导入（2026-12-21）：`E:\Photo` 下 1207 张 CR2 已全部串行导入并完成转换，地点全部回填；详见「生产数据导入记录」
- 方案设计（2026-12-21）：完成 M23「照片浏览体验与性能优化」设计，合并原 Issue #32/#35/#39 到 Issue #39；搜索相关改动单列专题 Issue #41（本阶段仅隐藏搜索入口）；设计见 `docs/design.md` 第 13 节
- 实施进度（2026-12-21）：M23 全部完成（PR #42 与修复 PR #43 合并 `develop` 并完成测试环境验证，Issue #39 已关闭）；M24 Issue #37 回到顶部按钮已完成（PR #44 合并 `develop`，测试环境验证通过，Issue #37 已关闭）；M11 / Issue #8 阶段 1 上传进度已完成（PR #45 合并 `develop`，测试环境验证通过）；M25 / Issue #36 统一批量编辑已提交；M26 / Issue #38 隐藏照片代码与本地 Playwright 验证完成，与 #36 一起提交 PR 到 `develop`
- 待规划大功能：M11 批量上传优化后续阶段（Issue #8，阶段 1 已完成）；M25 / #36 统一批量编辑；拍摄时间字段与前端时间交互（Issue #24）；搜索专题（Issue #41）
- 测试环境已验证：M12 地理信息（地图加载、地理接口、EXIF 自动定位）；M13 TOTP 两步登录（`totp_enabled=True`）、安全响应头、扫描路径边缘拦截（`/docs`、`/key.json` 等均为 404）；M14 前端页面（测试环境返回 M14 资源，`/manifest.webmanifest` 200 且为 `application/manifest+json`，图标 200）
- 生产已验证（2026-12-20/21）：新密码 + TOTP 登录成功；生产地图瓦片正常（Console 无 `InvalidKey`）；1207 张 CR2 上传、转换与地点回填全部成功
- M14 本地验证：Headless Chrome 390×844 / 1440×1000 渲染与交互检查通过（无横向溢出；旅行足迹、照片网格、整理模式、下载弹窗、上传面板、灯箱、地点底部抽屉与固定操作栏正常）；manifest/icons、HEIC MIME、静态资源响应与安全头校验通过
- M15 本地验证：Headless Chrome 390×844 / 1440×1000 验证通过——统计（地点/照片/时间跨度/未标记）、地图照片图钉、全部足迹列表、选中足迹明信片慢速回放（自动切换/圆点）、「查看这组照片」筛选、地图不可用列表兜底、卡片/总览来回切换，无横向溢出与控制台异常
- M16 本地验证：Headless Chrome 390×844 / 1440×1000 验证通过——默认足迹总览、清新配色与自托管字体（站酷快乐体 + Nunito）、按缩放级别聚合/拆分（世界视角聚合为「2 个足迹」、放大后拆分为独立图钉、点击聚合放大拆分）、图钉随缩放尺寸变化（56px → 74px → 84px）、明信片图钉/叠放/胶带/角标、选中同步、地图不可用兜底，无横向溢出与控制台异常
- M17 本地验证：Playwright + mock API 验证通过——全部回忆分页拉取/单地点切换、开屏动画时长与跳过、欢迎明信片桌面/移动端布局、单只桌宠漫游/点击/拖拽/移动端隐藏/reduced-motion；图标尺寸校验与资源替换完成
- 测试环境已知待观察项：旧照片不回填 WebP（保持现状，前端显示占位不加载原图）；M14 的 iPhone Safari 真机「添加到主屏幕」/standalone/安全区仍待人工确认（清单见 `docs/deploy.md` 5.5）
- 质量门禁：`ruff check .`、`ruff format --check .`、`mypy app main.py`、`pytest`（当前 183 passed）、`npx tsc --noEmit`、`node --check static/*.js`
- 依赖已锁定：`requirements.txt` 加入 `pillow==13.0.0`、`pillow-heif==1.9.0`、`rawpy==0.28.0`（`numpy==2.5.5` 为 rawpy 依赖）、`httpx==0.28.1`（Google Geocoding 请求）、`pyotp==2.12.5`（TOTP）
- R2 CORS 已配置：测试桶 `piggyvoyager-photos-test` 允许 `https://test.piggyvoyager.app` + localhost；生产桶 `piggyvoyager-photos` 允许 `https://piggyvoyager.app`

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
| M9 | 相册功能优化：上传校验、异步格式转换（WebP/CR2→JPEG）、批量上传/下载、删除 | ✅ 已完成 | 2026-12-18 经 PR #6 合并 `develop`（`342cc07`）并部署测试环境 |
| M10 | 前端体验与传输链路优化：两级 WebP、presigned URL 直连上传/下载、多格式下载、格式筛选 | ✅ 已完成 | 2026-12-18 经 PR #7 合并 `develop`（`90e9d13`）并部署测试环境，端到端验证通过 |
| M11 | 批量上传优化：上传进度、单文件队列、幂等确认、暂存清理、大文件分片续传 | 🔄 进行中（阶段 1 已完成） | GitHub Issue #8，已拆分 6 个阶段；阶段 1 上传进度与阶段反馈已随 PR #45 合并并完成测试环境验证，后续阶段待排期 |
| M12 | 地图选点与地理信息自动填充：iPhone EXIF GPS 自动读取 + 佳能 web 上传 Google 地图选点/逆地理编码 | ✅ 已完成 | 12.1–12.6 已完成，PR #10 合并 `develop` 并部署测试环境验证；设计见 `docs/design.md` 第 12 节 |
| M13 | 双因素认证：TOTP Authenticator（避免国外短信不可用）+ 安全加固 | ✅ 已完成 | 13.1–13.3 已完成，已合并 `develop` 并部署测试环境验证；见「M13」章节 |
| M14 | 前端风格、UI/UX 优化、iOS 手机端适配与 PWA 主屏幕 | ✅ 已完成 | PR #15 合并 `develop`（`ca21310`）并部署测试环境验证；iPhone 真机 PWA 确认清单见 `docs/deploy.md` 5.5 |
| M15 | 足迹总览：地图照片图钉、统计与选中足迹明信片回放 | ✅ 已完成 | PR #16 合并 `develop`（`9da1333`）并部署测试环境验证；见「M15」章节 |
| M16 | 清新视觉与足迹总览优化：配色/字体、默认总览、缩放聚合、明信片图钉 | ✅ 已完成 | PR #17 合并 `develop`（`0f51991`）并部署测试环境验证；见「M16」章节 |
| M17 | 时间戳统一与前端交互优化：created_at 统一、全部回忆回放、开屏动画、单只桌宠 | ✅ 已完成 | 2026-12-20 经 PR #18 rebase 合并 `develop`（`a2671a3`）；17.1–17.4 全部完成，已随 PR #23 发布生产；见「M17」章节 |
| M18 | 体验修复与收藏：品牌图标统一、欢迎开屏按钮、全部回忆卡片对齐、信息编辑、收藏与展示优先 | ✅ 已完成 | 随 PR #19 合并 `develop`；含 18.1–18.5；见「M18」章节 |
| M19 | 首屏预取与即时交互：开屏/首页数据复用、关键图片预取、收藏与编辑乐观更新 | ✅ 已完成 | 经 PR #20 合并 `develop`（`8dabf02`）；含 19.1–19.3；见「M19」章节 |
| M20 | 碎碎念、心情与地图搜索联动：字段语义、24 个 SVG 心情单选、搜索自动联想与候选选择 | ✅ 已完成 | 经 PR #20 合并 `develop`（`f3b03a7`）；含 20.1–20.3；见「M20」章节 |
| M21 | 测试环境反馈修复：搜索候选布局、iOS 收藏心形 SVG、卡片心情展示、焦虑文案 | ✅ 已完成 | PR #21 合并 `develop`（`b3f6a4a`）；心情图标修复 PR #22（`19aa79a`）；随 PR #23 发布生产（2026-12-20）；见「M21」章节 |
| M23 | 照片浏览体验与性能优化：页签职责拆分、开屏明信片、分页、总览懒加载与 presigned URL 缓存 | ✅ 已完成 | 合并 Issue #32/#35/#39 至 Issue #39；搜索专题见 Issue #41；PR #42/#43 合并 `develop` 并完成测试环境验证；设计见 `docs/design.md` 第 13 节 |
| M24 | 回到顶部按钮（Issue #37）：滚动阈值显示、平滑/即时滚动、桌宠与移动端选择栏避让 | ✅ 已完成 | PR #44 合并 `develop` 并完成测试环境验证，Issue #37 已关闭 |
| M25 | 统一批量编辑与批量上传元数据（Issue #36） | 🔄 实施中 | 统一批量更新接口与多选三态编辑弹窗；本地验证完成（commit `646f7be`），待与 #38 一起提交 PR 验证 |
| M26 | 隐藏照片与隐藏照片入口（Issue #38） | 🔄 实施中 | `Photo.hidden`、默认过滤、单张/批量隐藏恢复与隐藏照片视图；本地验证完成，待与 #36 一起提交 PR 验证 |

> PR #23 标题为「发布 M8–M22 到生产环境」；计划表未单列 M22 章节，发布前的心情图标修复记录在 M21 执行情况中。

---

## M1–M7 完成记录（摘要）

- [x] M1–M4 MVP 应用（上传、浏览、关键词搜索、私密登录）
- [x] 线上登录 500 修复：`bootstrap()` 注入 `app.state.settings`
- [x] 双环境拆分：`wrangler.jsonc` 的 `env.production` / `env.test`
- [x] 自定义域名：`piggyvoyager.app` / `test.piggyvoyager.app`
- [x] 独立 R2 桶与独立 Secret（M6 时每环境 4 个；M12 后每环境 6 个，增加 Google Maps/Geocoding Key）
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

## M8 待办修复与工程加固（已完成，分支 `feat/backlog-fixes` 已合并删除）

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

## M9 相册功能优化（已完成，分支 `feat/album-enhancements` 已合并删除）

已确认的规格与实现选择（详见 `docs/design.md`）：

- 上传白名单：`jpg/jpeg/png/webp/cr2/heif(heic)`，单文件最大 50MB，后端按魔数校验
- 转换产物：保留原图；所有照片异步生成 WebP 预览（M9 初始规格为长边 ≤ 2560，M10 调整为浏览图 2048、缩略图 480 两级 WebP）；CR2 额外生成全尺寸 JPEG；旧照片默认 `ready`、前端回退原图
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
| 9.6 | 文档同步与收尾：更新 design/deploy/README/development-plan；全量质量门禁；测试环境验证 | ✅ 已完成 | `design.md`、`deploy.md`、`README.md`、`CLAUDE.md` 同步 M9 结构/功能/依赖；全量 ruff/format/mypy/pytest（95 passed）/tsc 通过；Docker 镜像构建验证 Linux 依赖；已随 PR #6 部署测试环境验证 |

---

## M10 前端体验与传输链路优化（已完成，PR #7 合并 `develop` 并部署测试环境验证）

用户反馈与需求记录（2026-12-18，M9 测试环境验证后）：

1. **前端只加载 WebP；下载时才选择格式（可多选，默认原图）**
   - 前端展示只使用 WebP 文件，不再回退加载原始大图
   - 下载格式在下载时选择，支持多选（待确认多选语义：一次下载多个格式版本，还是按批次/每张选择），默认原图
   - 非 CR2 格式：选择「原图」或「CR2 对应格式」都只下载原图；标准 JPEG 仅 CR2 有独立产物
   - **明确不做旧照片回填**：历史照片（M9 前上传）不需要回填 WebP，不做启动自动重处理或数据迁移，仅新上传照片生成 WebP
2. **区分缩略图与浏览图（不同 WebP 分辨率）**
   - 网格列表使用缩略图 WebP（例如长边 400–512，质量降低），减少首屏加载数据量
   - 点击放大/查看详情时再加载浏览图 WebP（例如长边 2048–2560），必要时懒加载
   - `Photo` 元数据需新增缩略图 key（如 `thumb_key` 或 `webp_thumb_key`），转换管线生成两级 WebP，前端卡片使用缩略图、预览层使用浏览图
3. **上传/下载绕过容器中转：后端只负责签名，前端直连 R2**
   - 现状：上传经浏览器 → Worker → Container → R2；下载经 Container 读 R2 后回传，占用容器带宽且慢
   - 调研结论（Cloudflare R2 官方文档）：
     - R2 支持 S3 **Presigned URL**：`GET` / `HEAD` / `PUT` / `DELETE`，有效期 1 秒–7 天，由服务端用 S3 SDK（`aioboto3`）本地签名，无需与 R2 通信；**不支持 presigned POST 表单上传**
     - 浏览器直连必须配置 **Bucket CORS**：`AllowedOrigins` 为 `https://piggyvoyager.app`、`https://test.piggyvoyager.app`（本地可加 localhost），`AllowedMethods` 按需 `PUT/GET/HEAD`，`AllowedHeaders` 包含 `Content-Type`，可 `ExposeHeaders: ETag`；presigned URL 仅支持 S3 API 域名 `https://<account_id>.r2.cloudflarestorage.com`，不能配合自定义域名使用
     - 直传推荐流程：前端先请求后端鉴权后的 `presign` 接口（校验元数据/大小/Content-Type）→ 后端生成指定 key 的 presigned PUT URL（签名可绑定 `Content-Type`）→ 前端 `PUT` 直传 R2 → 前端调用确认接口写入照片元数据并触发异步转换；后端确认时可 HEAD 校验大小、读取文件头魔数校验格式
     - 限制：presigned PUT 无法像 POST policy 那样强制 `content-length-range`，需在确认阶段校验 `HEAD Content-Length` 并删除超限/非法对象（credential 仅两人使用，风险可控）；过期 URL 返回 403 `ExpiredRequest` 且不带 CORS 响应头
     - 下载：后端按请求返回各照片/格式的 presigned GET URL（可设置 `response-content-disposition` 文件名），前端直接下载或用 `fetch` 获取后在前端打包 ZIP（如 `fflate`）；这样彻底使用前端带宽与 R2 边缘网络
     - 展示图性能：列表接口可直接返回 thumb/display WebP 的 presigned GET URL 让 `<img>` 直连 R2；注意 presigned URL 每次签名变化会影响浏览器缓存命中，可设置较长 TTL 或使用稳定签名窗口策略
     - 需配置：两个 R2 桶（生产/测试）添加 CORS 策略；后端新增 presigned URL 生成能力（R2Client 基于 aioboto3 `generate_presigned_url`）；上传/确认/转换流程改造与测试
4. **R2 JSON 索引与 `list_photos` 类型筛选（调研/决策记录，暂不开发）**
   - 结论：R2 是对象存储，技术上可以存放任意多个 JSON 对象（如按年份分片、轻量列表索引 + 详情索引），但当前项目只维护单个 `index.json`（`METADATA_INDEX_KEY`），暂无多索引实现
   - 当前阶段不引入多索引/D1：`list_photos` 慢的瓶颈是图片经容器中转和大分辨率资源，不是 JSON 索引；内存 `Album` 过滤数千张照片成本极低，多索引只会增加同步与一致性成本
   - 后续若要支持类型筛选，建议在单索引模型上扩展（不新增 R2 索引对象）：
     - `Photo` 增加 `source_format`（`jpeg/png/webp/cr2/heif`），上传时持久化；旧照片无此字段，是否从文件名推断或标记 `unknown` 待定
     - `SearchQuery` / `Album.search` 支持 `format`（可选 `processing_status`）过滤，`GET /api/photos?format=cr2...`，前端增加格式筛选控件
     - 配合 M10 的缩略图/浏览图两级 WebP + presigned URL 直连 R2 提升前端访问速度
   - 未来拆分索引的触发条件：照片达到数万张、单文件加载/每次 PUT 序列化成为瓶颈、或需要多实例/复杂查询时，再通过 `MetadataRepositoryProtocol` 替换为分片索引或 D1

已确认的实现选择：两级 WebP（缩略 480px/q75 + 浏览 2048px/q82）；旧照片不回填 WebP，前端无 WebP 时显示占位不加载原图；下载格式多选时每张照片按勾选格式各出一份（非 CR2 标准 JPEG 回退原图并去重）；本轮包含 `source_format` 类型筛选。

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 10.1 | 两级 WebP 与元数据扩展：`thumb_key`/`source_format` 字段、缩略/浏览/预签名配置、转换器与转换服务生成缩略图 | ✅ 已完成 | `Settings` 新增 `thumb_max_edge=480`、`thumb_quality=75`、`presigned_url_expires_seconds=3600`，`webp_max_edge` 默认改 2048；`Photo` 新增 `thumb_key`/`source_format`；`ConversionResult` 增加 `thumb`，转换服务生成 `*.thumb.webp`；补 UT |
| 10.2 | R2 presigned 直传：`R2Client` presign/head/prefix；上传 presign + confirm 接口与魔数/大小校验 | ✅ 已完成 | `R2Client` 新增 `presign_get`/`presign_put`/`head`/`get_prefix`（aioboto3 异步签名）；`PhotoStorageProtocol`/Fake 同步；`PhotoService.presign_uploads`/`confirm_upload`（校验 key/大小/魔数，失败删除对象、索引失败回滚）；新增 `POST /api/photos/presign` 与 `/api/photos/confirm`；补 UT |
| 10.3 | R2 presigned 直链与筛选：列表返回缩略/浏览图 presigned URL；下载多格式链接接口；`format` 筛选 | ✅ 已完成 | 列表/详情返回 `thumb_url`/`display_url` presigned GET URL；`PhotoService.create_download_links` + `POST /api/photos/download-links`（多格式、同图同 key 去重、回退原图）；`Photo.source_format` + `SearchQuery.source_format` + `GET /api/photos?format=`；补 UT |
| 10.4 | 前端适配：网格缩略图直连、灯箱浏览图、旧图占位、多格式下载（前端 ZIP）、直传上传、格式筛选 UI | ✅ 已完成 | 网格只加载 `thumb_url`（直连 R2），点击打开灯箱加载 `display_url`；旧/无 WebP 照片显示占位不加载原图；上传改为 presign → 直传 R2 → confirm；下载改为多格式勾选（原图/WebP/标准 JPEG）→ presigned GET 直连 + `static/zip.js` 前端生成 ZIP；新增格式筛选下拉框；`node --check` 与客户端 ZIP 单测通过 |
| 10.5 | 文档同步、R2 CORS 配置说明与最终验证 | ✅ 已完成 | `design.md`/`deploy.md`/`README.md`/`CLAUDE.md` 同步 M10 结构与 API/直连/CORS 说明；两个 R2 桶 CORS 已配置（测试含 test 域名+localhost，生产含 prod 域名）；ruff/format/mypy/pytest（110 passed）/tsc/node check 全绿 |

---

## M11 批量上传优化（进行中，Issue #8）

> 详细阶段与验收标准见 GitHub Issue：https://github.com/boomboomyeh/piggyVoyager/issues/8

### 阶段清单

| 阶段 | 内容 | 状态 |
|---|---|---|
| 阶段 1 | 前端上传进度与阶段反馈（XHR 字节进度、总体/单文件状态） | ✅ 已完成（PR #45，测试环境验证通过） |
| 阶段 2 | 后端批量确认与幂等 confirm（批量校验、一次保存索引、重复确认幂等） | ⏳ 待实施 |
| 阶段 3 | 前端单文件任务队列、并发限制、超时与重试 | ⏳ 待实施 |
| 阶段 4 | 暂存前缀与孤儿对象治理（CopyObject + R2 Lifecycle） | ⏳ 待实施 |
| 阶段 5 | 大文件分片续传（R2 Multipart + IndexedDB） | ⏳ 待实施 |
| 阶段 6 | 服务端转换状态可视化与弱网全链路验收 | ⏳ 待实施 |

**阶段 1 执行情况（2026-12-21）**：
- `static/index.html` 上传面板新增 `#upload-progress`：阶段/数量摘要、`role="progressbar"` 总体进度条与字节/百分比、单文件状态列表。
- `static/app.js` 将 R2 PUT 由 `fetch` 改为 `XMLHttpRequest`，通过 `xhr.upload.onprogress` 更新单文件与总体字节进度；保留既有 20 个 / 80MB 批次流程；单文件状态覆盖等待、上传中 x%、已上传等待保存、保存中、已完成、失败；预签名错误、上传失败、确认失败与中断均落到对应文件并保留错误信息；关闭/重新选择文件/退出登录时清理进度状态与 rAF。
- `static/style.css` 增加上传进度条、摘要与文件状态列表样式，适配移动端。
- 验证：`node --check static/app.js`、`npx tsc --noEmit`、`git diff --check` 通过；Playwright mock（XHR PUT 慢速响应）验证两个文件上传期间总体进度从 0%→30%→62%→99%→100%、单文件状态由上传中到已上传等待保存再到保存中、完成后进度区域隐藏；失败文件保持面板显示 `上传失败 (500)` 状态与错误文本；关闭重开面板后进度状态已清理。

---

## M12 地图选点与地理信息自动填充（已完成，PR #10 合并 `develop` 并部署测试环境验证）

目标：为照片补充地理位置信息，支持苹果手机 EXIF 自动读取与佳能相机 Web 端地图选点。

已确认的设计决策（更新：上传阶段完全无感，不展示地图/地点步骤）：

- **上传阶段**：仅后端自动解析苹果照片 EXIF GPS 并静默回填 `geo`/`location`；佳能 CR2 等无 GPS 照片正常入库，不要求用户在上传时选点
- **上传后编辑**：单张照片可点击「编辑地点」；列表勾选多张后支持批量编辑地点，共用地图选点弹窗
- **地图服务**：Google Maps JS API（地图展示/点击/拖拽 marker + 地址搜索）；脚本加载失败（如大陆网络不可达）降级为手动输入地点文本与经纬度
- **逆地理编码**：后端 Google Geocoding API（服务端 key）；地图选点、地址搜索和 EXIF 自动提取共用 `GoogleGeocoder`
- **位置来源与覆盖**：EXIF 自动填入标记 `exif`；地图选点保存标记 `map`（手动输入经纬度标记 `manual`）；手动编辑直接覆盖选中照片的原有位置；支持清空地点/坐标
- **上传表单**：移除现有「地点」文本输入框（只保留文件/碎碎念/心情，M20 统一文案），保持上传无感；CR2 不解析 EXIF GPS，后续地图编辑补录
- **地点文本语言**：逆地理编码自动填充使用 `language=zh-CN`，用户可手动改写
- **本轮范围**：上传 EXIF 自动填充 + 上传后单张/批量地点编辑；**不包含** EXIF 拍摄时间（后续见 Issue #24；`taken_at` 字段已在 M17 移除）
- **数据模型**：`Photo` 增加 `geo: GeoPoint | None`（lat/lng 校验）、`location_source: exif|map|manual`；`location` 保持可读地点文本
- **接口**：`GET /api/config`（鉴权，返回浏览器地图 key）、`POST /api/geo/search` / `POST /api/geo/reverse`（后端 Google 代理）、`PATCH /api/photos/{id}`、`PATCH /api/photos/batch-location`（批量地点编辑）；`confirm` 不承载地图选点；`GET /api/photos` 返回 `geo`/`location`/`location_source`
- **配置**：`GOOGLE_MAPS_API_KEY`（浏览器 key，HTTP Referrer 限制 prod/test 域名）、`GOOGLE_GEOCODING_API_KEY`（服务端 key，限制 Geocoding API）；需启用 Maps JavaScript API + Geocoding API，未配置时前端地图隐藏/仅手动输入

计划任务：

| # | 任务 | 状态 |
|---|------|------|
| 12.1 | 领域与元数据：`GeoPoint`、`Photo.geo`/`location_source`、`Settings` Google key、`GET /api/config` | ✅ 已完成 |
| 12.2 | EXIF GPS 自动提取：`ExifExtractorProtocol` + Pillow/pillow-heif 实现，转换管线静默写入 `geo`/`location`、失败不阻塞 | ✅ 已完成（12.3 接入逆地理编码回填 `location`） |
| 12.3 | 后端地理服务：`GoogleGeocoder`（search/reverse，超时/失败降级）与 `/api/geo/search`、`/api/geo/reverse` 端点 | ✅ 已完成 |
| 12.4 | 地点编辑接口：`PATCH /api/photos/{id}` 与 `PATCH /api/photos/batch-location`（坐标/文本校验、来源标记、更新索引） | ✅ 已完成 |
| 12.5 | 前端地图弹窗与单张/批量编辑：照片/灯箱编辑入口、勾选后批量「编辑地点」、Google Maps 组件、手动坐标降级、清除地点 | ✅ 已完成 |
| 12.6 | 测试与文档同步：EXIF/geocoder/批量编辑 UT、部署文档（Google Key 配置）、`docs/design.md`/README 更新 | ✅ 已完成 |

## M13 双因素认证与安全加固（已完成，PR #13 合并 `develop` 并部署测试环境验证）

- 目标：登录增加 TOTP 第二因素，同时加固公网暴露面
- 已确认决策：
  - 两人共享同一个 `TOTP_SECRET`（Worker Secret）
  - 使用 `pyotp` 实现 RFC 6238（TOTP），未配置 secret 时关闭 TOTP 保持本地兼容
  - v1 不做备用恢复码，忘记验证器时通过更新 `TOTP_SECRET` 恢复
  - 登录改为两步：密码通过后签发短时待验证 Cookie，再提交 6 位动态码换取正式会话 Cookie
  - 防重放：内存记录最近已用时间片；登录失败按客户端 IP 做滑动窗口限流

| # | 任务 | 状态 |
|---|------|------|
| 13.1 | 安全加固：Worker 路径白名单、关闭 FastAPI 文档、安全响应头、API no-store、登录失败限流 | ✅ 已完成 |
| 13.2 | TOTP 后端：`pyotp`、`TOTP_SECRET` 配置、两步登录接口、防重放、前端第二步输入 | ✅ 已完成 |
| 13.3 | 部署与验证：Worker Secret 配置、测试环境部署与日志/安全头验证、文档同步 | ✅ 已完成（`TOTP_SECRET` 已配置，测试环境验证通过） |

## M14 前端风格、UI/UX 优化、iOS 适配与 PWA（已完成，PR #15 合并 `develop` 并部署测试环境验证）

目标：把应用中心拉回「我和女朋友一起保存、查看、探索旅行照片」的核心目的；提升视觉、移动端体验与 iOS Safari/主屏幕适配。

已确认决策：

- 保留 FastAPI + 静态 HTML/CSS/JS 架构，不迁移 React/Cloudflare Pages
- 首要叙事是「世界各地的旅行照片/地点足迹」；缩略图与照片详情是必须但次要的载体
- 主界面不常驻显示下载格式选择；原图/WebP/标准 JPEG 仅在下载流程中选择
- 支持 iPhone「添加到主屏幕」后以 standalone 方式打开（manifest、apple-touch-icon、meta、Worker 白名单）
- 视觉方向：旅行手账/明信片质感，暖纸色 + 墨色 + 莓红主色，保持情侣相册的温暖感；先使用 frontend-design review 结论修正对比度、字号、触控与信息层级

| # | 任务 | 状态 |
|---|------|------|
| 14.1 | 信息架构与旅行足迹首页：`GET /api/places` 地点聚合、关键词匹配地点、`unplaced` 筛选；前端地点卡片首页与地点视角，移除 Header 技术性格式筛选 | ✅ 已完成 |
| 14.2 | 设计系统、iOS 基础与 PWA 壳：颜色/字号/间距 token、对比度、`viewport-fit=cover`/safe-area/`100dvh`、16px 表单、manifest/icons/apple meta/theme-color、Worker 白名单 | ✅ 已完成 |
| 14.3 | 照片浏览与灯箱：响应式网格、缩略/详情层级、卡片触控、选择栏吸底、灯箱上一张/下一张与滑动/键盘、焦点管理 | ✅ 已完成 |
| 14.4 | 下载弹窗与整理模式：移除主页面常驻格式选择，下载弹窗承载原图/WebP/标准 JPEG 选项与说明 | ✅ 已完成 |
| 14.5 | 上传、地点弹窗移动端与反馈：HEIC MIME、上传选项与状态、toast、地点弹窗全屏/底部抽屉与固定操作栏 | ✅ 已完成 |
| 14.6 | 验证与文档：桌面/手机/iOS Safari、PWA 添加到主屏幕、质量门禁与文档同步 | ✅ 自动化校验与文档同步完成；iPhone 真机/PWA 待测试环境部署后确认 |

验证记录（2026-12-19）：

- 质量门禁：`ruff check .`、`ruff format --check .`、`mypy app main.py`、`pytest`（176 passed）、`npx tsc --noEmit`、`node --check static/app.js`、`node --check static/zip.js` 全部通过
- PWA/静态校验：manifest 为 standalone、`start_url`/`scope` 为 `/`、主题色 `#A83257`；icons 尺寸 192/512/180/32 校验通过；HTML 包含 `viewport-fit=cover`、`theme-color`、apple meta、manifest/apple-touch-icon、HEIC MIME accept；静态请求 `/manifest.webmanifest` 返回 `application/manifest+json`，图标与静态资源均返回 200 且带安全头
- 页面渲染（Headless Chrome，390×844 移动视口与 1440×1000 桌面视口）：无横向溢出与控制台异常；旅行足迹首页、两列照片网格、整理模式与吸底选择栏、下载弹窗、上传面板、灯箱、地点底部抽屉与固定操作栏均通过布局/可见性检查
- 待人工确认：部署测试环境后，用 iPhone Safari 打开 `https://test.piggyvoyager.app`，「分享 → 添加到主屏幕」确认主屏幕图标、standalone 窗口与安全区展示

## M15 足迹总览（已完成，PR #16 合并 `develop`）

目标：参考「去过的地方」统计 + 地图照片图钉 / 选中足迹明信片回放的体验，把现有旅行足迹从卡片升级为可浏览、可互动的总览。

已确认决策与实现：

- **聚合口径不变**：沿用现有地点文本精确聚合（`_normalized_location` 仅做 `strip` 与空串归一），不做文本相似度或坐标聚类；坐标仅用于组内平均定位与地图图钉。
- **入口**：「我们的旅行足迹」标题区增加 `卡片 / 足迹总览` 切换；M15 初始默认仍是卡片（M16 已调整为默认进入足迹总览），不改变现有照片流、搜索和整理逻辑。
- **统计区**：复用现有 `/api/places` 计算并展示「地点 / 照片 / 时间跨度 / 未标记照片」，不虚构国家/城市/心情。
- **地图与图钉**：复用 Google Maps Key，使用浅色暖纸地图样式；每个有坐标的地点显示封面照片图钉 + 照片数量角标；无坐标地点与地图不可用场景统一显示「全部足迹」列表兜底；点击图钉/列表项选中足迹并同步高亮。
- **明信片详情**：桌面端地图在左、详情在右；手机端详情在地图下方并自动滚动到可见位置。选中足迹后通过 `GET /api/photos?location=...` 拉取该地点照片（客户端按文本精确匹配），每 3 秒淡入回放下一张，支持圆点/前后切换；鼠标悬停、键盘聚焦或 `prefers-reduced-motion` 时暂停自动播放；显示地点、日期范围、照片数量与当前照片备注；「查看这 N 张照片」切回卡片并筛选主照片流。
- **范围约束**：v1 不引入 Trip/路线数据模型、不做多日行程标题与描述；不新增后端接口或数据库结构。地图不可用时降级为统计 + 全部足迹列表 + 明信片详情。
- **本地验证**：Headless Chrome 390×844 / 1440×1000 注入模拟地图桩验证图钉、统计、全部足迹列表、自动回放、图钉切换、「查看这组照片」筛选和地图不可用兜底；质量门禁全部通过。

## M16 清新视觉与足迹总览优化（已完成，PR #17 合并 `develop` 并部署测试环境验证）

目标：把预览确认的清新卡通配色与圆润字体应用到正式前端，并修正足迹总览的默认视图、地图缩放聚合与图钉样式。

已确认决策与实现：

- **配色与字体**：采用 `assets` 插画提取的雾青/奶油蓝/草地绿/奶油黄/腮红粉/蜜桃珊瑚色系；中文统一使用自托管站酷快乐体（正文 400、按钮 500、标题大字号），数字/日期/英文标签使用自托管 Nunito；字体与 OFL 许可证位于 `static/fonts/`。
- **默认总览**：「我们的旅行足迹」切换顺序改为 `足迹总览 | 卡片`，登录/首次进入默认选中足迹总览；卡片视图保留。
- **地图缩放聚合**：按当前缩放级别和屏幕像素距离聚合地点（聚合数字 = 地点数量），低缩放叠放展示、放大自动拆分；点击聚合标记 `fitBounds` 放大到该组；选中地点在聚合中保持选中态。
- **图钉随缩放变化**：单地点图钉按缩放级别分档调整尺寸（世界视角小、城市视角大，手机端整体略小）；聚合标记同样随比例尺微调。
- **明信片图钉**：拍立得白边相纸、叠放层次、奶油黄/奶油蓝胶带、蜜桃珊瑚数量角标、白纸条标签与图钉圆点；选中态上浮并显示天蓝描边；聚合标记使用叠放圆照片 + 数量角标 +「N 个足迹」标签。
- **边缘路径**：Worker 路径白名单新增 `/fonts/` 放行；地图不可用/未定位地点继续由「全部足迹」列表兜底。
- **本地验证**：Headless Chrome 390×844 / 1440×1000 验证默认总览、字体加载、聚合/拆分与尺寸变化、聚合点击、图钉切换、明信片回放和兜底；质量门禁全部通过。

## M17 时间戳统一与前端交互优化（已完成，PR #18 合并 `develop`）

已确认决策：

- **统一时间戳**：移除未填充的 `taken_at` 字段，全站统一使用上传/入库时间 `created_at`（必须带时区）；照片列表/搜索/地点摘要均按 `created_at`。
- **全部回忆**：足迹总览默认未选足迹时按 `created_at` 从早到晚顺序播放全部照片，标题「全部回忆」；选中足迹后切回单地点回放，并提供回到全部回忆入口。
- **开屏动画**：登录前短动画（<1 秒）后自动进入登录表单，每次加载；登录成功后动态读取最新 2–3 张照片（内容先随机/占位）；不保留随机掉进一段回忆按钮。
- **桌宠**：保留一只；移除预览中的 GIF 切换/重新放置/隐藏选项；手机端默认不展示；自由走动 + 推荐互动（点击气泡/动作、拖拽、空闲待机等）。

| # | 任务 | 状态 |
|---|------|------|
| 17.1 | 时间戳统一：移除 `taken_at`，排序/搜索/地点摘要/前端展示统一 `created_at`，更新测试与文档 | ✅ 已完成 |
| 17.2 | 全部回忆：未选足迹默认顺序播放全部照片 | ✅ 已完成 |
| 17.3 | 开屏动画：登录前短过渡 + 登录后最新照片 | ✅ 已完成 |
| 17.4 | 桌宠：单只自由走动与互动，移动端隐藏 | ✅ 已完成 |

**17.2 执行情况**：
- 足迹总览默认选中「全部回忆」：不自动选中首个足迹；按 `created_at` 从早到晚分页拉取全部可预览照片顺序播放。
- 详情显示整体时间跨度、总照片数与「查看全部照片」；全部回忆长列表超过 12 张时用 `当前 / 总数` 进度替代圆点，避免渲染大量圆点。
- 足迹列表顶部新增「全部回忆」入口，选中足迹后仍可随时切回；切换/刷新时保留当前照片位置；「查看全部照片」进入卡片视图并展示全量照片。
- 本地通过 Node 语法检查、TypeScript 类型检查与 Playwright + mock API 验证（105 张跨 2 地点、分页拉取、全部回忆/单地点切换、进度与圆点切换、查看全部照片）。

**17.3 执行情况**：
- 登录前开屏使用 `static/mascots/IMG_3992.gif`（约 0.72s），与 `/api/session` 并行，结束后按登录态进入登录表单或应用；每次页面加载都会播放，点击/按键可跳过。
- 登录成功或 TOTP 完成后显示欢迎开屏：标题「世界很大，我们的小小足迹。」+ 最多 3 张明信片照片（优先收藏，后续 M19 复用首页结果）；图片预加载完成后显示「进入我们的相册」按钮；已有会话自动登录跳过欢迎开屏（M18/M19 更新）。
- 支持 `prefers-reduced-motion`：缩短停留时间并关闭开屏动画；开屏期间锁定页面滚动。
- Worker 路径白名单新增 `/mascots/`；复制 `assets/IMG_3992.gif` 到 `static/mascots/`。
- 本地 Playwright + mock API 验证：登录前开屏时长/跳过、登录后随机明信片、会话恢复流程、桌面/移动端布局、reduced-motion 行为。

**17.4 执行情况**：
- 登录后显示单只桌宠，默认 `static/mascots/IMG_3975.gif`（小摩托）；无切换/重新放置/隐藏控件；窄屏（≤760px）或触屏设备自动隐藏。
- 自由漫游（随机目的地、移动方向水平翻转、停留间隔）；点击随机台词 + 反应 GIF + 爱心；支持拖拽换位置；页面不可见时暂停；`prefers-reduced-motion` 下停止漫游和 GIF 切换，仅保留点击台词。
- 反应 GIF 复制到 `static/mascots/`（IMG_3976 / IMG_3987 / IMG_3992 / IMG_3982 / IMG_3989），登录后空闲时预加载。
- 本地 Playwright + mock API 验证：自由移动及方向翻转、点击反应与 GIF 恢复、拖拽、移动端隐藏/恢复桌面显示、reduced-motion 行为。
- Issue #33 修复：空闲 5 秒未主动点击时自动切换到新的 GIF 并短暂显示台词/爱心，新 GIF 保持到下一次 5 秒切换；手动点击仍按反应 GIF 约 1.9 秒后回到基础 GIF；点击/拖拽重置空闲计时，页面隐藏取消计时，`prefers-reduced-motion` 下不自动互动；反应 GIF 扩充至 12 个、台词扩充至 40 条；点击漫游中的桌宠会冻结在当前视觉位置，点击后等待反应结束（约 1.9 秒）再继续漫游。

---

## M18 体验修复与收藏（已完成，随 PR #19 合并）

| # | 任务 | 状态 |
|---|------|------|
| 18.1 | 品牌图标统一：登录页/顶栏 🐷 emoji 替换为 `/icons/icon-192.png` | ✅ 已完成 |
| 18.2 | 欢迎开屏：仅登录成功后展示，图片预加载完成后显示「进入我们的相册」按钮；会话自动登录跳过欢迎开屏 | ✅ 已完成 |
| 18.3 | 足迹总览：全部足迹列表使用等宽网格卡片，统一尺寸与文本省略 | ✅ 已完成 |
| 18.4 | 信息编辑：单选编辑地点/碎碎念/心情（M18 初版文案为备注/标签，M20 统一改名）；多选保留批量改地点；多选支持批量收藏/取消收藏 | ✅ 已完成 |
| 18.5 | 收藏：`Photo.favorite`、单张/批量收藏 API、卡片与灯箱收藏交互；开屏/地点封面/图钉/单地点回放收藏优先 | ✅ 已完成 |

**执行情况**：
- 后端：`Photo.favorite` 默认 `false` 兼容旧索引；`SearchQuery.favorite` 与 `GET /api/photos?favorite=true|false`；`PATCH /api/photos/{id}` 支持地点/碎碎念/心情/收藏部分更新（省略字段不变，显式清空地点需同时传 `location=null`、`geo=null`、`source=null`）；新增 `PATCH /api/photos/batch-favorite`；地点封面优先选择收藏照片。
- 前端：登录页与顶栏使用品牌图标；欢迎开屏等待图片预加载完成并显示手动进入按钮，收藏照片优先入卡；全部足迹卡片等宽；「编辑信息」弹窗支持碎碎念与心情（M20 统一文案）；照片卡片与灯箱收藏按钮、多选批量收藏/取消收藏；单地点明信片回放收藏优先；「全部回忆」仍按 `created_at` 升序。
- 验证：后端测试 183 passed；Playwright + mock API 验证登录/会话恢复、开屏按钮与图片加载、收藏优先、卡片尺寸、信息编辑、批量收藏与移动端布局。

---

## M19 首屏预取与即时交互（已完成，分支 `feat/splash-prefetch-instant-ui`）

| # | 任务 | 状态 |
|---|------|------|
| 19.1 | 开屏与首页数据复用：欢迎开屏不足 3 张收藏时复用首页照片结果，避免重复请求 | ✅ 已完成 |
| 19.2 | 关键图片预取与会话恢复提前加载：前 4 个地点封面 + 首页前 8 张缩略图；`/api/session` 成功后立即在登录前过渡下方启动首页加载 | ✅ 已完成 |
| 19.3 | 收藏/编辑乐观更新：局部 DOM 更新、失败回滚、后台防抖刷新 `/api/places`，不再全量重绘照片网格 | ✅ 已完成 |

**执行情况**：
- `startHomeLoad()` 统一启动 `/api/places` 与照片第一页；`prefetchHomeCriticalImages()` 预加载关键图片并保持引用；`checkSession()` 认证成功后通过 `showApp({ hideSplash: false })` 在过渡期间提前启动首页加载。
- 收藏（单张/批量）、编辑信息、批量改地点均在提交前立即更新本地照片状态与对应卡片/灯箱 DOM；请求失败回滚并 toast 提示；成功后 250ms 防抖静默刷新地点汇总，不再 `await loadPhotos(...)`。
- 本地 Playwright + mock API（PATCH 人为延迟 600ms）验证：点击收藏 1ms 内更新且卡片/图片 DOM 节点复用，编辑信息立即关闭弹窗并更新备注，失败时正确回滚；会话恢复在 720ms 过渡期间已发起首页数据请求。

---

## M20 碎碎念、心情与地图搜索联动（已完成，分支 `feat/splash-prefetch-instant-ui`）

| # | 任务 | 状态 |
|---|------|------|
| 20.1 | UI 字段与文案：备注/标签改为碎碎念/心情，覆盖上传、编辑、搜索与空状态 | ✅ 已完成 |
| 20.2 | 心情选择器：23 个预设 + 自定义，24 个 SVG，4×6 单选网格，兼容旧标签 | ✅ 已完成 |
| 20.3 | 地图搜索联动：350ms 防抖输入联想、明显候选列表、加载/空/错误状态、选择后回填地点与坐标 | ✅ 已完成 |

**执行情况**：
- 生成 `static/moods/mood-01.svg`–`mood-23.svg` 与 `mood-custom.svg`，严格按 23 个约定名称与顺序；Worker 白名单新增 `/moods/`。
- 上传面板与编辑弹窗共用单选心情组件：预设点选可取消，自定义展开输入框（30 字上限）；旧多标签未修改时保持原数据。
- 地图搜索新增输入防抖（≥2 字，350ms），保留 Enter/搜索按钮；结果区显示加载中/无结果/错误；点击候选填充地点、经纬度并移动地图与 marker。
- 本地 Playwright + mock API 验证：桌面/移动端 4×6 网格、预设与自定义切换、旧多标签保留、仅改碎碎念不改心情、地图候选自动出现与选择回填。

---

## M21 测试环境反馈修复（已完成，PR #21 合并 `develop`；含心情图标修复 PR #22）

| # | 任务 | 状态 |
|---|------|------|
| 21.1 | 地图搜索候选在弹窗中被 flex 压缩隐藏 | ✅ 已完成 |
| 21.2 | iOS 上收藏心形被 Emoji 渲染成红色 | ✅ 已完成 |
| 21.3 | 照片卡片显示心情 &「焦躁」改名「焦虑」 | ✅ 已完成 |

**执行情况**：
- 地图搜索：`.location-modal-card .modal-body > * { flex-shrink: 0; }`，搜索结果容器不再被压缩；桌面与 390px 移动端均完整显示候选按钮。
- 收藏图标：新增 `heartIcon()` 内联 SVG（`fill/stroke: currentColor`），替换卡片、灯箱和开屏角标的 `♥/♡` 字符，避免 iOS Color Emoji 覆盖主题色。
- 卡片心情：在碎碎念下方显示 `photo-mood-row`（22px 心情图标 + 名称），自定义心情使用 `mood-custom.svg`；编辑保存后局部即时更新。
- 预设「焦躁」改为「焦虑」，同步更新 SVG `aria-label`。
- 本地 Playwright + mock API 验证：桌面/移动端搜索结果完整可见并可点击回填；SVG 心形使用主题色；卡片心情展示与保存后即时更新正常。
- 卡片心情图标尺寸修复：主图样式由 `.photo-card img` 收窄为 `.photo-card .photo-media-image`，避免 100% 宽度规则覆盖 `.photo-card .photo-mood-icon`（22px / 移动端 20px）；同步将 JS 图片更新选择器改为 `.photo-media-image`。

---

## M23 照片浏览体验与性能优化（规划中，Issue #39，合并 #32 / #35）

目标：解决 1200+ 张照片场景下的首屏/总览加载慢、开屏明信片为空、列表一百条过重和页签选中错位问题。原 Issue #32（开屏明信片）、#35（列表分页）、#39（总览预览缓存）合并到总 Issue #39 跟踪；搜索相关能力另开专题 Issue #41，本阶段仅隐藏搜索入口与前端触发逻辑。详细设计见 `docs/design.md` 第 13 节。

### 决策记录

- **页签职责**：默认「足迹总览」只浏览地图/全部足迹/右侧明信片，不显示照片管理区；「卡片」改名「足迹卡片」，维护「全部回忆」+ 地点选择与照片查看/编辑。
- **选择模型**：两个页签共享同一选中目标（全部回忆或地点）；总览选择带入足迹卡片并复用已加载列表，卡片选择同步总览；未标记地点仅卡片可选，切总览回落到全部回忆；「查看这 X 张照片」只负责切页和定位。
- **上传与搜索**：上传面板移出照片区，两个页签都可打开；本阶段隐藏顶部搜索框/按钮并停用前端触发，后端搜索能力保留（Issue #41）。
- **分页**：默认 10 张，可选 10/20/50，显示紧凑页码；有照片即显示分页栏（单页禁用翻页）；后端 `GET /api/photos` 增加 `X-Total-Count` 响应头；切换目标/每页数量回到第 1 页，转换中轮询保持状态；排序保持 `created_at` 升序。
- **开屏**：不等待首页大列表，独立请求收藏 3 张 + 不足时兜底 6 张，优先 `display_url`，保留 7 秒超时和手动进入按钮。
- **总览懒加载**：首屏 5 张、每次追加 5 张、剩余 2 张时预取、轮播 3 秒；全部回忆按全局 `created_at` 升序；单地点增加 `location_exact=true` 精确匹配、收藏优先且移除 12 张上限；预取后续 1–2 张 `display_url`。
- **后端缓存**：`R2Client` 复用单例 S3 client（lifespan 关闭）；presigned GET 内存 LRU 缓存 1800 秒 / 4096 条；R2 签名有效期 3600 秒；浏览器通过 `ResponseCacheControl="private, max-age=1800"` 缓存（实际窗口按签名到期余量收缩）。
- **按钮调整**：移除顶部「查看全部足迹」，由足迹卡片的「全部回忆」选择项承担。

### 任务拆分

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 23.1 | 后端 presigned URL 单例客户端 + LRU 缓存 + `ResponseCacheControl` + 配置与单测 | ✅ 已完成 | 已完成代码与单测；`ruff`、`mypy`、`pytest`（188 passed）通过；详见下方执行情况 |
| 23.2 | 欢迎开屏明信片独立小请求（#32） | ✅ 已完成 | 已完成代码与 Playwright mock 验证；详见下方执行情况 |
| 23.3 | 前端页签职责拆分 + 隐藏搜索入口 + 共享选中目标 | ✅ 已完成 | 已完成代码与 Playwright mock 验证；详见下方执行情况 |
| 23.4 | 照片列表分页（#35） | ✅ 已完成 | 后端 `X-Total-Count` + `AlbumService.count_photos`；前端 10/20/50、紧凑页码、重置与请求防竞态；详见下方执行情况 |
| 23.5 | 足迹总览懒加载与预取（#39） | ✅ 已完成 | 首屏 5/批量 5/提前 2 张预取；`location_exact`；全部回忆与单地点加载策略；快速点击加载态、过期请求丢弃与图片预取；详见下方执行情况 |

### 执行情况

- **23.1（2026-12-21）**：`R2Client` 改为锁内懒加载并复用单例 aioboto3 S3 client，新增 `close()` 并由 `bootstrap` 注入 `app.state.r2_client`、`main.py` lifespan 收尾；`presign_get` 增加 `OrderedDict` LRU 缓存（默认 TTL 1800 秒、最多 4096 条，key `(r2_key, expires_in)`），R2 签名保持 3600 秒，URL 附带 `ResponseCacheControl="private, max-age=<cache_ttl>"`（按 `expires_in` 预留安全余量）；`get_stream` 仅关闭响应 body；新增 `presigned_url_cache_ttl_seconds` / `presigned_url_cache_max_entries` 配置；补充缓存命中/过期/LRU、共享 client 生命周期、流式关闭和 bootstrap 注入单测；`ruff check`、`ruff format --check`、`mypy app main.py`、`pytest -q`（188 passed）全部通过。

- **23.2（2026-12-21）**：`fetchWelcomeSplashPhotos()` 去掉 `homePhotosPromise` 依赖，独立请求收藏 `favorite=true&limit=3&offset=0`，不足 3 张时请求 `limit=6&offset=0` 并排除重复照片补齐；`showWelcomeSplash()` 不再接收首页 Promise，`showApp()` 仅并行启动首页加载；继续优先 `display_url` 并保留预加载、7 秒超时、手动进入按钮与会话恢复跳过逻辑；`node --check static/app.js`、`npx tsc --noEmit` 通过；Playwright mock 验证延迟 8 秒的 `limit=101` 请求下收藏 3 张明信片正常显示且按钮可用，以及收藏仅 1 张时会触发 `limit=6` 兜底补齐到 3 张。

- **23.3（2026-12-21）**：`static/index.html` 页签改为「足迹总览 / 足迹卡片」，隐藏顶部 `.search-bar`，移除「查看全部足迹」按钮，将 `#upload-form` 移出照片区并为照片区增加 `#photos-section`；`static/app.js` 以 `activePlace` 为唯一选中源并派生总览选择，足迹卡片新增明确「全部回忆」卡片，卡片点击直接选中，两个页签共享选中目标且当前目标已加载时复用列表/轮播缓存，未标记地点切回总览回落全部回忆；`loadPhotos` 增加选择 key 与请求序号防竞态，轮询仅在足迹卡片可见时运行，初始 `startHomeLoad` 不再加载照片管理列表；上传成功后按当前页签刷新地点/总览及照片列表；移除前端搜索函数、事件监听和 `search-input` 引用，后端搜索参数保留；`static/style.css` 增加「全部回忆」卡片封面样式与顶栏按钮右对齐；`node --check static/app.js`、`npx tsc --noEmit`、`git diff --check` 通过；Playwright mock 验证默认总览隐藏照片区且无 `limit=101` 列表请求、页签切换、全部回忆/地点选择双向同步、缓存复用、未标记地点回落、查看照片跳转、总览上传面板与 390px 无横向溢出；详见 `docs/design.md` 第 13 节。

- **23.4（2026-12-21）**：后端 `AlbumService.count_photos()` 与 `GET /api/photos` 的 `X-Total-Count` 响应头（响应体不变）；前端 `api()` 拆出 `requestApi()` 以读取响应头，照片列表改为 `limit=pageSize`（默认 10，可选 20/50）、`offset=page*pageSize`，不再拉取 `PAGE_SIZE+1` 再前端切片；新增页码区、每页数量选择器、紧凑省略号页码、当前页 `aria-current` 与单页禁用状态，有照片即显示分页栏，切换地点/每页数量回到第 1 页，保留请求 token/选择 key 防竞态与转换中轮询状态；删除导致超页时回退到最后一页；响应头缺失时保留降级翻页判断；补充分页样式与移动端适配；新增/更新后端测试；`ruff`、`ruff format --check`、`mypy`、`pytest`（190 passed）、`node --check static/app.js`、`npx tsc --noEmit` 通过；Playwright mock 验证 25 张照片默认 10 张/3 页、页码切换、地点筛选重置为 2 页、每页 20 张单页显示且下拉可用、390px 无横向溢出。

- **23.5（2026-12-21）**：后端 `SearchQuery.location_exact` 与 `GET /api/photos?location_exact=true` 支持规范化地点精确匹配（忽略大小写，默认保留子串匹配）；前端移除一次性 `fetchOverviewPhotos`，新增 `overviewLoader` 按每批 5 张懒加载：全部回忆按全局 `created_at` 升序分页拉取并循环补足 5 张可预览照片；单地点先按 `favorite=true` 再按 `favorite=false` 加载、带 `location_exact=true`、移除 12 张上限；`pendingPhotos` 队列确保跨批次/收藏普通阶段切换不丢照片；当前幻灯片之后剩余已加载数量 ≤2 时预取下一批（约提前 6 秒），同时预取后续 1–2 张 `display_url`（使用小范围 Image 引用）；支持快速点击超出已加载范围时显示「加载中…」并在加载完成后继续推进、过期 token/loader 校验、追加批次只更新圆点/进度不重设当前图片、空状态/错误占位与切回总览时的已加载缓存复用；`pytest`（192 passed）、`ruff`、`mypy`、`node --check static/app.js`、`npx tsc --noEmit` 通过；Playwright mock 验证全部回忆首批 5 张与提前预取、`display_url` 展示与预取、Tokyo 精确查询收藏优先后加载 13 张超过原 12 张上限并显示进度、快速点击加载占位与完成后继续。

- **23.5 修复（2026-12-21）**：修复 `loadNextOverviewBatch()` 在最后一批不足 5 张时 `exhausted` 提前为 true 导致 `pendingPhotos` 未消费、1 张照片的地点显示「这组照片还没有可预览的图片」的问题；循环改为优先消费 `pendingPhotos`，仅在队列为空时根据 `exhausted` 结束；同时调整 loader 入口判断，允许已 exhausted 但仍有 pending 照片时继续排空队列；Playwright mock 验证 1 张照片地点正常显示 `display_url` 明信片、非 5 倍数批次（11 张）完整加载无丢失；`node --check static/app.js`、`npx tsc --noEmit` 通过。

### 验收与流程

- 每个步骤单独完成并停下确认；完成后运行 `ruff check`、`ruff format --check`、`mypy app main.py`、`pytest -q`、`node --check static/app.js`、`npx tsc --noEmit`。
- Playwright mock 覆盖：延迟 8 秒的 `/api/photos?limit=101` 下开屏明信片正常显示；分页默认 10/切换 20/50/页码/reset；总览首批 5 张、提前预取、快速点击加载态、地点切换过期请求丢弃。
- 每步同步更新 `docs/design.md`、`docs/development-plan.md`、`README.md`；测试环境验证后再决定发布生产。

---

## M24 回到顶部按钮（Issue #37，已完成）

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 24.1 | 回到顶部悬浮按钮：滚动阈值显示、平滑/即时滚动、键盘可访问、桌宠与移动端选择栏/安全区避让 | ✅ 已完成 | PR #44 合并 `develop`，测试环境验证通过，Issue #37 已关闭 |

**执行情况**：
- `static/index.html` 新增 `#back-to-top` 原生 button（内联向上箭头 SVG + `aria-label="回到顶部"`）。
- `static/app.js` 新增 `BACK_TO_TOP_THRESHOLD = 420`、`requestAnimationFrame` 节流的滚动监听、`updateBackToTopVisibility()` 与 `scrollPageToTop()`；`prefersReducedMotion()` 下直接跳转，否则平滑滚动；登录/开屏/退出登录时同步隐藏；按钮仅相册页显示。
- `static/style.css` 桌面端固定左下角（避开桌宠默认右下角，`z-index: 95`），移动端 ≤640px 固定右下角并适配 `env(safe-area-inset-*)`；`body.has-selection-bar` 时上移到整理选择栏上方。
- 验证：`node --check static/app.js`、`npx tsc --noEmit`、`git diff --check` 通过；Playwright mock 验证顶部隐藏、滚动 500px 显示、点击平滑回顶并隐藏、`prefers-reduced-motion` 下 Enter 直接回顶、桌面端左下角不与桌宠重叠、390px 移动端整理选择栏上方 18px 间距且无横向溢出。

---

## M25 统一批量编辑与批量上传元数据（实施中，Issue #36）

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 25.1 | 后端统一批量更新接口 `PATCH /api/photos/batch`：字段 set/clear、原子保存、兼容旧接口 | 🔄 本地完成，待验证 | `PhotoService.update_photos`、`BatchPhotoUpdateRequest` 与单测完成 |
| 25.2 | 前端多选批量编辑：碎碎念/心情/地点三态「不修改/清空/设置」、统一字段/组件、乐观更新与回滚 | 🔄 本地完成，待验证 | 编辑弹窗、上传面板字段复用、批量收藏切统一接口；Playwright 验证通过 |

**决策记录**：
- 上传面板不新增地点字段，保持 M12 约定；地点/地址字段与 iPhone 地址提取问题由 Issue #46 专题梳理。
- 多选字段默认「不修改」，三态单选「不修改 / 清空 / 设置」；未选择任何修改字段时不发请求。
- 旧 `batch-location` / `batch-favorite` 接口保留兼容，待后续确认无调用方后删除（Issue #36 TODO）。

**执行情况（2026-12-21）**：
- 后端：`PhotoService.update_photos()` 统一复用 `_update_photos()` 锁内原子保存、失败回滚；`PhotoUpdate` 支持 caption/tags/favorite/location 组；路由新增 `PATCH /api/photos/batch` 并放在 `/{photo_id}` 之前，旧接口改为委托统一方法；新增批量设置/清空/校验/索引保存一次/失败回滚单测。
- 前端：`#location-modal` 多选模式显示碎碎念/心情/地点三态单选，默认不修改；字段控件按模式开关；单张模式保持原行为；多选保存只发送启用字段，调用 `PATCH /api/photos/batch`，乐观更新失败回滚；批量收藏改用统一接口；上传面板碎碎念/心情保留且不增加地点。
- 验证：`ruff`、`ruff format --check`、`mypy app main.py`、`pytest -q`（195 passed）、`node --check static/app.js`、`npx tsc --noEmit` 通过；Playwright mock 验证默认不修改阻止空提交、只改碎碎念只发送 caption、清空心情发送 tags=[]、清空地点发送三字段 null、失败回滚与错误 toast、批量收藏走统一接口、单张编辑不受影响。

---

## M26 隐藏照片与隐藏照片入口（实施中，Issue #38）

| # | 任务 | 状态 | 执行情况 |
|---|------|------|----------|
| 26.1 | 后端 `Photo.hidden`、默认过滤、地点统计/封面排除隐藏、单张与批量隐藏/取消隐藏 | 🔄 本地完成，待验证 | `Photo.hidden`、`SearchQuery.hidden`、`/api/places`、`PATCH /api/photos/{id}` 与 `/batch`、单测完成 |
| 26.2 | 前端隐藏照片视图、单张/批量隐藏与取消隐藏、恢复后刷新列表/地点/总览 | 🔄 本地完成，待验证 | 足迹卡片入口、卡片与灯箱单张按钮、选择栏批量按钮、Playwright 验证完成 |

**决策记录**：
- 默认 `/api/photos` 与 `/api/places` 排除隐藏照片；`/api/photos?hidden=true` 只返回隐藏照片；`GET /api/photos/{id}` 仍可访问隐藏照片，删除/收藏/批量操作不受影响。
- 隐藏不删除原图与元数据；旧 `index.json` 缺少 `hidden` 字段自动按 `false` 处理，无需迁移。
- 隐藏照片视图复用当前全部回忆/地点选择与分页，通过足迹卡片标题区「隐藏照片 / 返回正常照片」切换；卡片与灯箱提供单张切换，多选工具栏提供批量切换。

**执行情况（2026-12-21）**：
- 后端：`Photo.hidden` 默认 `False`；`SearchQuery.hidden=False` 默认过滤隐藏，`hidden=true` 只查隐藏；`Album.place_summaries()` 排除隐藏；`PhotoUpdateRequest`、`PhotoUpdate`、`_build_photo_changes` 与批量路由支持 `hidden`；保留直接按 id 访问；新增隐藏过滤、地点统计、单张/批量切换与旧索引兼容测试；`pytest`（198 passed）。
- 前端：`hiddenViewActive` 状态与 `activePhotoKey` 缓存 key 纳入；`#hidden-photos-toggle` 切换隐藏视图并加载 `hidden=true`；卡片虚线边框与「隐藏/显示」按钮、灯箱「隐藏/取消隐藏」按钮、多选工具栏「隐藏所选/取消隐藏」；隐藏后刷新当前页与地点汇总；同步调整移动端选择栏高度与回到顶部避让。
- 验证：`ruff`、`ruff format --check`、`mypy app main.py`、`pytest -q`（198 passed）、`node --check static/app.js`、`npx tsc --noEmit`、`git diff --check` 通过；Playwright mock 验证单张隐藏后列表与地点统计减少、隐藏视图显示隐藏卡片、单张恢复、批量隐藏 2 张、隐藏视图批量取消隐藏、灯箱隐藏关闭灯箱、恢复正常视图列表正确；390px 移动端无横向溢出。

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
  - [ ] 前端地点/时间筛选、拍摄时间上传与展示留待后续迭代（拍摄时间见 Issue #24）
- [x] **上传一致性**：索引保存失败时回滚内存并尽力删除已上传 R2 对象（M8.4 已完成）
- [x] **索引版本校验**：`R2MetadataRepository.deserialize_album` 仅接受 `version: 1`（M8.3 已完成）
- [x] **AlbumService 职责**：已统一提供 `search()` 与 `list_photos(query, limit, offset)`（M8.5 已完成）

### 工程与配置
- [x] 拆分运行依赖与开发依赖并显式声明 `botocore`（M8.7 已完成）
- [x] `Dockerfile` 使用非 root 用户 `appuser`（M8.7 已完成）
- [x] CI 增加 TypeScript 类型检查 `npx tsc --noEmit`（M8.7 已完成）
- [x] `.env.prod` / `.env.test` 使用说明已写入 `docs/deploy.md`；本地 `.env.test` 文件头已修正（M8 文档阶段已完成）
- [x] 补充测试：location/start/end 搜索、时间字段上传、Cookie 属性、未知路由/405/500 错误格式、索引 version/保存失败分支、分页（M8 各步骤已完成；`taken_at` 已在 M17 移除）

---

## 生产数据导入记录（2026-12-21）

- 来源：`E:\Photo` 下 5 个文件夹的全部 CR2 原片（Kuala Lumper 392、Moscow 341、Phuket 174、Phuket2 84、福州 216），共 1207 张，27.12 GiB；未导入 PNG/JPEG 导出件，避免重复。
- 结果：1207/1207 `done`，失败 0 张；全部照片已批量设置地点（吉隆坡 / 莫斯科 / 普吉岛 / 福州，`location_source=manual`），`location_applied=true`。
- 时间语义：上传时 `created_at` 记录系统接收/上传时间；上传顺序按 CR2 EXIF `DateTimeOriginal` 排序（仅影响上传顺序）；拍摄时间字段、展示与排序交互见 Issue #24，后续再批量回填。
- 导入脚本与本地文件（不提交仓库）：`tmp_image/import_cr2.py`、`E:\Photo\.piggy-import-state.json`、`E:\Photo\.piggy-import.log`；脚本支持单实例锁、本地轮转日志和断点续传。

---

## 后续迭代方向

- 相册分组
- 拍摄时间字段与前端展示/排序交互（Issue #24）
- 通用批量导入 / 批量上传弱网鲁棒性优化（Issue #8）
- 前端地点/时间筛选
- 搜索体验专题（Issue #41）
- 回滚流程完善（release tag 规范、`workflow_dispatch inputs.ref` 使用文档化）
- 元数据存储评估：当照片达到数万张、需要多实例或复杂关系查询时，通过 `MetadataRepositoryProtocol` 迁移 D1 或按年份分片 `index.json`
- 图片格式扩展：Live Photo（HEIC/JPEG + MOV）、ProRAW DNG、GIF 动图等按需评估
