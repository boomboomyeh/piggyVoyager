# PiggyVoyager 部署手册

> 本文档记录资源准备、双环境部署、CI/CD 与回滚/排障步骤。
> 技术设计见 `docs/design.md`，开发进度见 `docs/development-plan.md`。

---

## 1. 部署架构

```
浏览器
  │  HTTPS（自定义域名）
  ▼
Cloudflare Worker（src/index.ts，边缘网络）
  ├── production：piggyvoyager-production → piggyvoyager.app
  └── test：      piggyvoyager-test       → test.piggyvoyager.app
  │  container.fetch(request) 全量代理
  ▼
Container（PiggyVoyagerContainer，Dockerfile，uvicorn main:app --port 8080）
  │  FastAPI（托管静态前端 + /api/*）
  ▼
Cloudflare R2（S3 兼容）
  ├── production：piggyvoyager-photos
  └── test：      piggyvoyager-photos-test
```

资源配置由 `wrangler.jsonc` 的 `env.production` 与 `env.test` 定义：

| 项目 | production | test |
|------|------------|------|
| Worker 名 | `piggyvoyager-production` | `piggyvoyager-test` |
| 自定义域名 | `piggyvoyager.app` | `test.piggyvoyager.app` |
| R2 桶 | `piggyvoyager-photos` | `piggyvoyager-photos-test` |
| `workers_dev` / `preview_urls` | `false` / `false` | `false` / `false` |
| Container | 独立应用，`max_instances: 1`，`instance_type: basic` | 独立应用，`max_instances: 1`，`instance_type: basic` |
| `observability.enabled` | `true` | `true` |
| Secret（各自 7 个） | `R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`AUTH_PASSWORD`、`SESSION_SECRET_KEY`、`GOOGLE_MAPS_API_KEY`、`GOOGLE_GEOCODING_API_KEY`、`TOTP_SECRET` | 同左（独立值） |

要点：

- **容器不直接暴露**：请求先到 Worker，再经 Durable Object 路由到容器
- **环境变量同步**：Worker 每次请求通过 DO RPC 把当前 `envVars` 与 SHA-256 指纹同步给 `PiggyVoyagerContainer`；指纹变化时销毁旧容器并以最新环境变量重启
- **非 root 运行**：容器内以 `appuser`（UID 10001）运行，镜像只安装 `requirements.txt` 运行时依赖
- **单实例约束**：元数据索引 `index.json` 启动时载入内存，`max_instances = 1`，多实例会读到过期数据并互相覆盖
- **无状态容器**：照片与元数据都在各自环境的 R2 桶；容器本地磁盘是临时的
- **数据隔离**：测试与生产不共享 R2 桶、Secret、Worker 或 Container

---

## 2. 前置资源清单

### 2.1 Cloudflare 侧

| 资源 | 说明 |
|------|------|
| Cloudflare 账户 | 需 Workers Paid 计划（Containers 为付费产品） |
| 域名 / Zone | 域名已加入 Cloudflare 并激活，例如 `piggyvoyager.app` |
| R2 桶 | `piggyvoyager-photos`（生产）、`piggyvoyager-photos-test`（测试） |
| R2 API Token | 每个桶一个 Token（Object Read & Write，作用范围仅对应桶）；记录 Access Key ID / Secret Access Key |
| 自定义域名 | 在 `wrangler.jsonc` 的 `routes` 中声明 `custom_domain: true`，部署时自动创建 DNS 记录与证书 |

> `R2_ACCOUNT_ID` 为非敏感配置，直接写在 `wrangler.jsonc` 每个环境的 `vars` 中；桶名同样在 `vars` 中配置。
> R2 API Token 的 **Token value** 是 Cloudflare REST API 的 Bearer Token，本项目不使用；S3 访问只需要 **Access Key ID + Secret Access Key**。

### 2.2 Cloudflare Worker Secret（每个环境各 7 个）

| Secret | 说明 |
|--------|------|
| `R2_ACCESS_KEY_ID` | 对应环境 R2 API Token 的 Access Key ID |
| `R2_SECRET_ACCESS_KEY` | 对应环境 R2 API Token 的 Secret Access Key |
| `AUTH_PASSWORD` | 共享登录口令（生产/测试建议不同） |
| `SESSION_SECRET_KEY` | Cookie 签名密钥；可用 `python -c "import secrets; print(secrets.token_hex(32))"` 生成 |
| `GOOGLE_MAPS_API_KEY` | 浏览器端 Google Maps Key；对应环境专用，限制 HTTP Referer |
| `GOOGLE_GEOCODING_API_KEY` | 服务端 Google Geocoding API Key；对应环境专用，限制 Geocoding API |
| `TOTP_SECRET` | 双人共享 Base32 TOTP 密钥（至少 160 bit）；每个环境独立，用于登录二次验证 |

`TOTP_SECRET` 可用以下命令生成（每个环境单独生成，不要复用、不要提交到仓库）：

```powershell
python -c "import base64, secrets; print(base64.b32encode(secrets.token_bytes(20)).decode())"
```

将生成的 Base32 密钥分别添加到两人的身份验证器 App（Google Authenticator / 1Password / iOS 密码等）：选择“输入设置密钥”，账户名填写 `PiggyVoyager test` / `PiggyVoyager`，类型选择基于时间（30 秒、6 位数字）。登录时先输入共享口令，再输入验证器当前显示的 6 位验证码。忘记验证器时通过重新生成并更新 `TOTP_SECRET` 恢复；Worker 检测到容器环境变量指纹变化后会自动重启容器进程。

Google Cloud 侧使用单个 GCP 项目，准备 4 个 API Key 与两个环境对应：

| 环境 | `GOOGLE_MAPS_API_KEY` | `GOOGLE_GEOCODING_API_KEY` |
|------|------------------------|-----------------------------|
| production | `piggyvoyager-maps-web-prod`（Referer：`https://piggyvoyager.app/*`；API 限制 Maps JavaScript API） | `piggyvoyager-geocoding-prod`（无应用限制；API 限制 Geocoding API） |
| test | `piggyvoyager-maps-web-test`（Referer：`https://test.piggyvoyager.app/*`、`http://localhost:8000/*`、`http://127.0.0.1:8000/*`；API 限制 Maps JavaScript API） | `piggyvoyager-geocoding-test`（无应用限制；API 限制 Geocoding API） |

