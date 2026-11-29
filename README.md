# TraceFix Agent

TraceFix Agent 用可验证的回放和回归评测帮助开发者定位 Agent 故障，并安全审核修复候选。

## 项目解决什么问题

工具调用型 Agent 的一次失败通常跨越模型、检索、状态和外部 API。Trace 可以展示调用过程，但开发者仍需手动复现故障、判断原因和检查回归。

本项目把一次失败转换成可重复执行的测试用例。系统生成修复候选后，会在目标失败集和历史成功集上运行评测。人工审核者决定是否接受候选。

## 系统组成

- **Order Sandbox API** 提供订单状态流转、并发控制、异步事件和故障注入。
- **FlowPilot** 读取 OpenAPI，并根据自然语言目标执行多步接口调用。它会验证业务结果并生成 pytest 测试。
- **TraceFix** 导入 Agent Trace，创建安全回放，分析故障，并评估受限的配置变更。

## 安全边界

- TraceFix 不自动修改或发布生产代码。
- 回放默认禁止访问外部网络，并使用固定工具响应。
- 修复候选只能修改登记过的 Prompt、Tool Schema、检索配置或路由配置。
- 人工审核者批准后，候选才能晋升。

## 当前状态

Order Sandbox 支持创建和查询单商品订单。订单存放在 PostgreSQL 中。

查看以下文档了解范围和开发计划：

- [项目章程](docs/PROJECT_CHARTER.md)
- [交付路线图](docs/ROADMAP.md)
- [贡献指南](CONTRIBUTING.md)
- [中文学习指南](docs/zh-CN/LEARNING_GUIDE.md)
- [架构决策记录](docs/adr/README.md)

## 本地启动

安装 Python 3.12、uv 和带 Compose 的 Docker，并启动 Docker 引擎。在仓库根目录运行：

```powershell
uv sync --locked
docker compose up -d --wait postgres
uv run --locked alembic upgrade head
uv run --locked uvicorn order_sandbox.api:create_app --factory
```

在另一个终端检查接口：

```powershell
curl.exe -i http://127.0.0.1:8000/health
curl.exe -i http://127.0.0.1:8000/ready
```

两个接口正常时都返回 `200`。`/health` 表示 HTTP 进程可响应，`/ready` 通过 `SELECT 1` 检查数据库连接。运行 `docker compose stop postgres` 后，前者仍返回 `200`，后者返回 `503`。执行 `docker compose up -d --wait postgres`，再次请求 `/ready`，应恢复为 `200`。

默认数据库仅供本地开发，端口为 `55432`。应用和 Alembic 都读取 `TRACEFIX_DATABASE_URL`。退出时先用 `Ctrl+C` 停止 API，再运行 `docker compose down`。

## 创建并查询订单

保持 API 和 PostgreSQL 运行。在另一个 PowerShell 终端执行：

```powershell
$order = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/orders' -Method Post -ContentType 'application/json' -Body '{"sku":"SKU-DEMO-01","quantity":2}'
Invoke-RestMethod -Uri "http://127.0.0.1:8000/orders/$($order.id)"
docker compose exec -T postgres psql -U tracefix -d order_sandbox -c "SELECT id, sku, quantity FROM orders WHERE id = '$($order.id)';"
```

创建接口返回 HTTP `201` 和订单 UUID。查询接口返回 HTTP `200`，SQL 输出应包含相同的 UUID、SKU 和数量。

将请求体的 `quantity` 改成 `0`，再次发送请求。FastAPI 返回 `422`，订单表不会新增一行。用一个不存在的 UUID 调用查询接口，结果为 `404`。

迁移 `0002` 创建订单表。回退到 `0001` 会删除订单表及其数据。迁移回退练习使用下面的隔离测试库。

## 验证后端

```powershell
uv run --locked ruff check order_sandbox migrations tests/test_health.py tests/test_postgres.py
uv run --locked ruff format --check order_sandbox migrations tests/test_health.py tests/test_postgres.py
uv run --locked mypy
uv run --locked pytest -m "not postgres"
```

在单独的 PowerShell 会话中启动隔离测试库。迁移测试会实际执行升级、回退和再升级，并检查每一步的数据库版本：

```powershell
$env:TRACEFIX_POSTGRES_PORT = "55433"
$env:TRACEFIX_POSTGRES_DB = "order_sandbox_test"
$env:TRACEFIX_DATABASE_URL = "postgresql+psycopg://tracefix:tracefix-local@127.0.0.1:55433/order_sandbox_test"
docker compose -p tracefix-test up -d --wait postgres
uv run --locked pytest -m postgres
docker compose -p tracefix-test down
```

提交 PR 时，GitHub Actions 会运行这些检查，并额外验证真实 PostgreSQL 停机和重启时的 HTTP 状态。

## 开发流程

除仓库初始化提交外，所有变更都遵循以下流程：

```text
GitHub Issue -> 独立分支 -> Pull Request -> CI 验证 -> 人工审核 -> 合并
```

`main` 必须保持可运行。Pull Request 必须包含验收证据、失败用例、风险和回滚说明。

## 文档语言

README 和学习文档使用中文。公共接口、架构规范和代码标识符使用英文。英文技术规范是发生歧义时的依据。

## 安全问题

不要在公开 Issue 中提交令牌、凭据、个人数据或未脱敏 Trace。按照[安全策略](SECURITY.md)私下报告漏洞。

## 许可证

本项目使用 [Apache License 2.0](LICENSE)。

