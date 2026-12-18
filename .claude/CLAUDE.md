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

依赖倒置原则在本项目中的标准落地方式是：**Service 消费 Protocol → Composition Root 注入实现 → Infrastructure 以结构子类型实现 Protocol**。

`service/protocols/` 只描述服务层需要基础设施提供什么。API 直接依赖应用服务，并可只读引用领域的值对象、枚举与结果类型；Domain 只包含业务模型与规则；API 和 Domain 都不导入 `service/protocols`。

### 目录结构约定

```
app/
  main.py                 # ASGI 入口：lifespan 持有进程级连接，注册中间件与路由
  bootstrap.py            # 组合根：导入 Service 与 Infrastructure，创建服务并注入依赖
  config.py               # Pydantic Settings
  api/                    # 接口层：路由、请求/响应模型、鉴权，只调用应用服务（可只读引用领域类型）
    routes/               # auth / admin / knowledge / recall / tenant_config / health
    schemas/
  service/                # 应用层：用例类和基础设施能力协议
    __init__.py           # 应用层包标识，不执行装配
    protocols/            # 服务层消费、基础设施层实现的能力契约
      identity.py         # TenantReader / TenantStore / AccountStore ...
      knowledge.py        # DocumentStore / EntityStore / ClaimStore ...
      security.py         # TokenCodec / PasswordHasher / SignatureVerifier
      sms.py              # SmsSender
    auth/                 # 登录、签发、机器挑战、账号与授权
    knowledge/            # 投递、抽取、消解、结构化、投影、任务
    retrieval/            # 查询理解、多路检索、聚合、组装、图扩展
  domain/                 # 领域层：纯业务模型和值对象，不定义基础设施 Protocol
  infrastructure/         # 基础设施层：以结构子类型实现 service/protocols 的方法签名
    db/repositories/      # SqlTenantStore / SqlDocumentStore / SqlTaskStore ...
    search/ graph/ storage/ redis/ celery/ sms/ security/ llm/ embedding/ rerank/
```

`service/protocols/` 是全工程唯一存放基础设施能力 `typing.Protocol` 的目录。协议按**角色**命名，后缀表达该能力的消费方式：

| 后缀 | 含义 | 真实例子 |
|------|------|---------|
| `XxxStore` | 持久化读写 | `TenantStore`、`DocumentStore`、`ClaimStore`、`TaskStore`、`VerificationCodeStore` |
| `XxxReader` | 只读查询 | `TenantReader`、`GraphReader` |
| `XxxWriter` | 只写或替换 | `QueryRecordWriter`、`EntityResolutionWriter`、`ChunkWriter` |
| 角色名（无后缀） | 单一外部能力 | `SmsSender`、`PasswordHasher`、`TokenCodec`、`SignatureVerifier`、`Reranker`、`ObjectStore`、`TaskDispatcher`、`ServiceProbe` |
| `XxxProtocol` | 模型或算法调用 | `EmbeddingProtocol`、`ExtractionProtocol`、`QueryUnderstandingProtocol` |

`XxxProtocol` 与角色命名目前并存，属历史风格差异；新增协议优先按角色命名，是否统一整理另行决定。

禁止在该目录定义由 API 消费、由 Service 实现的用例协议。API、Domain 和其他层不得把 `service/protocols` 当作自己的依赖入口。

### 1. Service 消费 Protocol

协议只声明服务层需要的方法签名，不提供实现。

```python
# service/protocols/identity.py
from typing import Protocol

from app.domain.identity.models import Tenant


class TenantReader(Protocol):
    """Tenant lookup required by delivery and task triggering."""

    async def get(self, tenant_id: int) -> Tenant | None: ...
```

应用服务通过构造函数依赖该协议：

```python
# service/knowledge/delivery.py
from app.service.protocols.identity import TenantReader


class DeliveryRunner:
    def __init__(
        self,
        delivery: DeliveryService,
        tenants: TenantReader,
        tasks: TaskStore,
        dispatcher: TaskDispatcher,
    ) -> None:
        self._tenants = tenants
        ...

    async def _tenant_issue(self, tenant_id: int) -> ValidationIssue | None:
        tenant = await self._tenants.get(tenant_id)
        ...
```

**关键点**：

- 只有 Service 导入并消费 `service/protocols` 中的能力契约；基础设施仅可引用协议模块内定义的返回数据类型。
- 服务类只依赖所需的窄接口，不依赖具体 Postgres、OpenSearch、Neo4j、OSS 或短信实现。
- Protocol 不包含业务编排、默认实现或 HTTP 模型。