需在 GCP 项目中启用 **Maps JavaScript API**（`maps-backend.googleapis.com`）和 **Geocoding API**（`geocoding-backend.googleapis.com`）。Key 值只在本地/Cloudflare Secret 中使用，禁止写入仓库或聊天记录。

### 2.3 GitHub Actions 配置

仓库 Settings → Secrets and variables → Actions 需配置：

| Secret | 说明 |
|--------|------|
| `CLOUDFLARE_API_TOKEN` | Cloudflare API Token，权限建议：Workers Scripts:Edit、Workers Containers:Edit、Account Settings:Read |
| `CLOUDFLARE_ACCOUNT_ID` | Cloudflare Account ID |

GitHub Environments：`cd-prod.yml` 使用 `environment: production`（当前无 protection rules，用于记录部署环境）。

### 2.4 R2 CORS（M10 直连上传/下载必需）

浏览器直连 R2 的 presigned URL 必须配置 Bucket CORS。生产/测试桶已配置以下规则（如重建桶需重新设置）：

- 生产桶 `piggyvoyager-photos`：`AllowedOrigins` 仅 `https://piggyvoyager.app`
- 测试桶 `piggyvoyager-photos-test`：`AllowedOrigins` 包含 `https://test.piggyvoyager.app`、`http://localhost:8000`、`http://127.0.0.1:8000`
- 两个桶：`allowed.methods = GET, HEAD, PUT`，`allowed.headers = Content-Type, Range`，`exposeHeaders = ETag, Content-Length, Content-Range`

通过 wrangler CLI 设置（`$TEMP/cors.json` 内容示例）：

```json
{
  "rules": [
    {
      "allowed": {
        "origins": ["https://piggyvoyager.app"],
        "methods": ["GET", "HEAD", "PUT"],
        "headers": ["Content-Type", "Range"]
      },
      "exposeHeaders": ["ETag", "Content-Length", "Content-Range"],
      "maxAgeSeconds": 3600
    }
  ]
}
```

```powershell
npx wrangler r2 bucket cors set piggyvoyager-photos --file prod-cors.json -y
npx wrangler r2 bucket cors set piggyvoyager-photos-test --file test-cors.json -y
npx wrangler r2 bucket cors list piggyvoyager-photos-test
```

