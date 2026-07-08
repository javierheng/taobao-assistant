"""
Step 4: 标题改写。
"""

import streamlit as st
from src.config import load_config
from src.rewriter.ollama_rewriter import OllamaRewriter
from src.rewriter.fallback_rewriter import FallbackRewriter
from src.exceptions import OllamaUnavailableError
from src.logger import log


def render_step4():
    """渲染步骤 4：标题改写。"""
    st.markdown("## ✏️ 步骤四：改写产品标题")
    st.markdown("使用 AI 改写标题，保留核心关键词，改变表达方式。")

    config = load_config()

    # 获取选中的图片对应的商品标题
    download_results = st.session_state.get("download_results", [])
    selected_indices = st.session_state.get("selected_images", set())
    watermark_status = st.session_state.get("watermark_status", {})

    if not download_results or not selected_indices:
        st.warning("没有可改写的标题。请先完成前面的步骤。")
        return

    # 只选择去水印成功的图片
    valid_results = []
    for i in sorted(selected_indices):
        if i < len(download_results):
            result = download_results[i]
            img_path = result.local_path
            if watermark_status.get(img_path) in ("ok", "not_found"):
                valid_results.append(result)

    if not valid_results:
        st.warning("没有可改写的标题。请先在步骤三中处理图片。")
        return

    # 初始化改写器
    if "rewriter" not in st.session_state:
        st.session_state["rewriter"] = None
    if "rewritten_titles" not in st.session_state:
        st.session_state["rewritten_titles"] = {}
    if "use_ollama" not in st.session_state:
        st.session_state["use_ollama"] = False

    # 检测改写引擎
    ollama_rewriter = OllamaRewriter(config.ollama)
    ollama_available = ollama_rewriter.check_available()

    if ollama_available:
        st.success("🟢 AI 改写服务就绪 (Ollama + Qwen2.5)")
        st.session_state["use_ollama"] = True
        st.session_state["rewriter"] = ollama_rewriter
    else:
        st.info("🟡 使用备选改写方案 (本地分词 + 同义词替换)")
        st.caption("💡 安装 Ollama 可获得更好的改写效果: https://ollama.com")
        st.session_state["use_ollama"] = False
        st.session_state["rewriter"] = FallbackRewriter()

    st.markdown(f"**待改写: {len(valid_results)} 个标题**")

    # ---- 全部改写按钮 ----
    if st.button("✨ 全部改写", type="primary", use_container_width=True):
        rewriter = st.session_state["rewriter"]
        progress = st.progress(0, text="正在改写...")
        total = len(valid_results)

        for i, result in enumerate(valid_results):
            progress.progress(i / total, text=f"改写中: {i+1}/{total}")

            try:
                rewritten = rewriter.rewrite_title(
                    result.product.title,
                    result.product.keyword,
                )
                st.session_state["rewritten_titles"][result.product.title] = rewritten
            except Exception as e:
                log.warning(f"标题改写失败: {e}")
                st.session_state["rewritten_titles"][result.product.title] = result.product.title

        progress.progress(1.0, text="改写完成！")
        progress.empty()
        st.success(f"✅ {total} 个标题改写完成！")

    # ---- 显示改写结果 ----
    rewritten_titles = st.session_state.get("rewritten_titles", {})

    if rewritten_titles:
        st.markdown("### 改写结果")

        for i, result in enumerate(valid_results):
            original = result.product.title
            rewritten = rewritten_titles.get(original, original)
            keyword = result.product.keyword

            with st.container():
                st.markdown(f"#### #{i+1}")

                col1, col2 = st.columns([1, 1])

                with col1:
                    st.markdown("**原标题**")
                    st.text_area(
                        "原标题",
                        value=original,
                        height=80,
                        disabled=True,
                        key=f"orig_{i}",
                        label_visibility="collapsed",
                    )

                with col2:
                    st.markdown("**改写后**")
                    edited = st.text_area(
                        "改写后",
                        value=rewritten,
                        height=80,
                        key=f"rew_{i}",
                        label_visibility="collapsed",
                    )
                    # 同步编辑
                    if edited != rewritten:
                        st.session_state["rewritten_titles"][original] = edited

                st.caption(f"参考热搜词: {keyword}")

                # 重新生成按钮
                btn_cols = st.columns([0.5, 3])
                with btn_cols[0]:
                    if st.button("🔄 重新改写", key=f"regen_{i}"):
                        try:
                            rewriter = st.session_state["rewriter"]
                            new_title = rewriter.rewrite_title(original, keyword)
                            st.session_state["rewritten_titles"][original] = new_title
                            st.rerun()
                        except Exception as e:
                            st.error(f"改写失败: {e}")

                st.markdown("---")

        # 完成按钮
        if st.button("确认标题，进入下一步 →", use_container_width=True, type="primary"):
            from src.ui.components.progress_bar import mark_step_complete
            mark_step_complete(4)
            st.rerun()
