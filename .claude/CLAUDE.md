# 项目架构设计准则

本文件定义了项目的核心架构约束和设计原则，所有代码实现必须遵循以下规范。

---

## 一、领域驱动设计（DDD）分层架构

项目严格遵循 DDD 分层架构，各层职责明确，依赖关系由外向内单向流动。

### 分层定义

| 层次 | 职责 | 允许依赖 |
|------|------|---------|
| **接口层（Interface）** | 处理 HTTP 请求、参数校验、响应封装、身份认证 | → 应用层；领域值对象 / 枚举 / 只读结果类型（只读引用，不写业务逻辑） |
| **应用层（Application）** | 用例编排、事务管理、事件发布、权限校验 | → 领域层 |
| **领域层（Domain）** | 核心业务逻辑、聚合根、值对象、领域事件 | 不依赖任何上层 |
| **基础设施层（Infrastructure）** | 数据库实现、消息队列、外部 API 客户端、文件存储 | → 领域层模型；结构上满足 `service/protocols` 契约 |

### 依赖方向
接口层 → 应用层 → 领域层 ← 基础设施层

接口层可只读引用领域层的值对象、枚举与只读结果类型，不构成反向依赖。

**核心规则**：
- 领域层是系统的核心，只含纯业务模型（聚合根、值对象、领域事件、命令），不依赖任何其他层。
- 服务层消费的基础设施契约统一定义在 `service/protocols/`，由基础设施层以结构子类型实现；API 和领域层不引用该目录。
- 应用层只做编排，不包含业务逻辑。

---

## 二、正交四原则（Orthogonal Principles）

### 理论框架

**正交性**源于数学：正交向量沿各自轴独立变化，沿 x 轴移动不影响 y 坐标。在软件设计中，两条设计决策正交意味着**修改其中一个不影响另一个**。

一个系统的"抗变更能力"由四个独立的设计维度决定，每个维度对应一条原则：

| 维度 | 原则 | 诊断问题 |
|------|------|---------|
| **知识分布** | 最小化重复 | 同一份知识在代码库中存在几个副本？ |
| **职责边界** | 分离关注点 | 一个模块承担了几种变更原因？ |
| **接口表面积** | 缩小依赖范围 | 模块 A 知道模块 B 的多少东西？ |
| **传播方向** | 向稳定方向依赖 | 依赖箭头指向变化多的一方还是少的一方？ |

**这四个维度是正交的**——违反其中一条不必然违反其他三条：

- 知识散落但职责清晰：订单/支付模块职责分离，但邮箱校验正则在各处重复（✅分离关注点 ❌最小化重复）
- 职责混合但接口窄：一个类既做缓存又做序列化，但只暴露了两个方法（✅缩小依赖范围 ❌分离关注点）
- 接口窄但方向反了：仓储接口只有 `save`/`load`，但领域层直接 import 了具体实现（✅缩小依赖范围 ❌向稳定方向依赖）
- 方向对但知识重复：依赖方向正确，但多处工厂函数中重复了配置解析逻辑（✅向稳定方向依赖 ❌最小化重复）

**诊断准则**：改这一件事，哪些不相干的东西被迫跟着变？如果答案反复包含"不相干的模块"，系统在对应维度上已经失去了正交性。四条原则必须同时生效——缺任何一维，变更就会沿那个维度侧漏。

---

### 1. 最小化重复（Minimize Duplication）

每一份知识在系统中应有唯一、明确的表达。重复不是指代码看起来相似，而是同一份知识被散落在多处。

```python
# ❌ 重复：相同的校验逻辑散落各处
def create_user(name: str, email: str):
    if not re.match(EMAIL_RE, email):
        raise ValueError("邮箱格式不正确")
    ...

def update_user(user_id: int, email: str):
    if not re.match(EMAIL_RE, email):
        raise ValueError("邮箱格式不正确")
    ...

# ✅ 单一表达：校验规则集中定义
def _validate_email(email: str) -> None:
    if not re.match(EMAIL_RE, email):
        raise ValueError("邮箱格式不正确")
```

### 2. 分离关注点（Separate Concerns）