> 注意 wrangler 使用 Cloudflare REST API 格式（`rules[].allowed.origins/methods/headers`），不是 AWS S3 的 `AllowedOrigins` 顶层格式。

### 2.5 本地工具

| 工具 | 用途 | 版本 |
|------|------|------|
| Python | 本地后端 | 3.12 |
| Node.js + npm | wrangler 与 `@cloudflare/containers` | 22（`package-lock.json` 依赖要求 >= 22） |
| wrangler | 部署与 Secret 管理 | 4.x（由 `package-lock.json` 锁定） |
| Docker | 构建容器镜像（linux/amd64） | 近期稳定版 |

本地环境变量说明：

- `app/config.py` 只加载项目根目录的 `.env`；`.env.example` 为模板
- 工作区中的 `.env.prod` / `.env.test`（已被 `.gitignore` 忽略，含真实凭据）用于本地切换环境：需要切换时复制为目标 `.env`（如 `Copy-Item .env.test .env`）或直接导出对应环境变量
- 不要把任何 `.env*`（除 `.env.example`）提交进 Git

---

## 3. 配置与代码对照

`app/config.py` 中 Settings 字段与环境变量对应关系：

| Settings 字段 | 环境变量 | 传递方式 | 默认值 |
|---------------|----------|----------|--------|
| `r2_account_id` | `R2_ACCOUNT_ID` | `wrangler.jsonc` `vars`（双环境） | 无 |
| `r2_bucket_name` | `R2_BUCKET_NAME` | `wrangler.jsonc` `vars`（双环境不同） | 无 |
| `cookie_secure` | `COOKIE_SECURE` | `wrangler.jsonc` `vars`（双环境 `"true"`） | `false` |
| `r2_access_key_id` | `R2_ACCESS_KEY_ID` | Worker Secret | 无 |
| `r2_secret_access_key` | `R2_SECRET_ACCESS_KEY` | Worker Secret | 无 |
| `auth_password` | `AUTH_PASSWORD` | Worker Secret | 无 |
| `session_secret_key` | `SESSION_SECRET_KEY` | Worker Secret | 无 |
| `session_max_age_seconds` | `SESSION_MAX_AGE_SECONDS` | 未在 wrangler 配置中下发 | `604800`（7 天） |
| `r2_endpoint_url` | `R2_ENDPOINT_URL` | 未在 wrangler 配置中下发 | 自动推导 `https://<account_id>.r2.cloudflarestorage.com` |
| `metadata_index_key` | `METADATA_INDEX_KEY` | 未在 wrangler 配置中下发 | `index.json` |
| `google_maps_api_key` | `GOOGLE_MAPS_API_KEY` | Worker Secret | `None`（未配置时前端仅手动输入地点/坐标） |
| `google_geocoding_api_key` | `GOOGLE_GEOCODING_API_KEY` | Worker Secret | `None`（未配置时搜索/逆地理编码返回空） |
| `google_geocoding_timeout_seconds` | `GOOGLE_GEOCODING_TIMEOUT_SECONDS` | 未在 wrangler 配置中下发 | `5.0`（0–30 秒） |
| `totp_secret` | `TOTP_SECRET` | Worker Secret | `None`（未配置时关闭 TOTP，仅口令登录） |
| `totp_pending_max_age_seconds` | `TOTP_PENDING_MAX_AGE_SECONDS` | 未在 wrangler 配置中下发 | `300`（5 分钟待验证 Cookie 有效期） |
| `login_max_failed_attempts` | `LOGIN_MAX_FAILED_ATTEMPTS` | 未在 wrangler 配置中下发 | `5` |
| `login_failure_window_seconds` | `LOGIN_FAILURE_WINDOW_SECONDS` | 未在 wrangler 配置中下发 | `300` |

