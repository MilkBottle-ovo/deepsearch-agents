# DeepSearch Agents

一个用 FastAPI 和 Deep Agents 构建的多智能体研究后端。以“根据业务库里的销售记录写一份药品销售简报”为例，主 Agent 可以把取数交给数据库助手，拿到结果后撰写 Markdown，再按要求导出 PDF。客户端通过 WebSocket 查看任务进度和最终回答。

## 一次研究任务如何执行

```mermaid
flowchart TD
    Start["客户端提交研究问题"] --> API["FastAPI 创建后台任务并返回 thread_id"]
    API --> Agent["主 Agent 读取会话上下文"]
    Agent --> Choice{"下一步需要什么？"}
    Choice -->|业务数据| DB["数据库助手查询 MySQL"]
    Choice -->|公开资料| Web["联网助手搜索 Tavily"]
    Choice -->|内部文档| KB["知识库助手查询 RAGFlow"]
    Choice -->|读取附件或生成报告| File["主 Agent 调用文件工具"]
    DB --> Agent
    Web --> Agent
    KB --> Agent
    File --> Agent
    Choice -->|信息已足够| Result["汇总最终回答"]
    Result --> Client["通过会话 WebSocket 发送 task_result"]
```

主 Agent 每次根据已有信息决定是否调用工具。查询销售数据时，数据库助手可以先列表、查看样例数据，再执行 SQL。查询内部文档时，知识库助手先列出 RAGFlow 中可用的聊天助手，再向对应助手提问。会话目录、子任务分派和工具启动也会触发 WebSocket 事件。

## 本地启动

在仓库根目录执行以下命令。项目使用 Python 3.12，依赖版本由 `uv.lock` 锁定。

```bash
uv sync --locked --python 3.12
test -f .env || cp .env.example .env
```

编辑根目录的 `.env`。模型、Tavily 和 RAGFlow 客户端都在模块加载时初始化，启动前应先配置。

| 用途 | 环境变量 | 配置说明 |
| --- | --- | --- |
| 主模型 | `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`LLM_QWEN_1`、`LLM_QWEN_2`、`LLM_QWEN_3` | 使用支持工具调用的 OpenAI 兼容服务。按代码补齐三个模型名，可以填同一模型。目前主 Agent 使用第一个。 |
| 公开网页搜索 | `TAVILY_API_KEY` | 联网助手使用的 Tavily 密钥。 |
| 内部知识库 | `RAGFLOW_API_URL`、`RAGFLOW_API_KEY` | 填写自己的 RAGFlow 服务地址及密钥，并在服务中准备好关联知识库的聊天助手。 |
| 业务数据库 | `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD`、`MYSQL_DATABASE` | 使用仓库的 Docker 示例时，初始化脚本使用 `deepsearch_db`，包含药品、库存和销售记录三张表。 |

需要示例数据库时先启动 MySQL。Docker 首次创建数据卷时会自动导入 `docker/mysql/mysql.sql`。

```bash
docker compose --env-file .env -f docker/docker-compose.yaml up -d mysql
```

启动 API 后，可以在浏览器打开 `http://127.0.0.1:8000/docs` 查看接口。

```bash
uv run uvicorn app.api.server:app --reload
```

## 提交任务并查看结果

**1. 订阅会话。** 在第二个终端从仓库根目录运行以下命令，保持连接，以便看到从任务启动到结束的事件。

```bash
uv run python -m websockets ws://127.0.0.1:8000/ws/demo-001
```

**2. 提交问题。** 在第三个终端使用同一个 `thread_id` 发起请求。

```bash
curl -sS http://127.0.0.1:8000/api/task \
  -H 'Content-Type: application/json' \
  -d '{"thread_id":"demo-001","query":"查询示例数据库，按销售数量列出前三种药品，并生成一份 Markdown 简报。"}'
```

HTTP 接口立即返回 `{"status":"started","thread_id":"demo-001"}`。WebSocket 连接接收 `session_created`、`assistant_call`、`tool_start` 等进度事件。最终回答位于 `task_result` 事件的 `data.result`。如果生成了报告，可在 `app/output/session_demo-001/` 查看。

同一 `thread_id` 会复用进程内的对话检查点。如果上一个任务还在执行，提交新任务会请求取消旧任务。重启服务后，进程内的对话状态会清空，已经写入磁盘的报告仍可从会话目录读取。

## 代码入口

| 路径 | 作用 |
| --- | --- |
| `app/api/server.py` | 接收任务、管理后台任务和 WebSocket 连接，提供文件接口。 |
| `app/agent/main_agent.py` | 创建主 Agent，绑定子助手与文件工具，处理模型节点输出。 |
| `app/agent/subagents/` | 定义数据库、公开网络和内部知识库三类助手。 |
| `app/prompt/prompts.yml` | 定义主 Agent 和各助手的职责与提示词。 |
| `app/api/monitor.py` | 将执行事件发送给对应会话的客户端。 |
| `app/tools/` | 实现数据库查询、知识库问答、网页搜索、附件读取及报告生成。 |
| `examples/` | 独立运行的 Deep Agents 和 FastAPI 学习示例。 |

当前版本适合先用文本问题跑通主流程。附件上传接口 `POST /api/updated` 的文件复制逻辑仍待修正。如果需要先体验附件读取，可以把文件放进 `app/updated/session_demo-001/`，再提交同一会话的任务。