不同维度的关注点应由不同模块处理。一个维度的变更不应迫使另一维度的模块修改。

```python
# ❌ 关注点混合：业务逻辑、数据存取、外部通知搅在一起
def process_order(order):
    total = calculate_price(order)       # 业务逻辑
    db.execute("INSERT INTO ...")        # 数据存取
    email_service.send(order.user.email) # 外部通知

# ✅ 关注点分离：各维度独立
# 业务逻辑 → 领域层
# 数据存取   → 基础设施层
# 外部通知   → 独立接口
```

### 3. 缩小依赖范围（Narrow Dependency Scope）

一个模块只应依赖它**直接**需要的东西，而非传递依赖或宽泛接口。

```python
# ❌ 依赖范围过大：只需要读操作，却依赖了完整的仓储接口
def list_users(repo: UserRepository):  # UserRepository 包含 read + write + delete
    return repo.read_all()

# ✅ 收缩依赖：只声明实际需要的接口
def list_users(reader: UserReader):
    return reader.read_all()
```

### 4. 向稳定方向依赖（Depend Toward Stability）

模块的依赖方向应指向更稳定的模块。变化频率低的模块（领域层）比变化频率高的模块（基础设施层）更稳定。

规则：**不稳定 → 稳定**，即基础设施层依赖领域层，而非反向。

## 三、SOLID 原则
所有代码设计必须遵循 SOLID 五项原则。

### 1. 单一职责原则（Single Responsibility Principle）
一个类只应有一个引起它变化的原因。

✅ 每个类只负责一项职责

✅ 职责是“为了谁”而改变，而非“做了什么”

❌ 避免“上帝类”（God Class）

```python
# ❌ 坏味道：一个类承担多个职责
class UserManager:
    def create_user(self): ...
    def send_welcome_email(self): ...
    def log_operation(self): ...

# ✅ 好味道：职责分离
class UserCreator:
    def create(self): ...

class WelcomeEmailSender:
    def send(self): ...

class AuditLogger:
    def log(self): ...
```
### 2. 开放封闭原则（Open/Closed Principle）
对扩展开放，对修改封闭。

✅ 通过继承或多态扩展现有行为

✅ 使用策略模式、模板方法模式等实现扩展

❌ 不直接修改已有类的内部代码

```python
# ✅ 通过策略模式扩展
class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, price: float) -> float:
        pass

class VipDiscount(DiscountStrategy):
    def calculate(self, price: float) -> float:
        return price * 0.8

class RegularDiscount(DiscountStrategy):
    def calculate(self, price: float) -> float:
        return price * 0.95
```
### 3. 里氏替换原则（Liskov Substitution Principle）
子类必须能够替换其父类，且程序行为不变。

✅ 子类不改变父类的预期行为

✅ 子类不抛出父类未声明的异常

✅ 子类的前置条件不严于父类、后置条件不弱于父类

❌ 子类重写父类方法时完全改变语义

```python
# ✅ 符合里氏替换
class Bird:
    def move(self) -> str:
        return "飞"

class Chicken(Bird):
    def move(self) -> str:
        return "走"  # 鸡不会飞，但move方法语义一致（都是移动方式）
```

### 4. 接口隔离原则（Interface Segregation Principle）
客户端不应被强制依赖它不使用的接口。

✅ 按调用者维度拆分接口

✅ 接口小而专注

❌ 避免臃肿的“全功能”接口

```python
# ✅ 接口隔离
class Readable(ABC):
    @abstractmethod
    def read(self): ...

class Writable(ABC):
    @abstractmethod
    def write(self, data): ...

class UserRepository(Readable, Writable):
    def read(self): ...
    def write(self, data): ...
```
### 5. 依赖倒置原则（Dependency Inversion Principle）
高层模块不应依赖低层模块，两者都应依赖抽象。

✅ `service/protocols` 定义服务层所需的基础设施接口，由基础设施层实现

✅ 通过构造函数注入依赖

❌ 高层模块直接实例化低层模块