### 2. Infrastructure 实现 Protocol

```python
# infrastructure/db/repositories/identity.py
class SqlTenantStore:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def get(self, tenant_id: int) -> Tenant | None:
        async with self._sessions() as session:
            row = await session.get(TenantRow, tenant_id)
            return _to_tenant(row) if row is not None else None
```

基础设施类通过相同方法签名结构上满足协议，不需要显式继承或导入 Protocol，但可以引用协议模块定义的返回数据类型。具体实现可以依赖运行配置、数据库客户端或外部 SDK，但不包含应用用例编排。

### 3. 组合根完成注入

装配逻辑统一放在 `app/bootstrap.py`。组合根位于分层边界之外，可以同时导入应用服务和基础设施实现；Service 层自身不得导入 Infrastructure。

```python
# app/bootstrap.py
def bootstrap(
    *,
    settings: Settings,
    database: Database,
    opensearch_client: SearchClient,
    neo4j_driver: AsyncDriver,
) -> Services:
    """Create services and inject their infrastructure dependencies."""
    sessions = database.session_factory
    audit = AuditService(SqlAuditStore(sessions))
    tenants = TenantService(tenants=SqlTenantStore(sessions), audit=audit)
    ...
    return Services(tenants=tenants, ...)
```

**组合根约束**：

- `app/bootstrap.py` 只创建对象、选择具体实现并注入依赖，不执行查询、校验或业务逻辑。
- `service/<name>.py` 只定义应用服务，不定义 `create_<name>()`，也不导入任何 Infrastructure 模块。
- `service/__init__.py` 只是包标识，不自动发现或装配服务。
- 所有具体基础设施实现只在组合根中被选择；更换实现只修改组合根。

### 4. 请求级装配

进程级连接池在应用 lifespan 中创建与关闭，请求级服务由中间件在每次请求内构建并挂到 `request.state`：

```python
# app/main.py
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.database = get_database()
    app.state.opensearch_client = get_opensearch_client()
    app.state.neo4j_driver = get_neo4j_driver()
    ...
```

```python
# app/api/middleware.py
async def service_context_middleware(request: Request, call_next):
    services = bootstrap(
        settings=get_settings(),
        database=request.app.state.database,
        opensearch_client=request.app.state.opensearch_client,
        neo4j_driver=request.app.state.neo4j_driver,
    )
    request.state.tenants = services.tenants
    ...
    try:
        return await call_next(request)
    finally:
        await services.close()
```

职责归属：

- **`app/bootstrap.py`** — 唯一组合根，知道应用服务和具体基础设施实现。
- **`main.py`** — 管理 HTTP 应用与进程生命周期（lifespan、中间件注册、路由挂载），只调用组合根。
- **`api/middleware.py`** — 每请求调用组合根、挂载服务、请求结束时释放请求级资源，不执行业务逻辑。
- **`service/`** — 消费用例所需 Protocol，不知道使用了哪种基础设施实现。

### 5. API 直接调用应用服务

```python
# api/routes/admin.py
service: TenantService = request.state.tenants
```

API 只知道应用服务公开的方法，不导入 `service/protocols`，也不感知 Postgres、OpenSearch、Neo4j、OSS 等具体实现。API 可以只读引用领域的值对象、枚举与只读结果类型（如 `Role`、`Classification`、`RecallResult`），但不得在接口层实现业务规则或调用领域写操作。

日志等横切能力放在 `app/logging.py`，不属于任何一个 DDD 层；API、Service、Worker 和 Infrastructure 均可直接使用，不计入 Infrastructure 依赖。

### 6. 依赖流向总览

```
api/routes/*.py
  └── 从 request.state 取 TenantService 并调用

TenantService
  └── 消费 TenantStore Protocol

app/bootstrap.py
  └── 把 SqlTenantStore 注入 TenantService

SqlTenantStore
  └── 结构上实现 TenantStore 的方法签名
```

替换基础设施实现时，只修改组合根注入的具体对象；应用服务的业务编排和 API 路由不随之改变。

### 7. Protocol 的适用边界

以下内容不放入 `service/protocols`：

- API 调用应用服务所需的用例接口。
- 领域实体、值对象、命令和数据结构（协议直接返回或接收的不可变 DTO 除外，如 `CompletionResult`）。
- 需要共享实现代码的基类。
- 只在单个函数内部使用、没有替换需求的普通实现细节。

Protocol 只表达“服务层要求基础设施提供什么能力”。协议模块可以定义该能力直接返回或接收的不可变数据类型（如 `CompletionResult`），这类类型属于契约的一部分，不属于共享业务模型。