> 线上 Worker 通过 `src/index.ts` 的 `envVars` 白名单把 10 个字段（`R2_ACCOUNT_ID`、`R2_BUCKET_NAME`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`AUTH_PASSWORD`、`SESSION_SECRET_KEY`、`COOKIE_SECURE`、`GOOGLE_MAPS_API_KEY`、`GOOGLE_GEOCODING_API_KEY`、`TOTP_SECRET`）传给容器。Worker 每次请求都会把当前 `envVars` 及其 SHA-256 指纹通过 Durable Object RPC 同步给 `PiggyVoyagerContainer`；指纹变化时容器会 `destroy()` 旧进程并用最新环境变量重启，所以更新 Secret 后无需额外部署或等待空闲休眠。若需在线上自定义 `R2_ENDPOINT_URL`、`METADATA_INDEX_KEY`、`SESSION_MAX_AGE_SECONDS`、`GOOGLE_GEOCODING_TIMEOUT_SECONDS`、`TOTP_PENDING_MAX_AGE_SECONDS`、`LOGIN_MAX_FAILED_ATTEMPTS` 或 `LOGIN_FAILURE_WINDOW_SECONDS`，需要同时在 `src/index.ts` 的 `Env` 接口与 `envVars` 中转发，并在 `wrangler.jsonc` 对应环境的 `vars` 中添加。

---

## 4. 分支模型与 CI/CD

### 4.1 长期分支

| 分支 | 用途 | 自动部署 | 访问地址 |
|------|------|----------|----------|
| `develop` | 集成分支、日常开发、测试验证 | `cd-test.yml` → `wrangler deploy --env test` | https://test.piggyvoyager.app |
| `main` | 生产发布分支 | `cd-prod.yml` → `wrangler deploy --env production` | https://piggyvoyager.app |

详细协作流程（feature 分支、PR 合并方式、hotfix）见 `.claude/CLAUDE.md` 第六节。

### 4.2 GitHub Actions 工作流

| 工作流 | 触发 | 内容 |
|--------|------|------|
| `.github/workflows/ci.yml` | PR 目标为 `main` / `develop` | `static-check`（`ruff check .`、`ruff format --check .`、`mypy app main.py`、TypeScript `npx tsc --noEmit`）、`test`（`python -m pytest -q`） |
| `.github/workflows/cd-test.yml` | push `develop` / 手动 `workflow_dispatch` | `npm ci` → `npx wrangler deploy --env test` |
| `.github/workflows/cd-prod.yml` | push `main` / 手动 `workflow_dispatch` | `npm ci` → `npx wrangler deploy --env production` |

- 部署门禁由 PR 检查承担；`develop` / `main` 的 push 由对应 CD 处理
- 两个 CD 都设置了 `concurrency`（`deploy-prod` / `deploy-test`，`cancel-in-progress: false`），避免并发部署
- 合并命令（单人仓库使用规则集 admin bypass）：
  - feature PR → `develop`：`gh pr merge <号> --rebase --admin`
  - release PR `develop` → `main`：`gh pr merge <号> --merge --admin`

### 4.3 分支保护（Ruleset）

- `Main Protection`（默认分支 `main`）：必须 PR、1 approval、Code Owner review、`static-check`/`test` 必需检查、仅允许 **Merge commit**、禁止删除/强推
- `Develop Protection`（`develop`）：必须 PR、1 approval、Code Owner review、`static-check`/`test` 必需检查、仅允许 **Rebase**、禁止删除/强推
- `.github/CODEOWNERS` 保护 `.github/workflows/` 与自身
- 两条 ruleset 均配置 Repository admin always bypass，供单人仓库 owner 合并自己的 PR；外部贡献者 PR 仍需 owner approval

### 4.4 每次部署做什么

`wrangler deploy --env <env>` 会：

1. 打包 `src/index.ts` 并上传 Worker（名称、`vars`、`routes`、Durable Object 绑定、Container 配置）
2. 根据 `container.image`（`./Dockerfile`）构建并推送容器镜像
3. 创建/更新对应环境的 Container 应用与自定义域名（首次部署自动创建 DNS 与证书）
4. 校验该环境 `secrets.required` 中的 7 个 Secret 是否已存在（只校验存在，不会覆盖）

---

## 5. 部署步骤

### 5.1 首次准备（Cloudflare + GitHub）

1. 确认 Cloudflare 账户已开通 Workers Paid 计划，域名 Zone 已激活
2. 创建 R2 桶：`piggyvoyager-photos`、`piggyvoyager-photos-test`
3. 分别为两个桶创建 R2 API Token（Object Read & Write，仅对应桶）
4. 本地登录与安装依赖：

   ```powershell
   npm install
   npx wrangler login
   ```