```python
# ✅ 依赖倒置
class OrderService:  # 高层模块
    def __init__(self, repository: OrderRepository):  # 依赖抽象
        self.repository = repository

class MySQLOrderRepository(OrderRepository):  # 低层模块实现抽象
    def save(self, order): ...
```
## 四、Protocol-Composition Root-Infrastructure 模式（依赖倒置落地规范）

依赖倒置原则在本项目中的落地方式是：**Service 消费 Protocol → Composition Root（`app/bootstrap.py`）注入实现 → Infrastructure 以结构子类型实现 Protocol**。

- `app/service/protocols/` 只描述应用服务需要基础设施提供什么能力（`PhotoStorageProtocol`、`MetadataRepositoryProtocol`、`AuthProtocol`、`ImageConverterProtocol`、`ExifExtractorProtocol`、`GeocoderProtocol`），只由 Service 消费
- API 直接依赖应用服务，并可只读引用领域层值对象/模型；Domain 只包含纯业务模型与规则；API 与 Domain 都不导入 `service/protocols`
- Infrastructure 通过方法签名结构上满足 Protocol，不显式继承

### 目录结构约定

```
piggyVoyager/
├── main.py                      # FastAPI 入口：lifespan 调用 bootstrap，注册错误处理器、路由与静态文件
├── app/
│   ├── bootstrap.py             # 唯一组合根：创建基础设施实现、加载索引并注入服务
│   ├── config.py                # Pydantic Settings
│   ├── api/                     # 接口层：路由、认证依赖、错误封装（只调用应用服务）
│   │   ├── deps.py              # 从 app.state 取服务 + 会话认证依赖
│   │   ├── errors.py            # 错误响应封装
│   │   ├── routes_auth.py       # /api/login /api/logout /api/session
│   │   ├── routes_config.py     # /api/config 运行时浏览器配置
│   │   ├── routes_geo.py        # /api/geo/search /api/geo/reverse 地理编码代理
│   │   └── routes_photo.py      # /api/photos 列表/搜索/上传/批量/删除/下载/取图/地点编辑
│   ├── service/                 # 应用层：用例编排 + 能力协议
│   │   ├── __init__.py          # 仅包标识，不装配对象
│   │   ├── photo_service.py     # PhotoService：上传/presign/confirm/校验/元数据/取图/删除/下载链接/地点编辑/展示 URL
│   │   ├── photo_archive.py     # 批量下载条目规划与流式 ZIP 打包
│   │   ├── conversion_service.py # 异步图片转换队列 / worker / EXIF 坐标提取与地点回填 / 启动恢复
│   │   ├── geo_service.py       # GeoService：搜索/逆地理编码用例
│   │   ├── album_service.py     # AlbumService：列表/搜索
│   │   ├── auth_service.py      # AuthService：登录/会话校验
│   │   └── protocols/           # 只被 Service 消费的基础设施能力契约
│   │       ├── photo_storage.py      # PhotoStorageProtocol
│   │       ├── metadata_repository.py # MetadataRepositoryProtocol
│   │       ├── image_converter.py    # ImageConverterProtocol（格式转换）
│   │       ├── exif_extractor.py     # ExifExtractorProtocol（EXIF GPS 提取）
│   │       ├── geocoder.py           # GeocoderProtocol（搜索/逆地理编码）
│   │       └── auth.py               # AuthProtocol
│   ├── domain/                  # 领域层：Photo、Album、SearchQuery、GeoPoint、AwareDatetime、ImageFormat
│   └── infrastructure/          # 基础设施层：以结构子类型实现 service/protocols
│       ├── r2_client.py         # R2 S3 客户端（get / get_stream / put / delete）
│       ├── r2_photo_storage.py  # PhotoStorageProtocol 实现
│       ├── r2_metadata_repository.py # MetadataRepositoryProtocol 实现
│       ├── pillow_image_converter.py # ImageConverterProtocol 实现（Pillow/rawpy/pillow-heif）
│       ├── pillow_exif_extractor.py  # ExifExtractorProtocol 实现
│       ├── google_geocoder.py   # GeocoderProtocol 实现（Google Geocoding API）
│       └── cookie_auth.py       # AuthProtocol 实现
├── static/                      # 静态前端（index.html / app.js / zip.js / style.css）
├── src/index.ts                 # Cloudflare Worker 入口：转发请求到 Container
├── tests/                       # 单元测试
├── docs/                        # design.md / deploy.md / development-plan.md
├── Dockerfile / wrangler.jsonc / package.json / package-lock.json / tsconfig.json
└── .github/                     # workflows + CODEOWNERS
```

