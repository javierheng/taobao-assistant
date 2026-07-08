"""
步骤进度指示器 — 在侧边栏渲染 5 步向导进度。
"""

import streamlit as st
from src.ui.i18n import STEP_NAMES, STEP_ICONS


def render_step_indicator():
    """在侧边栏渲染步骤进度指示器。"""
    current = st.session_state.get("current_step", 1)
    completed = st.session_state.get("steps_completed", set())

    st.markdown("### 📋 工作流程")
    st.markdown("<br>", unsafe_allow_html=True)

    for step_num in range(1, 6):
        icon = STEP_ICONS.get(step_num, "")
        name = STEP_NAMES.get(step_num, "")

        if step_num == current:
            # 当前步骤：高亮
            st.markdown(
                f"""<div style="
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 10px 15px;
                    border-radius: 10px;
                    margin: 5px 0;
                    font-weight: bold;
                    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
                ">{icon} {name} ← 当前</div>""",
                unsafe_allow_html=True,
            )
        elif step_num in completed:
            # 已完成
            st.markdown(
                f"""<div style="
                    background: #e8f5e9;
                    color: #2e7d32;
                    padding: 10px 15px;
                    border-radius: 10px;
                    margin: 5px 0;
                    border: 1px solid #c8e6c9;
                ">{icon} {name} ✅</div>""",
                unsafe_allow_html=True,
            )
        elif step_num < current:
            # 正在进行的步骤之前的（理论上不应该出现）
            st.markdown(
                f"""<div style="
                    background: #f5f5f5;
                    color: #999;
                    padding: 10px 15px;
                    border-radius: 10px;
                    margin: 5px 0;
                ">{icon} {name}</div>""",
                unsafe_allow_html=True,
            )
        else:
            # 未开始
            st.markdown(
                f"""<div style="
                    background: #fafafa;
                    color: #bbb;
                    padding: 10px 15px;
                    border-radius: 10px;
                    margin: 5px 0;
                    border: 1px dashed #ddd;
                ">{icon} {name}</div>""",
                unsafe_allow_html=True,
            )

    st.markdown("---")


def render_navigation():
    """在侧边栏底部渲染导航按钮。"""
    current = st.session_state.get("current_step", 1)
    completed = st.session_state.get("steps_completed", set())

    st.write("")  # 间距

    cols = st.columns(2)

    with cols[0]:
        if current > 1:
            if st.button("← 上一步", use_container_width=True, key="nav_back"):
                st.session_state["current_step"] = current - 1
                st.rerun()

    with cols[1]:
        if current in completed and current < 5:
            if st.button("下一步 →", use_container_width=True, key="nav_next"):
                st.session_state["current_step"] = current + 1
                st.rerun()

    if current == 5:
        if st.button("🔄 开始新的任务", use_container_width=True, key="nav_reset"):
            _reset_session()
            st.rerun()

    # ---- 快速跳转 ----
    st.markdown("---")
    st.markdown("### ⚡ 快速跳转")

    jump_step = st.selectbox(
        "直接跳到某一步",
        options=[1, 2, 3, 4, 5],
        format_func=lambda x: f"{STEP_ICONS[x]} {STEP_NAMES[x]}",
        key="quick_jump_select",
        label_visibility="collapsed",
    )
    if st.button(f"跳转到 {STEP_NAMES[jump_step]}", use_container_width=True, key="quick_jump_btn"):
        st.session_state["current_step"] = jump_step
        st.session_state["steps_completed"] = set(range(1, jump_step))
        st.rerun()

    # 从本地图片开始
    if st.button("📁 从本地图片开始（跳过搜索）", use_container_width=True, key="quick_local"):
        st.session_state["current_step"] = 3
        st.session_state["steps_completed"] = {1, 2}
        st.rerun()


def mark_step_complete(step_num: int):
    """标记步骤为已完成，并自动前进到下一步。"""
    completed = st.session_state.get("steps_completed", set())
    completed.add(step_num)
    st.session_state["steps_completed"] = completed
    if step_num < 5:
        st.session_state["current_step"] = step_num + 1


def _reset_session():
    """重置所有 session state。"""
    keys_to_keep = {"_is_running"}
    for key in list(st.session_state.keys()):
        if key not in keys_to_keep:
            del st.session_state[key]

    st.session_state["current_step"] = 1
    st.session_state["steps_completed"] = set()