5. 设置两个环境的 Secret：

   ```powershell
   # production
   npx wrangler secret put R2_ACCESS_KEY_ID --env production
   npx wrangler secret put R2_SECRET_ACCESS_KEY --env production
   npx wrangler secret put AUTH_PASSWORD --env production
   npx wrangler secret put SESSION_SECRET_KEY --env production
   npx wrangler secret put GOOGLE_MAPS_API_KEY --env production
   npx wrangler secret put GOOGLE_GEOCODING_API_KEY --env production
   npx wrangler secret put TOTP_SECRET --env production

   # test（使用测试桶的 Token、测试口令、独立签名密钥、测试 Google Key 与测试 TOTP Secret）
   npx wrangler secret put R2_ACCESS_KEY_ID --env test
   npx wrangler secret put R2_SECRET_ACCESS_KEY --env test
   npx wrangler secret put AUTH_PASSWORD --env test
   npx wrangler secret put SESSION_SECRET_KEY --env test
   npx wrangler secret put GOOGLE_MAPS_API_KEY --env test
   npx wrangler secret put GOOGLE_GEOCODING_API_KEY --env test
   npx wrangler secret put TOTP_SECRET --env test
   ```

6. 确认 Secret：`npx wrangler secret list --env production`、`npx wrangler secret list --env test`
7. 在 GitHub 仓库设置 `CLOUDFLARE_API_TOKEN`、`CLOUDFLARE_ACCOUNT_ID` Secrets
8. 确认 `wrangler.jsonc` 中 `R2_ACCOUNT_ID` 与桶名正确

### 5.2 手动部署验证（可选）

```powershell
npx wrangler deploy --env production --dry-run
npx wrangler deploy --env test --dry-run
```

### 5.3 通过 CI/CD 部署

- 推送到 `develop` → 自动部署测试环境
- PR `develop` → `main` 合并（Merge commit）→ 推送 `main` 自动部署生产环境
- 也可在 GitHub Actions 页面手动运行 `CD Test` / `CD Production`

### 5.4 回滚

`cd-prod.yml` 与 `cd-test.yml` 均支持 `workflow_dispatch` 的 `ref` 输入（默认分别为 `main` / `develop`）：

1. GitHub Actions → 选择 `CD Production`（或 `CD Test`）→ Run workflow
2. 在 `ref` 中填写要回滚到的 release tag 或 commit SHA（如 `20261218`），运行即可重新检出旧版本并部署

- release tag 本身不会触发 CD；tag 仅作为回滚时的 ref 标记（建议每次生产发布后在 `main` 打 tag，如 `gh release create 20261218 --target main`）
- 回滚后如需再次前滚，重新以 `main` / `develop` 触发即可

### 5.5 验证清单