`service/protocols/` 是全工程唯一存放基础设施能力 `typing.Protocol` 的目录，按现有命名使用 `XxxProtocol` 后缀（如 `PhotoStorageProtocol`）。协议只表达“服务层要求基础设施提供什么能力”，不放入：

- API 调用应用服务所需的用例接口
- 领域模型/值对象（领域模型使用 Pydantic `BaseModel`）
- 需要共享实现代码的基类
- 没有替换需求的普通实现细节

### 1. Service 消费 Protocol

协议只声明方法签名，不提供实现：

```python
# app/service/protocols/photo_storage.py
from collections.abc import AsyncIterator
from typing import Protocol


class PhotoStorageProtocol(Protocol):
    async def put_photo(self, key: str, content: bytes, content_type: str) -> None: ...
    async def get_photo(self, key: str) -> tuple[AsyncIterator[bytes], str] | None: ...
```

应用服务通过构造函数依赖协议（只依赖所需的窄接口）：

```python
# app/service/photo_service.py
class PhotoService:
    def __init__(
        self,
        album: Album,
        storage: PhotoStorageProtocol,
        repository: MetadataRepositoryProtocol,
        lock: asyncio.Lock,
    ) -> None: ...
```

**关键点**：

- 只有 Service 导入并消费 `service/protocols` 中的能力契约
- 服务类不导入任何具体 Infrastructure 实现（如 `R2Client`、`CookieAuth`）
- Protocol 不包含业务编排、默认实现或 HTTP 模型

### 2. Infrastructure 实现 Protocol

```python
# app/infrastructure/r2_photo_storage.py
class R2PhotoStorage:
    """结构子类型：满足 PhotoStorageProtocol，但不显式继承。"""

    def __init__(self, client: R2Client) -> None: ...

    async def put_photo(self, key: str, content: bytes, content_type: str) -> None: ...
    async def get_photo(self, key: str) -> tuple[AsyncIterator[bytes], str] | None: ...
```

- 基础设施类不显式继承协议，方法签名与协议一致即自动满足
- 基础设施可依赖配置、客户端 SDK 与领域模型（如 `Album`、`Photo`），但不包含应用用例编排

### 3. 组合根完成注入

装配逻辑统一放在 `app/bootstrap.py`：

```python
# app/bootstrap.py
async def bootstrap(settings: Settings, app_state: Any) -> None:
    """Wire infrastructure, load the metadata index, and inject services onto app_state."""
    client = R2Client(settings)
    storage = R2PhotoStorage(client)
    repository = R2MetadataRepository(client, settings.metadata_index_key)
    auth = CookieAuth(
        settings.auth_password,
        settings.session_secret_key,
        settings.session_max_age_seconds,
    )

    album = await repository.load()
    lock = asyncio.Lock()

    app_state.settings = settings
    app_state.photo_service = PhotoService(album, storage, repository, lock)
    app_state.album_service = AlbumService(album)
    app_state.auth_service = AuthService(auth)
```

**组合根约束**：

- `app/bootstrap.py` 只负责创建对象、选择具体实现、加载初始索引并注入 `app_state`，不执行校验或业务规则
- `service/<name>.py` 只定义应用服务，不定义 `create_<name>()` 工厂，也不导入任何 Infrastructure 模块
- `service/__init__.py` 只是包标识，不自动发现或装配服务
- 所有具体基础设施实现只在 `app/bootstrap.py` 中被选择；更换实现只修改组合根

### 4. 进程级装配（无请求级装配）

本项目规模较小，服务是进程级长生命周期对象：`main.py` 的 lifespan 在启动时调用一次 `bootstrap(settings, app.state)`，把 `settings` 与三个服务挂到 `app.state`；请求内通过 `app/api/deps.py` 读取，不引入请求级装配或中间件。

```python
# main.py
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await bootstrap(Settings(), app.state)
    yield
```

