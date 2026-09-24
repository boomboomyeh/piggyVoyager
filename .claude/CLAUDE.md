# 项目架构设计准则

本文件定义了项目的核心架构约束和设计原则，所有代码实现必须遵循以下规范。

---

## 一、领域驱动设计（DDD）分层架构

项目严格遵循 DDD 分层架构，各层职责明确，依赖关系由外向内单向流动。

### 分层定义

| 层次 | 职责 | 允许依赖 |
|------|------|---------|
| **接口层（Interface）** | 处理 HTTP 请求、参数校验、响应封装、身份认证 | → 应用层 |
| **应用层（Application）** | 用例编排、事务管理、事件发布、权限校验 | → 领域层 |
| **领域层（Domain）** | 核心业务逻辑、聚合根、值对象、领域事件、仓储接口 | 不依赖任何上层 |
| **基础设施层（Infrastructure）** | 数据库实现、消息队列、外部 API 客户端、文件存储 | → 领域层（实现其接口） |

### 依赖方向
接口层 → 应用层 → 领域层 ← 基础设施层

**核心规则**：
- 领域层是系统的核心，不依赖任何其他层。
- 基础设施层实现领域层定义的接口（依赖倒置）。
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

✅ 领域层定义接口，基础设施层实现接口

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
## 四、Protocol-Factory-Infrastructure 模式（依赖倒置落地规范）

依赖倒置原则在 Python 中的标准落地方式：**Protocol 定义抽象 → 工厂函数完成注入 → Infrastructure 提供实现**。

### 目录结构约定

```
app/
  api/              # 接口层：只 import protocols，绝不 import infrastructure
  service/          # 应用层：工厂函数 + 自动发现 + 用例编排
    __init__.py     # bootstrap() — 自动发现机制，按约定注入所有服务
    protocols/      # 协议定义（typing.Protocol）
      __init__.py
      service_a.py  # ServiceAProtocol
      service_b.py  # ServiceBProtocol
    service_a.py    # create_service_a() 工厂函数
    service_b.py    # create_service_b() 工厂函数
  domain/           # 领域层：纯业务模型，不依赖任何上层
  infrastructure/   # 基建层：Protocol 的具体实现
    service_a.py    # ConcreteServiceA（结构上满足 ServiceAProtocol）
    service_b.py    # ConcreteServiceB_V1、ConcreteServiceB_V2（结构上满足 ServiceBProtocol）
```

### 1. 用 `typing.Protocol` 定义协议

协议定义在 `service/protocols/` 下，只声明方法签名，不提供实现。

```python
# service/protocols/service_a.py
from typing import Protocol

class ServiceAProtocol(Protocol):
    async def do_x(self, param: str) -> list[float]: ...
    async def do_y(self, param: bytes) -> list[float]: ...
```

**关键点**：
- 使用 `typing.Protocol`，不用 `ABC` / `abc.abstractmethod`
- 基础设施类**不需要显式继承**协议类 — Python 的结构子类型会自动匹配
- 协议类不包含任何实现代码，只定义"能做什么"（契约）

### 2. 工厂函数完成注入

工厂函数位于 `service/` 下，是应用层与基建层的**唯一桥梁**。

```python
# service/service_a.py
from app.config import Settings
from app.infrastructure.service_a import ConcreteServiceA
from app.service.protocols.service_a import ServiceAProtocol

def create_service_a(settings: Settings) -> ServiceAProtocol:
    return ConcreteServiceA(settings)
```

**工厂函数约束**：
- 每个工厂函数只创建一种类型的对象
- 入参：`Settings`（配置对象）
- 返回类型：协议类型（**绝不**返回具体实现类型）
- 函数体只有一行 `return ConcreteImpl(settings)`
- 工厂函数是简单的函数，不是类 — 不需要 `Factory` 后缀或类包装

### 3. Infrastructure 实现协议

```python
# infrastructure/service_a.py
class ConcreteServiceA:
    """结构子类型：满足 ServiceAProtocol，但不显式继承它。"""
    def __init__(self, settings: Settings): ...

    async def do_x(self, param: str) -> list[float]:
        # 具体业务逻辑
        ...

    async def do_y(self, param: bytes) -> list[float]:
        # 具体业务逻辑
        ...
```

