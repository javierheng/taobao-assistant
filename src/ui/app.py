"""
淘宝电商助手 — Streamlit 主入口。
5 步向导 + 侧边栏进度指示器。
"""

import streamlit as st
from pathlib import Path
from src.logger import setup_logger
from src.config import load_config
from src.ui.i18n import APP_TITLE, APP_SUBTITLE
from src.ui.components.progress_bar import render_step_indicator, render_navigation
from src.ui.steps.step1_keywords import render_step1
from src.ui.steps.step2_download import render_step2
from src.ui.steps.step3_watermark import render_step3
from src.ui.steps.step4_rewrite import render_step4
from src.ui.steps.step5_package import render_step5


def main():
    """主函数。"""

    # ---- 页面配置 ----
    st.set_page_config(
        page_title="淘宝电商助手",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # ---- 初始化 ----
    _init_session_state()
    _init_logging()
    _init_config()

    # ---- CSS 样式 ----
    _inject_custom_css()

    # ---- 标题 ----
    st.title(APP_TITLE)
    st.caption(APP_SUBTITLE)

    # ---- 侧边栏 ----
    with st.sidebar:
        render_step_indicator()
        st.markdown("---")
        _render_settings()
        st.markdown("---")
        render_navigation()

    # ---- 主内容区 ----
    current_step = st.session_state.get("current_step", 1)

    if current_step == 1:
        render_step1()
    elif current_step == 2:
        render_step2()
    elif current_step == 3:
        render_step3()
    elif current_step == 4:
        render_step4()
    elif current_step == 5:
        render_step5()
    else:
        st.error("未知步骤")
        st.session_state["current_step"] = 1

    # ---- 页脚 ----
    st.markdown("---")
    st.caption("淘宝电商助手 | 技术练习项目 | 仅供学习使用")


def _init_session_state():
    """初始化 Streamlit session state。"""
    defaults = {
        "current_step": 1,
        "steps_completed": set(),
        "keywords": [],
        "selected_keywords": [],
        "products": {},
        "download_results": [],
        "selected_images": set(),
        "cleaned_images": {},
        "watermark_status": {},
        "rewritten_titles": {},
        "package_items": [],
        "browser": None,
        "watermark_remover": None,
        "rewriter": None,
        "use_ollama": False,
        "config": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _init_logging():
    """初始化日志系统。"""
    if "logger_initialized" not in st.session_state:
        log_dir = Path(__file__).parent.parent.parent / "data"
        log_dir.mkdir(parents=True, exist_ok=True)
        setup_logger(log_dir)
        st.session_state["logger_initialized"] = True


def _init_config():
    """初始化配置。"""
    if "config" not in st.session_state or st.session_state["config"] is None:
        try:
            st.session_state["config"] = load_config()
        except Exception:
            from src.config import Config
            st.session_state["config"] = Config()


def _render_settings():
    """渲染侧边栏设置。"""
    st.markdown("### ⚙️ 设置")

    config = st.session_state.get("config")
    if config is None:
        return

    # 去水印模式
    mode_options = ["default", "tiled", "smart"]
    current_mode = config.watermark.mode
    try:
        mode_idx = mode_options.index(current_mode)
    except ValueError:
        mode_idx = 0

    selected_mode = st.selectbox(
        "水印检测模式",
        options=mode_options,
        index=mode_idx,
        format_func=lambda x: {"default": "右下角", "tiled": "平铺", "smart": "智能"}[x],
        key="setting_watermark_mode",
    )
    if selected_mode != current_mode:
        config.watermark.mode = selected_mode

    # 图片下载数量
    max_products = st.slider(
        "每个关键词下载数量",
        min_value=5,
        max_value=50,
        value=config.crawling.max_products_per_keyword,
        step=5,
        key="setting_max_products",
    )
    config.crawling.max_products_per_keyword = max_products

    st.caption("修改后立即生效")


def _inject_custom_css():
    """注入自定义 CSS 样式。"""
    st.markdown("""
    <style>
    /* 按钮样式 */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    /* 主按钮 */
    div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border: none;
    }

    /* 卡片容器 */
    div[data-testid="stVerticalBlock"] {
        border-radius: 12px;
    }

    /* 侧边栏 */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }

    /* 步骤指示器 */
    .step-active {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    .step-done {
        background: #e8f5e9;
        color: #2e7d32;
    }
    .step-pending {
        background: #fafafa;
        color: #bbb;
    }
    </style>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