职责归属：

- **`app/bootstrap.py`** — 唯一组合根，知道应用服务和具体基础设施实现
- **`main.py`** — 管理 HTTP 应用与生命周期（lifespan、路由与静态文件挂载、错误处理器注册），只调用组合根
- **`app/api/deps.py`** — 从 `app.state` 取服务与 `settings`，提供会话认证依赖，不执行业务逻辑
- **`service/`** — 消费用例所需 Protocol，不知道使用了哪种基础设施实现

### 5. API 直接调用应用服务

```python
# app/api/routes_photo.py
async def get_photo_content(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> StreamingResponse:
    result = await photos.get_content(photo_id)
    ...
```

API 只知道应用服务公开的方法，不导入 `service/protocols`，也不感知 `R2Client`、`CookieAuth` 等具体实现。API 可以只读引用领域的值对象/模型（如 `SearchQuery`），但不得在接口层实现业务规则或调用领域写操作。

### 6. 依赖流向总览

```
app/api/*.py
  └── 从 app.state 取 PhotoService / AlbumService / AuthService 并调用

PhotoService / AlbumService / AuthService
  └── 消费 service/protocols 中的 Protocol（或领域模型 Album）

app/bootstrap.py
  └── 把 R2PhotoStorage / R2MetadataRepository / CookieAuth 注入应用服务

app/infrastructure/*.py
  └── 结构上实现对应 Protocol 的方法签名
```

替换基础设施实现时只修改组合根注入的具体对象；应用服务的业务编排和 API 路由不随之改变。

---

## 五、检查清单

在提交代码前，请确认：

□ 是否遵循 DDD 分层架构？核心业务逻辑在领域层？

□ 各层依赖方向是否正确？（领域层不依赖任何上层）

□ 每个类是否只有一个职责？

□ 是否可以通过扩展而非修改来增加新功能？

□ 接口是否按调用者维度拆分，避免臃肿？

□ 代码中是否存在“上帝类”或“胖接口”？

□ 基础设施能力契约是否统一定义在 `service/protocols`，并且只由 Service 消费？

□ API 和 Domain 是否都没有导入 `service/protocols`？

□ Service 类是否通过构造函数依赖 Protocol，而不是直接依赖具体 Infrastructure 类？

□ Infrastructure 是否以结构子类型实现 Protocol，并保持方法签名一致？

□ Service 模块与 `service/__init__.py` 是否完全没有导入 Infrastructure，也没有承担对象装配？

□ API 是否只调用应用服务、只读引用领域类型，不直接访问 Infrastructure？

□ 具体依赖的装配是否只发生在 `app/bootstrap.py` 组合根中？

□ 函数参数与返回值是否标注完整类型？是否使用绝对导入？

---

## 六、Git 协作与发布流程

本项目保留两个长期分支：

| 分支 | 用途 | 部署环境 | 访问地址 |
|------|------|----------|----------|
| `develop` | 集成分支、日常开发、测试验证 | Cloudflare 测试环境 | https://test.piggyvoyager.app |
| `main` | 生产发布分支 | Cloudflare 生产环境 | https://piggyvoyager.app |

部署为 Cloudflare Workers + Containers，配置在 `wrangler.jsonc` 的 `env.test` / `env.production`；部署与资源说明见 `docs/deploy.md`。

### 1. 分支保护（Ruleset）

`develop`（Develop Protection）：

- 必须通过 PR，至少 1 个 approval、Code Owner review、解决评论后才可合并
- 必需检查：`static-check`、`test`
- Allowed merge methods 仅 **Rebase**
- 禁止直接 push、force push、删除
- 不启用 `Require linear history`，通过只允许 rebase 保证新提交线性

`main`（Main Protection）：

- 必须通过 PR，至少 1 个 approval、Code Owner review、解决评论后才可合并
- 必需检查：`static-check`、`test`
- Allowed merge methods 仅 **Merge commit**
- 禁止直接 push、force push、删除
- 不启用 `Require linear history`；每个发布保留一个 merge commit 作为发布边界

`.github/CODEOWNERS`：