1. 访问 https://piggyvoyager.app 与 https://test.piggyvoyager.app，返回 200
2. 用对应环境 `AUTH_PASSWORD` 登录；配置了 TOTP 时输入验证器当前 6 位验证码
3. 上传：点击「上传照片」打开上传面板，确认格式说明、已选照片摘要、碎碎念/心情与 GPS 提示正常；上传中按钮禁用并显示批次进度，完成后 toast 提示且列表/足迹刷新；iPhone 上确认可从相册选择 HEIC/HEIF 照片（`accept` 包含 `image/heic`、`image/heif`）
4. 浏览：默认进入「足迹总览」（切换顺序为 `足迹总览 | 卡片`），展示地点/照片/时间跨度/未标记统计、明信片照片图钉与全部足迹列表；缩放地图时相近地点会聚合/拆分（聚合数字为地点数量），图钉尺寸随比例尺变化，点击聚合可放大拆分；选中足迹后明信片详情缓慢回放并同步高亮，「查看这 N 张照片」能切回卡片并筛选照片流；地图不可用时显示列表兜底。照片卡片默认只显示缩略图、地点、日期与备注，不显示勾选框或下载格式；点击缩略图打开灯箱加载浏览图 WebP，桌面方向键/手机左右滑动可切换照片，关闭后焦点回到原缩略图
5. 整理模式：点击「整理照片」后才显示勾选框、卡片「改地点/删除」与选择栏（手机端固定底部并避开安全区）；退出整理模式后清空选择并恢复干净照片流
6. 下载：在整理模式勾选照片 →「下载所选」打开下载弹窗，确认主页面没有常驻格式选择；弹窗内可多选原图 / WebP 浏览图 / 标准 JPEG 并显示用途与回退说明，下载时显示进度且禁止关闭，完成后 toast 提示并生成 ZIP；检查 ZIP 内容、文件名去重与缺失版本回退原图；检查 Network 面板中图片与下载请求直连 `r2.cloudflarestorage.com`
7. 登录测试环境：输入口令后应出现 6 位验证码输入框；输入验证器当前验证码后进入相册；错误验证码提示失败，重复使用同一时间片应被拒绝
8. 访问 `/docs`、`/redoc`、`/openapi.json`、`/key.json`、`/.git/config`，确认均返回 404（扫描路径由 Worker 直接拦截）
9. 编辑地点（桌面与手机）：桌面端弹窗内容区独立滚动、底部操作栏固定；手机端为底部抽屉，操作栏固定在底部且不被 Home Indicator 遮挡；地图可加载、点击/拖拽选点可回填地址，地图不可用时降级为手动文本/经纬度输入；保存后 toast 提示且刷新页面地点仍保留
10. 用关键词搜索地点/碎碎念/心情确认命中；测试单个/批量删除与「清除地点」
11. 上传带 EXIF GPS 的 JPEG/HEIC，等待转换完成后确认自动获得坐标/地点
12. 无痕窗口访问 `/api/photos`、`/api/session`、`/api/config`、`/api/geo/search`，确认返回 401
13. 确认测试环境上传的照片不会出现在生产环境（桶隔离）
14. 等待会话过期或检查 Cookie `Max-Age` 为 604800（默认 7 天）
15. PWA（iPhone Safari）：访问 `/manifest.webmanifest`（应返回 `application/manifest+json`）、`/icons/icon-192.png`、`/icons/icon-512.png`、`/icons/apple-touch-icon.png` 与 `/fonts/ZCOOLKuaiLe-Regular.ttf`（确认 Worker 放行 `/fonts/` 且返回 200）；在 Safari「分享 → 添加到主屏幕」，确认主屏幕图标与名称正确、从主屏幕启动后为 standalone 窗口（无 Safari 地址栏）、顶部/底部安全区无遮挡、主题色正常；若图标未更新，删除旧桌面图标后重新添加

> Windows 本机 curl 若出现 `CRYPT_E_REVOCATION_OFFLINE`，可加 `--ssl-no-revoke` 跳过本机 CRL 检查；浏览器不受影响。

---

## 6. 本地开发

### 6.1 直接运行 FastAPI（不经过 Cloudflare）

```powershell
cp .env.example .env    # 填入 R2 凭据、AUTH_PASSWORD、SESSION_SECRET_KEY 等
pip install -r requirements.txt -r requirements-dev.txt
uvicorn main:app --reload
```

- 本地 `COOKIE_SECURE=false`（HTTP）
- `bootstrap()` 启动时会调用 `repository.load()` 访问 R2；没有可用 R2 凭据/网络时应用启动会失败，无法“跳过启动只看前端”
- 需要切换生产/测试配置时，从 `.env.prod` / `.env.test` 复制到 `.env`，或直接设置对应环境变量

### 6.2 使用 wrangler 本地运行 Worker + Container（可选）

```powershell
# 需要 Docker 已启动；在 .dev.vars 中配置 Secret（已被 .gitignore 忽略）
npx wrangler dev --env test
```

