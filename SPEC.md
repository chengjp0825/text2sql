## 项目目标：

一个基于大语言模型（LLM）的 Text-to-SQL AI Agent 系统。该系统旨在帮助非技术人员通过输入自然语言，自动完成底层数据库的增删改查（CRUD）操作。系统需自动将自然语言转换为 SQL 语句，在本地数据库中执行，并将执行结果以数据表格和自然语言总结的形式返回给用户。

## 技术栈：

- 编程语言: Python 3.10+
- 前端交互: Streamlit (用于快速构建带输入框和数据表格的 Web 页面)
- 数据库: SQLite (轻量级，便于本地演示与测试)
- 大模型调用: Maker: MiniMax API (初步理解意图并起草 SQL) Checker: DeepSeek API (对初稿 SQL 进行语法校验、逻辑审查和最终定稿)
- 数据处理: Pandas (用于将数据库返回结果转换为表格展示)

------

## 数据库设计：

系统使用 SQLite 数据库。在生成 Text-to-SQL 的 Prompt 时，**必须原封不动地将以下 DDL 注入到 System Prompt 中**。

### 员工表 (employees)

用于记录员工的基本信息和在职状态。

```SQL
CREATE TABLE employees ( 
	emp_id INTEGER PRIMARY KEY AUTOINCREMENT, -- 员工 ID
	name VARCHAR(50) NOT NULL, -- 员工姓名 
	department VARCHAR(50) NOT NULL, -- 部门名称 (如 'A', 'B') 
	level VARCHAR(20), -- 当前级别 
	hire_date DATE NOT NULL, -- 入职日期 (格式: YYYY-MM-DD) 
	leave_date DATE DEFAULT NULL -- 离职日期 (空/NULL 表示在职) 
);
```

### 工资表 (salaries)

用于记录员工每月的发薪情况。

```SQL
CREATE TABLE salaries ( 
	id INTEGER PRIMARY KEY AUTOINCREMENT, -- 发薪记录流水号
	emp_id INTEGER NOT NULL, -- 员工 ID，关联 employees 表 
	pay_date DATE NOT NULL, -- 发薪日期 (通常为每月 1 号，如 '2026-05-01') 
	salary DECIMAL(10, 2) NOT NULL, -- 工资金额 
	FOREIGN KEY (emp_id) REFERENCES employees(emp_id) 
);
```

------

## 核心工作流：

系统必须严格遵循以下单向数据流进行处理，不可让人工介入编写 SQL：

- Step 1: 接收请求 (User Input)
  - 用户在 Streamlit 前端输入自然语言指令。
- Step 2: 意图识别与 SQL 生成 (LLM Text-to-SQL)
  - 系统将”用户输入”连同预设好的包含上述 DDL 的 “System Prompt” 一起发送给大模型。
  - Prompt 约束: 强制要求大模型只输出能够直接执行的 SQLite 标准 SQL 语句（如果是查询则用 `SELECT`，如果是发工资则用 `INSERT/UPDATE`），不要输出任何 markdown 格式、解释性文字或多余废话。
  - **部分完成策略**: 如果用户的请求包含无法实现的部分（如对 VARCHAR 字段求平均值），应生成可执行部分的 SQL，并在 SQL 末尾添加 `--` 注释说明无法完成的部分。
- Step 3: 代码拦截与执行 (Code Execution)
  - 后端 Python 代码接收到大模型返回的 SQL 字符串。
  - 使用 `sqlite3` 库连接本地数据库并执行该 SQL (`cursor.execute`)。
  - 如果是 `SELECT` 操作，获取 `fetchall()` 返回的数据；如果是 `INSERT/UPDATE/DELETE` 操作，获取 `rowcount`（受影响的行数）并自动执行 `commit()`。
- Step 4: 数据格式化 (Formatting)
  - 将从数据库抓取到的原始数据转换为 Pandas DataFrame。
- Step 5: 结果组装与展示 (Final Response)
  - 在 Streamlit 界面上使用 `st.dataframe()` 渲染步骤 4 中的表格。
  - 解析 SQL 中的 `--` 注释，如果存在则通过 `st.warning()` 向用户展示无法完成的部分。
  - 触发第二次大模型调用，将操作类型和受影响的行数/查询结果发给 AI，让其生成一句友好的总结（例如：”已成功为 15 名员工发放了 5 月份的工资”），在前端通过 `st.success()` 展示。

## 目录结构：

为了保持项目整洁，只能在以下规定的目录结构中创建和修改文件：

```plaintext
project_root/
├── CLAUDE.md # 全局上下文
├── SPEC.md # 本架构设计规范文档 (只读依据)
├── CHANGELOG.md # 变更日志
├── requirements.txt # Python 依赖包列表
├── .env # 环境变量文件 (存放 API Key，需在 `.gitignore` 中忽略)
├── pytest.ini # pytest 测试配置
├── app.py # Streamlit 前端主入口文件
├── database/ # 数据库模块
│ ├── init_db.py # 数据库初始化脚本 (负责建表和写入初始 mock 数据)
│ └── enterprise.db # SQLite 本地数据库文件 (运行 init_db 后生成)
├── agent/ # 核心 Agent 逻辑模块
│ ├── prompts.py # 存放 Maker 和 Reviewer 的不同 System Prompt
│ ├── maker_client.py # 封装 Maker(MiniMax) API 调用
│ ├── reviewer_client.py # 封装 Checker(DeepSeek) API 调用
│ ├── workflow.py # 核心编排逻辑 (按顺序调用 Maker -> Reviewer -> Executor)
│ └── executor.py # 负责连接数据库、执行 SQL 并返回 Pandas DataFrame
├── logs/ # 日志目录 (按日期记录，格式: workflow_YYYY-MM-DD.log)
│ └── workflow_YYYY-MM-DD.log # 工作流日志文件
└── tests/ # 单元测试模块
    ├── conftest.py # 共享测试 fixtures
    ├── test_executor.py # Executor 单元测试
    ├── test_maker_client.py # MakerClient 单元测试
    ├── test_reviewer_client.py # ReviewerClient 单元测试
    └── test_workflow.py # Workflow 单元测试
```