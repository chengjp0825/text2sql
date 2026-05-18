# 变更日志

所有项目变更将记录在此文件中。

## [未发布]

## [1.0.0] - 2026-05-18

### 新增
- Text-to-SQL AI Agent 系统，基于 Streamlit 前端
- SQLite 数据库，包含 `employees` 和 `salaries` 两张表
- Maker 智能体（MiniMax API）用于生成初始 SQL
- Reviewer 智能体（DeepSeek API）用于验证和修正 SQL
- Executor 执行器负责数据库操作
- 部分查询处理：无法完成的部分通过 SQL 注释警告用户
- 日期格式工作日志（`logs/workflow_YYYY-MM-DD.log`）
- 单元测试覆盖所有核心模块（20 个测试全部通过）
- 系统提示词包含字段类型处理说明

### 修复
- `extract_sql()` 函数现在正确保留 `--` 注释，用于显示部分完成警告
- `maker_client.py` 正确调用 `extract_sql()` 而非不存在的 `strip_markdown_sql()`
- `app.py` 通过 `load_dotenv()` 正确加载 `.env` 配置