- `wrangler.jsonc` 的 `containers`、`vars`、`secrets`、`routes` 都定义在环境块中，必须带 `--env test` 或 `--env production`
- `.dev.vars` 中提供 `R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`AUTH_PASSWORD`、`SESSION_SECRET_KEY` 等本地 Secret；如需本地验证地图/地理编码，再加入 `GOOGLE_MAPS_API_KEY`、`GOOGLE_GEOCODING_API_KEY`；如需本地验证 TOTP，再加入 `TOTP_SECRET`（未配置时关闭 TOTP，仍为口令单步登录）
- 本地调试通常直接用 `uvicorn` 更轻量；只有需要验证 Worker/Container 链路时再用 `wrangler dev`

---

## 7. 日志与排查

- **Dashboard**：Workers & Pages → 选择 `piggyvoyager-production` 或 `piggyvoyager-test`
  - **Observability**：持久化日志查询（Worker 与 Container 日志；两个环境已启用 `observability.enabled`）
  - **Logs → Live**：实时日志流
- **命令行**：

  ```powershell
  npx wrangler tail piggyvoyager-production
  npx wrangler tail piggyvoyager-test
  ```

- **容器实例日志**：Worker 的 Observability 与 Containers 区域均可查看（已开启 observability 后）
- Workers Logs 有免费额度，超出按量计费；可在 `wrangler.jsonc` 调整 `observability` 采样

---

## 8. 常见问题

| 现象 | 排查 |
|------|------|
| 容器启动失败 / R2 连接错误 | 检查对应环境 `vars` 与 7 个 Secret 是否齐全；R2 Token 是否有对应桶读写权限 |
| 部署报缺少 Secret | `npx wrangler secret list --env <env>` 确认 7 个名称都在；重新 `secret put --env <env>` |
| 登录后仍只有口令输入、没有 TOTP 步骤 | 检查 `TOTP_SECRET` 是否配置且已生效：查看容器启动日志 `totp_enabled=True`；确认 `src/index.ts` 已转发 `TOTP_SECRET`；更新 Secret 后的下一次请求会自动同步环境变量指纹并重启容器，可检查 Worker 日志中的 `env changed; restarting container` |
| TOTP 验证码始终错误 | 确认验证器使用 30 秒、6 位、SHA1 和同一 Base32 Secret；确认手机时间自动同步；确认测试/生产 Secret 未混用；同一时间片验证码不可重复使用，需等下一个 30 秒 |
| 列表偶发不一致/数据丢失 | 确认 `max_instances` 仍为 `1`；确认没有旧 Worker 指向同一 R2 桶 |
| 登录后 Cookie 未生效 | 线上 `COOKIE_SECURE=true` 且必须走 HTTPS；检查浏览器是否拦截 Cookie |
| CR2/HEIF 转换很慢或容器被 OOM | 图像解码/编码占用额外内存；确认只处理少量并发任务，必要时将 `instance_type` 从 `basic` 升级 |
| 浏览器直传/下载报 CORS 错误 | 检查对应桶 CORS 是否包含当前站点 Origin（本地为 `http://localhost:8000` / `http://127.0.0.1:8000`）及 `GET/HEAD/PUT`、`Content-Type`、`Range` |
| presigned URL 返回 403 / ExpiredRequest | URL 默认 3600 秒过期，刷新页面重新获取；确认电脑时钟准确 |
| 上传后 confirm 报「文件内容与扩展名不匹配」 | 前端上传时须按 presign 返回的 `headers`（`Content-Type`）PUT，且文件实际格式与扩展名一致 |
| 更新 Secret 后容器内仍读不到新值 | Cloudflare Container 只在启动时读取 `envVars`。Worker 会在后续请求中把最新环境变量及指纹同步给 `PiggyVoyagerContainer`，指纹变化时自动销毁旧容器进程并重启；若仍异常，检查 Worker 日志中的 `env changed; restarting container` 与容器启动日志 |
| 地图弹窗不显示地图，只有手动输入 | 检查 `/api/config` 是否返回 `google_maps_api_key`、Worker Secret 是否配置；检查 Google Cloud Key 的 Referer 限制是否匹配当前域名、是否启用 Maps JavaScript API；网络无法访问 Google 时自动降级属预期行为 |
| 地图灰底且 Console 报 `InvalidKey` | 对应环境的 `GOOGLE_MAPS_API_KEY` Secret 与 GCP 中该环境的 Key 字符串不一致；用 GCP 的 `piggyvoyager-maps-web-prod` / `piggyvoyager-maps-web-test` 重新写入对应环境 Secret，下一次请求会自动同步并重启容器 |
| 地址搜索/逆地理编码无结果 | 检查 `GOOGLE_GEOCODING_API_KEY` 是否配置、是否启用 Geocoding API 且 Key 限制正确；查看容器日志中的 Geocoding 警告（不会打印 Key） |
| 照片转换后没有自动地点 | 仅 JPEG/HEIC 等 Pillow 可读 EXIF 格式会解析 GPS；CR2 不解析 EXIF GPS；无 GPS 或逆地理编码失败时保留坐标或为空，可在照片上手动「编辑地点」 |
| 自定义域名无法访问 | 确认域名 Zone 已激活、`routes` 已声明 `custom_domain: true`、部署日志已创建域名 |
| 本地 `wrangler dev` 起容器失败 | 确认 Docker 已启动；命令是否带 `--env test`；`.dev.vars` 是否齐全 |
| 部署时报 Actions 权限错误 | 检查 `CLOUDFLARE_API_TOKEN` 是否包含 Workers Scripts:Edit、Workers Containers:Edit 等权限 |
