"""
样式化的提示信息组件。
"""

import streamlit as st


def show_success(message: str):
    """绿色成功提示。"""
    st.success(message)


def show_info(message: str):
    """蓝色信息提示。"""
    st.info(message)


def show_warning(message: str):
    """黄色警告提示。"""
    st.warning(message)


def show_error(message: str):
    """红色错误提示。"""
    st.error(message)


def show_spinner(message: str):
    """返回 loading spinner 上下文管理器。"""
    return st.spinner(message)


def show_progress_bar(current: int, total: int, label: str = ""):
    """显示进度条。"""
    if total > 0:
        progress = min(current / total, 1.0)
        st.progress(progress, text=label.format(current, total) if "{}" in label else f"{current}/{total} {label}")
