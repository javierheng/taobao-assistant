"""
Step 1: 热搜关键词发现。
"""

import streamlit as st
from src.crawler.keywords import aggregate_keywords, KeywordResult
from src.logger import log


def render_step1():
    """渲染步骤 1：热搜关键词发现。"""
    st.markdown("## 🔍 步骤一：发现热搜关键词")
    st.markdown("自动获取淘宝热搜词，或输入明星名字生成搜索关键词。")

    # 初始化 session state
    if "keywords" not in st.session_state:
        st.session_state["keywords"] = []
    if "selected_keywords" not in st.session_state:
        st.session_state["selected_keywords"] = []

    # ---- 输入区域 ----
    st.markdown("### 输入明星名字")
    star_names_text = st.text_area(
        "每行一个明星名字（如：周杰伦）",
        placeholder="周杰伦\n蔡徐坤\n王一博\n...",
        height=100,
        key="star_names_input",
        label_visibility="collapsed",
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔍 获取淘宝热搜", use_container_width=True):
            with st.spinner("正在获取淘宝热搜关键词..."):
                try:
                    keywords = aggregate_keywords(star_names=None, use_api=True)
                    st.session_state["keywords"] = keywords
                    log.info(f"获取到 {len(keywords)} 个热搜关键词")
                except Exception as e:
                    st.error(f"获取热搜失败: {e}")
                    log.error(f"获取热搜失败: {e}")

    with col2:
        if st.button("✨ 从明星名字生成", use_container_width=True):
            if star_names_text.strip():
                star_names = [n.strip() for n in star_names_text.split("\n") if n.strip()]
                with st.spinner(f"正在生成 {len(star_names)} 个明星的关键词..."):
                    keywords = aggregate_keywords(star_names=star_names, use_api=False)
                    st.session_state["keywords"] = keywords
            else:
                st.warning("请先输入明星名字")

    # ---- 关键词列表 ----
    keywords: list[KeywordResult] = st.session_state.get("keywords", [])

    if keywords:
        st.markdown(f"### 共找到 {len(keywords)} 个关键词")

        # 构建表格数据
        selected = {}
        for i, kw in enumerate(keywords):
            with st.container():
                cols = st.columns([0.1, 0.5, 0.15, 0.1, 0.15])
                with cols[0]:
                    checked = st.checkbox(
                        "选择",
                        value=kw.keyword in st.session_state["selected_keywords"],
                        key=f"kw_chk_{i}",
                        label_visibility="collapsed",
                    )
                    selected[kw.keyword] = checked
                with cols[1]:
                    st.markdown(f"**{kw.keyword}**")
                with cols[2]:
                    if kw.popularity:
                        st.caption(f"热度: {kw.popularity}")
                with cols[3]:
                    trend_map = {"up": "📈", "down": "📉", "stable": "➡️"}
                    st.caption(trend_map.get(kw.trend_direction, ""))
                with cols[4]:
                    st.caption(kw.category or kw.source)

        # 更新选中状态
        st.session_state["selected_keywords"] = [k for k, v in selected.items() if v]

        st.markdown(f"**已选择: {len(st.session_state['selected_keywords'])} 个关键词**")

        # 完成按钮
        if st.session_state["selected_keywords"]:
            if st.button("确认选择，进入下一步 →", use_container_width=True, type="primary"):
                from src.ui.components.progress_bar import mark_step_complete
                mark_step_complete(1)
                st.rerun()
        else:
            st.info("请至少选择一个关键词")
    else:
        st.info("暂无关键词数据。请输入明星名字后点击「从明星名字生成」，或点击「获取淘宝热搜」。")

    # 手动输入关键词
    st.markdown("---")
    st.markdown("### 或者手动输入关键词")
    manual_keywords = st.text_input(
        "手动输入关键词（用逗号分隔）",
        placeholder="周杰伦签名照, 蔡徐坤周边, 明星海报",
        key="manual_kw_input",
    )
    if manual_keywords:
        manual_list = [k.strip() for k in manual_keywords.split(",") if k.strip()]
        if manual_list and st.button(f"添加 {len(manual_list)} 个手动关键词", use_container_width=True):
            for kw_text in manual_list:
                kw = KeywordResult(keyword=kw_text, source="manual_input")
                if kw.keyword not in [k.keyword for k in st.session_state["keywords"]]:
                    st.session_state["keywords"].append(kw)
            st.rerun()