## 五、检查清单
在提交代码前，请确认：

□ 是否遵循 DDD 分层架构？核心业务逻辑在领域层？

□ 各层依赖方向是否正确？（领域层不依赖任何上层）

□ 每个类是否只有一个职责？

□ 是否可以通过扩展而非修改来增加新功能？

□ 接口是否按调用者维度拆分，避免臃肿？

□ 依赖是否通过抽象注入，而非直接实例化？

□ 代码中是否存在“上帝类”或“胖接口”？

□ 新增的子类是否可以无缝替换其父类？

□ 基础设施能力契约是否统一定义在 `service/protocols`，并且只由 Service 消费？

□ API 和 Domain 是否都没有导入 `service/protocols`？

□ Service 类是否通过构造函数依赖 Protocol，而不是直接依赖具体 Infrastructure 类？

□ Infrastructure 是否以结构子类型实现 Protocol，并保持方法签名一致？

□ Service 层是否完全没有导入 Infrastructure，也没有承担对象装配？

□ API 是否只调用应用服务、只读引用领域类型，不直接访问 Infrastructure？（`app/logging.py` 属独立横切模块，允许导入）

□ 具体依赖的装配是否只发生在 `app/bootstrap.py` 组合根中？

## 六、Git 协作与发布流程

本项目保留两个长期分支：

| 分支 | 用途 | 部署环境 |
|------|------|----------|
| `develop` | 集成分支、日常开发、测试验证 | 测试 ECS |
| `main` | 生产发布分支 | 生产 ECS |

### 1. 分支保护

`develop`：

- 必须通过 PR，至少 1 个 approval
- 必需检查：`static-check`、`test`、`journey-test`
- Allowed merge methods 仅 **Rebase**
- 禁止直接 push、force push、删除
- 不启用 `Require linear history`，通过只允许 rebase 保证新提交线性

`main`：

- 必须通过 PR，至少 1 个 approval
- 必需检查同上
- Allowed merge methods 仅 **Merge commit**
- 禁止直接 push、force push、删除
- 不启用 `Require linear history`；每个发布保留一个 merge commit 作为发布边界

仓库级设置必须同时允许 merge commit 和 rebase merge。

### 2. 日常开发

1. 从最新 `develop` 创建短生命周期分支：

   ```bash
   git fetch origin
   git checkout -b feature/<issue>/<slug> origin/develop
   ```

2. 小步提交，保持 feature 分支线性。
3. 同步 `develop` 时使用 rebase，禁止把 `develop` merge 进 feature：

   ```bash
   git fetch origin
   git rebase origin/develop
   git push --force-with-lease
   ```

4. 向 `develop` 提 PR，review 和检查通过后使用 **Rebase and merge**。
5. 合并后删除 feature 分支。

规则：

- feature 分支不得包含 merge commit。
- 不要在共享 feature 分支上强制推送而不通知协作者。
- `develop` 只接受 rebase 合并，保持线性历史。

### 3. 发布流程

1. `develop` 上的改动自动部署测试环境，完成测试验证。
2. 从 `develop` 向 `main` 提 PR。
3. PR 通过 approval 和三项必需检查。
4. 使用 **Create a merge commit** 合并，禁止 squash。

   - `develop` 是长期分支，squash 会产生新 SHA 和永久历史分叉。
   - 每个发布在 `main` 上形成一个 merge commit，作为发布边界。

5. 在 `main` 上打 release tag，例如 `20261214`，并创建 GitHub Release。
6. `main` push 触发生产 CD；tag 用于 rollback。

### 4. Hotfix

1. 从 `main` 创建 hotfix 分支。
2. 修复后向 `main` 提 PR，使用 **Create a merge commit**。
3. 打 tag，触发生产 CD。
4. 同步到 `develop`：

   - 从 `develop` 创建同步分支，cherry-pick hotfix commit；
   - 向 `develop` 提 PR，使用 **Rebase and merge**；
   - 禁止把 `main` merge 进 `develop`，`develop` 只允许 rebase。

### 5. 禁止事项

- 禁止 squash `develop` → `main`。
- 禁止把 `develop` merge 进 feature 分支；使用 rebase。
- 禁止直接 push 或 force push `develop` / `main`。
- 禁止绕过 PR、approval 或必需检查。
- 禁止在 `develop` 上制造 merge commit；hotfix 同步使用 cherry-pick + rebase PR。

### 6. 历史遗留

`develop` 历史上可能存在旧的 merge commit；不需要重写历史。新的保护规则从启用之日起约束后续合并。
