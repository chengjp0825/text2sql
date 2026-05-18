"""Streamlit frontend for Text-to-SQL AI Agent."""

import os
import re
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from agent.workflow import Workflow
from database.init_db import init_db


def init_session_state() -> None:
    """Initialize Streamlit session state."""
    if "workflow" not in st.session_state:
        st.session_state.workflow = None
    if "history" not in st.session_state:
        st.session_state.history = []
    init_db()


def get_workflow() -> Workflow:
    """Get or create workflow instance."""
    if st.session_state.workflow is None:
        st.session_state.workflow = Workflow()
    return st.session_state.workflow


def extract_comments(sql: str) -> list:
    """Extract SQL comments."""
    comments = re.findall(r'--\s*(.+)', sql)
    return [c.strip() for c in comments if c.strip()]


def main() -> None:
    """Main application entry point."""
    st.set_page_config(
        page_title="Text-to-SQL AI Agent",
        page_icon="🤖",
        layout="wide"
    )

    init_session_state()

    st.title("🤖 Text-to-SQL AI Agent")
    st.markdown("输入自然语言，自动生成并执行SQL查询")

    user_input = st.text_area(
        "请输入您的查询需求：",
        placeholder="例如：查询A部门的员工有哪些？或者：给所有员工发放5月份工资",
        height=100
    )

    col1, col2 = st.columns([1, 5])
    with col1:
        run_button = st.button("执行", type="primary", use_container_width=True)

    if run_button and user_input:
        with st.spinner("正在处理..."):
            try:
                workflow = get_workflow()
                df, rowcount, op_type, sql = workflow.run(user_input)

                st.session_state.history.append({
                    "input": user_input,
                    "sql": sql,
                    "rowcount": rowcount,
                    "op_type": op_type
                })

                # Check for comments indicating partial fulfillment
                comments = extract_comments(sql)

                st.success(f"✅ SQL执行成功！受影响行数：{rowcount}")

                with st.expander("生成的SQL", expanded=True):
                    st.code(sql, language="sql")

                # Show warning if query was partially fulfilled
                if comments:
                    for comment in comments:
                        st.warning(f"ℹ️ {comment}")

                if df is not None and not df.empty:
                    st.subheader("查询结果")
                    st.dataframe(df, use_container_width=True)
                elif df is not None and df.empty:
                    st.info("查询结果为空")
                else:
                    st.info(f"操作类型：{op_type}，受影响行数：{rowcount}")

            except Exception as e:
                st.error(f"❌ 执行出错：{str(e)}")

    if st.session_state.history:
        st.divider()
        st.subheader("历史记录")
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            with st.expander(f"#{len(st.session_state.history) - i}: {item['input'][:50]}..."):
                st.text(f"输入：{item['input']}")
                st.text(f"SQL：{item['sql']}")
                st.text(f"结果：{item['op_type']}, {item['rowcount']}行")


if __name__ == "__main__":
    main()
