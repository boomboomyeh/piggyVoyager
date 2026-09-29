# PiggyVoyager 部署手册

> 本文档记录 PiggyVoyager 上线的资源准备与部署步骤。
> 技术背景见 `docs/design.md`，代码入口见 `wrangler.jsonc`、`src/index.ts`、`Dockerfile`。

---

## 1. 部署架构

```
浏览器
  │  HTTPS
  ▼
Cloudflare Worker（src/index.ts，边缘网络）
  │  container.fetch(request) 全量代理
  ▼
Container（PiggyVoyagerContainer，Docker 镜像）
  │  uvicorn main:app --host 0.0.0.0 --port 8080
  ▼
FastAPI（托管静态前端 + /api/* 接口）
  │  aioboto3（S3 兼容）
  ▼
Cloudflare R2（照片二进制 + index.json 元数据索引）
```

要点：

- **容器不直接暴露**：所有请求先经 Worker，再由 `getContainer` 路由到容器（底层是 Durable Object）。
- **单实例**：元数据索引 `index.json` 启动时一次性载入内存，故 `max_instances = 1`，多实例会读到过期数据。
- **无状态**：照片与元数据都在 R2，容器本地磁盘是临时的，重启不丢数据。

---

## 2. 部署资源清单

### 2.1 Cloudflare 侧（一次性准备）

| 资源 | 说明 | 获取方式 |
|------|------|---------|
| Cloudflare 账户 | **需付费计划**（Containers 为付费产品，需 Workers Paid 及以上） | 升级账户计划 |
| Account ID | 账户唯一标识，用于 R2 端点推导 | Dashboard 首页 / Workers & Pages 概览页 |
| R2 桶 | 存放照片与元数据，建议名 `piggyvoyager-photos` | Dashboard → R2 → Create bucket |
| R2 API Token | 生成后得到 `Access Key ID` + `Secret Access Key` | Dashboard → R2 → Manage R2 API Tokens → Create API Token，权限给「Object Read & Write」 |

### 2.2 敏感配置（自定，不进 git）

| 配置 | 说明 | 生成建议 |
|------|------|---------|
| `AUTH_PASSWORD` | 两人共享的登录口令 | 自拟 |
| `SESSION_SECRET_KEY` | Cookie 签名密钥 | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `R2_ACCESS_KEY_ID` | R2 API Token | 见 2.1 |
| `R2_SECRET_ACCESS_KEY` | R2 API Token | 见 2.1 |

> 以上四项一律通过 Worker Secret 下发，**绝不写入代码或 wrangler.jsonc**。

### 2.3 本地工具

| 工具 | 用途 | 最低版本 |
|------|------|---------|
| Docker | `wrangler deploy` 构建容器镜像（需 linux/amd64） | 近期稳定版 |
| Node.js + npm | 安装 wrangler 与 `@cloudflare/containers` | Node 18+ |
| wrangler | 部署与 Secret 管理（经 `npm install` 引入） | 4.x |

---

## 3. 配置与代码对照

| Settings 字段（`app/config.py`） | 环境变量 | 传递方式 | 默认值 |
|------|------|------|------|
| `r2_account_id` | `R2_ACCOUNT_ID` | `vars`（非敏感） | 无 |
| `r2_bucket_name` | `R2_BUCKET_NAME` | `vars`（非敏感） | 无 |
| `r2_access_key_id` | `R2_ACCESS_KEY_ID` | Secret | 无 |
| `r2_secret_access_key` | `R2_SECRET_ACCESS_KEY` | Secret | 无 |
| `auth_password` | `AUTH_PASSWORD` | Secret | 无 |
| `session_secret_key` | `SESSION_SECRET_KEY` | Secret | 无 |
| `cookie_secure` | `COOKIE_SECURE` | `vars`（非敏感） | `false`（生产设 `true`） |
| `r2_endpoint_url` | `R2_ENDPOINT_URL` | —（可省略） | 自动推导 `https://<account_id>.r2.cloudflarestorage.com` |
| `metadata_index_key` | `METADATA_INDEX_KEY` | —（可省略） | `index.json` |

> `r2_endpoint_url` 与 `metadata_index_key` 有默认值，未在 wrangler 配置中显式下发；如需自定义再补。

---

## 4. 部署步骤

### 4.1 Cloudflare 侧一次性准备

1. 确认账户已开通付费计划。
2. 创建 R2 桶（如 `piggyvoyager-photos`）。
3. 创建 R2 API Token，记录 `Access Key ID` 与 `Secret Access Key`。
4. 记录 Account ID。

### 4.2 本地安装

```bash
npm install          # 安装 wrangler 与 @cloudflare/containers，并生成 package-lock.json 锁定版本
npx wrangler login   # 登录 Cloudflare 账户
```

### 4.3 填写非敏感配置

编辑 `wrangler.jsonc`，把 `vars` 中的两个占位值换成真实值：

```jsonc
"vars": {
  "R2_ACCOUNT_ID": "你的账户 ID",
  "R2_BUCKET_NAME": "piggyvoyager-photos",
  "COOKIE_SECURE": "true"
}
```

### 4.4 设置 Secret（敏感配置）

```bash
npx wrangler secret put R2_ACCESS_KEY_ID
npx wrangler secret put R2_SECRET_ACCESS_KEY
npx wrangler secret put AUTH_PASSWORD
npx wrangler secret put SESSION_SECRET_KEY
```

> 每条命令会交互式提示输入值。四项都在 `secrets.required` 中声明，`wrangler deploy` 会校验缺失项。

### 4.5 部署

```bash
npm run deploy        # 即 npx wrangler deploy
```

首次部署会：构建 Docker 镜像 → 推送镜像 → 创建 Container 应用与 Worker → 上线。

### 4.6 验证

1. 打开部署返回的 `*.workers.dev` 域名（或自定义域名）。
2. 用 `AUTH_PASSWORD` 登录。
3. 上传一张照片 → 列表可见 → 点击可查看原图。
4. 用 `keyword` / `location` / 时间范围搜索，确认命中。
5. 无痕窗口直接访问 `/api/photos`，确认返回 401。

---

## 5. 本地开发（可选，不经过 Cloudflare）

用于联调 API 与前端，直接用 uvicorn 起本地服务：

```bash
cp .env.example .env        # 填入 R2 凭据、AUTH_PASSWORD、SESSION_SECRET_KEY
pip install -r requirements.txt
uvicorn main:app --reload
```

- 本地 `COOKIE_SECURE=false`（HTTP）。
- 需要真实的 R2 凭据才能读写；仅看前端可临时跳过启动（但接口会报错）。

---

## 6. 常见问题

| 现象 | 排查 |
|------|------|
| 容器启动失败 / 日志报 R2 连接错误 | 检查 Secret 与 `vars` 是否齐全、R2 Token 是否有读写权限 |
| 多实例下照片列表偶发不一致 | 确认 `max_instances` 仍为 `1` |
| 登录后 Cookie 未生效 | 确认生产 `COOKIE_SECURE=true` 且站点走 HTTPS |
| 本地 `wrangler dev` 起容器失败 | 确认 Docker 已启动，必要时设置 `DOCKER_HOST` |