- `.github/workflows/` 与 `.github/CODEOWNERS` 必须由 owner（`@boomboomyeh`）review
- 其他路径依赖 1 个 approval；外部贡献者没有 write 权限，审批必须来自 owner

**单人仓库例外**：两条 ruleset 均配置了 Repository admin always bypass，用于仓库 owner 合并自己的 PR（GitHub 不允许作者 approve 自己的 PR）：

- `develop` 合并：`gh pr merge <号> --rebase --admin`
- `main` 合并：`gh pr merge <号> --merge --admin`

除合并自己的 PR 外，不得绕过 PR、必需检查或其他保护规则。

### 2. 日常开发

1. 从最新 `develop` 创建短生命周期分支：

   ```bash
   git fetch origin
   git checkout -b feature/<slug> origin/develop
   ```

2. 小步提交，保持 feature 分支线性。
3. 同步 `develop` 时使用 rebase，禁止把 `develop` merge 进 feature：

   ```bash
   git fetch origin
   git rebase origin/develop
   git push --force-with-lease
   ```

4. 向 `develop` 提 PR，检查通过后使用 **Rebase and merge** 合并（或 admin bypass）。
5. 合并后删除 feature 分支；push `develop` 自动触发 `CD Test`。

规则：

- feature 分支不得包含 merge commit。
- 不要在共享 feature 分支上强制推送而不通知协作者。
- `develop` 只接受 rebase 合并，保持线性历史。

### 3. 发布流程

1. `develop` 上的改动自动部署测试环境（`cd-test.yml`），完成测试验证。
2. 从 `develop` 向 `main` 提 PR。
3. PR 通过必需检查（`static-check`、`test`）。
4. 使用 **Create a merge commit** 合并，禁止 squash。
   - `develop` 是长期分支，squash 会产生新 SHA 和永久历史分叉。
   - 每个发布在 `main` 上形成一个 merge commit，作为发布边界。
5. 合并推送 `main` 自动触发 `CD Production`（`cd-prod.yml`），部署生产环境。
6. 发布后可在 `main` 上打 release tag（例如 `20261218`）作为回滚标记；tag 本身不触发 CD，回滚时在 `CD Production` 手动 `workflow_dispatch` 的 `ref` 输入中填写该 tag 或 commit SHA。

### 4. Hotfix

1. 从 `main` 创建 hotfix 分支。
2. 修复后向 `main` 提 PR，使用 **Create a merge commit** 合并。
3. 合并后自动部署生产；按需打 release tag。
4. 同步到 `develop`：
   - 从 `develop` 创建同步分支，cherry-pick hotfix commit；
   - 向 `develop` 提 PR，使用 **Rebase and merge**；
   - 禁止把 `main` merge 进 `develop`，`develop` 只允许 rebase。

### 5. 禁止事项

- 禁止 squash `develop` → `main`。
- 禁止把 `develop` merge 进 feature 分支；使用 rebase。
- 禁止直接 push 或 force push `develop` / `main`。
- 禁止在日常开发中绕过 PR、approval 或必需检查（owner 合并自己 PR 的 admin bypass 仅限于合并环节）。
- 禁止在 `develop` 上制造 merge commit；hotfix 同步使用 cherry-pick + rebase PR。
- 禁止提交 `.env`、`.env.*`（`.env.example` 除外）、`.dev.vars` 等凭据文件。

### 6. CI/CD 工作流

| 工作流 | 触发 | 内容 |
|--------|------|------|
| `.github/workflows/ci.yml` | PR 目标 `main` / `develop` | `static-check`（ruff check、ruff format --check、mypy app main.py）+ `test`（pytest） |
| `.github/workflows/cd-test.yml` | push `develop` / 手动 | `wrangler deploy --env test` |
| `.github/workflows/cd-prod.yml` | push `main` / 手动 | `wrangler deploy --env production` |

- 必需的 GitHub Secrets：`CLOUDFLARE_API_TOKEN`、`CLOUDFLARE_ACCOUNT_ID`
- Worker Secret（4 个/环境）通过 `wrangler secret put <NAME> --env <production|test>` 管理
- 本项目目前没有 `journey-test` 或文档构建 job