**关键点**：
- 实现类**不继承**协议类（`class ConcreteServiceA:` 而非 `class ConcreteServiceA(ServiceAProtocol):`）
- 方法签名与协议完全一致即自动满足
- 多实现（如 `ConcreteServiceB_V1` 和 `ConcreteServiceB_V2` 都满足 `ServiceBProtocol`）通过切换工厂函数即可替换

### 4. 自动发现与组合根

服务数量增长时，手动在 `main.py` 中列举所有 `create_*()` 调用会导致组合根膨胀。解决方式是基于**约定驱动**的自动发现 — 文件存在即注册，无需手动枚举。

**约定**：
- `service/<name>.py` 必须导出一个 `create_<name>(settings)` 工厂函数
- `protocols/` 目录被跳过

**`service/__init__.py`** 是这套机制的 owner，暴露一个 `bootstrap()` 函数：

```python
# service/__init__.py
import importlib
import pkgutil

def bootstrap(settings: "Settings", app_state: object) -> None:
    """按约定自动发现并注入所有服务。"""
    import app.service as svc_pkg
    for _, name, _ in pkgutil.iter_modules(svc_pkg.__path__):
        if name == "protocols":
            continue
        mod = importlib.import_module(f"app.service.{name}")
        factory = getattr(mod, f"create_{name}")
        setattr(app_state, name, factory(settings))
```

**`main.py`** 只做编排，不关心具体有哪些服务：

```python
# main.py
from app.config import Settings
from app.service import bootstrap

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    bootstrap(settings, app.state)
    yield
    # cleanup...
```

职责归属：
- **`service/__init__.py`** — 定义约定 + 实现自动发现，是通用机制，可在项目间复用
- **`main.py`** — 一句话告诉系统"启动时按约定注入所有服务"

### 5. 接口层只依赖协议

```python
# api/routes.py
from fastapi import Request
from app.service.protocols.service_a import ServiceAProtocol

@router.post("/some-endpoint")
async def handler(request: Request):
    svc: ServiceAProtocol = request.app.state.service_a
    result = await svc.do_x("hello")
    # 接口层完全不知道 ConcreteServiceA 的存在
```

### 6. 依赖流向总览

```
main.py（组合根）
  └── bootstrap(settings, app.state)

service/__init__.py（自动发现机制）
  ├── 按约定扫描 service/*.py
  ├── 跳过 protocols/ 目录
  ├── 调用 create_<name>(settings) 工厂函数
  └── setattr(app.state, name, instance)

api/routes.py
  └── 从 app.state 获取，类型标注为 Protocol
  └── 绝不 import infrastructure 下的任何模块

infrastructure/*.py
  └── 实现 Protocol 的方法签名（结构子类型）
  └── 绝不反向引用 service 或 api
```

### 7. 完整示例

以一个抽象服务为例，展示从协议定义到服务启动的完整链路：

```
请求进入 POST /api/some-endpoint
  → routes.py: svc: ServiceAProtocol = request.app.state.service_a
  → routes.py: result = await svc.do_x(param)
  → ConcreteServiceA.do_x() 执行实际业务逻辑
  → 返回结果

路由代码完全不感知 ConcreteServiceA 的存在。
如果要换成另一套实现：
  1. infrastructure/ 下新增 AnotherServiceA 类
  2. service/service_a.py 工厂函数中 return AnotherServiceA(settings)
  3. routes.py 无需任何修改
```

### 8. 反模式：何时不能用 Protocol

以下情况不要用 Protocol，直接用普通抽象类或 Pydantic 模型：

- 需要在运行时做 `isinstance` 检查 → 用 `ABC`
- 需要共享部分实现代码 → 用 `ABC` + 具体方法
- 数据结构 / 值对象（只有数据没有行为） → 用 Pydantic `BaseModel`

**判断标准**：Protocol 适合定义"能做什么"（行为契约），不适合定义"是什么"（数据结构）。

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

□ 抽象契约是否用 `typing.Protocol` 定义？（行为契约用 Protocol，数据模型用 Pydantic）

□ 工厂函数返回类型是否为 Protocol 而非具体实现类？

□ 接口层是否只 import Protocol，绝不 import infrastructure？

□ 依赖注入是否只在组合根（main.py）中完成？
