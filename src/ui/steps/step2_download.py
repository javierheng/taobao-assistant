"""
Step 2: 下载商品图片。
"""

import streamlit as st
from pathlib import Path
from src.crawler.browser import TaobaoBrowser
from src.crawler.search import search_products, ProductResult
from src.crawler.downloader import download_images
from src.config import load_config
from src.logger import log


def render_step2():
    """渲染步骤 2：图片下载与选择。"""
    st.markdown("## 📥 步骤二：下载商品图片")
    st.markdown("搜索淘宝商品，下载并选择要使用的图片。")

    config = load_config()

    # 初始化 session state
    if "products" not in st.session_state:
        st.session_state["products"] = {}
    if "download_results" not in st.session_state:
        st.session_state["download_results"] = []
    if "selected_images" not in st.session_state:
        st.session_state["selected_images"] = set()

    selected_keywords = st.session_state.get("selected_keywords", [])

    if not selected_keywords:
        st.warning("请先在步骤一中选择关键词。")
        return

    # 显示选中的关键词
    st.markdown(f"**已选择关键词**: {' · '.join(selected_keywords)}")

    # ---- 搜索和下载 ----
    if st.button("🔍 搜索并下载图片", type="primary", use_container_width=True):
        browser = None
        all_products = {}
        all_downloads = []

        try:
            # 初始化浏览器
            with st.spinner("正在初始化浏览器..."):
                browser = TaobaoBrowser(config.browser)
                st.session_state["browser"] = browser

            # 确保登录
            with st.spinner("正在连接淘宝..."):
                if not browser.ensure_logged_in():
                    st.error("登录失败，请在浏览器中手动登录淘宝后重试。")
                    return
                st.success("✅ 淘宝已连接")

            # 搜索每个关键词
            progress = st.progress(0, text="准备搜索...")
            total_kw = len(selected_keywords)

            for kw_idx, keyword in enumerate(selected_keywords):
                progress.progress(
                    (kw_idx) / total_kw,
                    text=f"正在搜索: {keyword} ({kw_idx+1}/{total_kw})"
                )

                try:
                    products = search_products(browser, keyword, config.crawling)
                    all_products[keyword] = products

                    if products:
                        # 下载图片
                        results = download_images(
                            products,
                            config.downloads_dir,
                            config.crawling,
                            on_progress=lambda c, t: progress.progress(
                                (kw_idx + c / t) / total_kw,
                                text=f"下载中: {keyword} ({c}/{t})"
                            ),
                        )
                        success_results = [r for r in results if r.success]
                        all_downloads.extend(success_results)
                        st.success(f"「{keyword}」: 找到 {len(products)} 个商品，成功下载 {len(success_results)} 张图片")
                    else:
                        st.info(f"「{keyword}」: 未找到商品")

                except Exception as e:
                    st.warning(f"搜索「{keyword}」失败: {e}")
                    log.error(f"搜索 {keyword} 失败: {e}")
                    continue

            progress.progress(1.0, text="下载完成！")

            # 保存到 session state
            st.session_state["products"] = all_products
            st.session_state["download_results"] = all_downloads
            st.session_state["selected_images"] = set(range(len(all_downloads)))  # 默认全选

            log.info(f"搜索完成: {len(all_products)} 个关键词, {len(all_downloads)} 张图片")

        except Exception as e:
            st.error(f"初始化失败: {e}")
            log.error(f"Step2 初始化失败: {e}")
        finally:
            # 不关闭浏览器，保持登录态
            pass

    # ---- 图片展示 ----
    download_results = st.session_state.get("download_results", [])

    if download_results:
        st.markdown(f"### 下载结果 (共 {len(download_results)} 张)")

        # 全选/取消全选
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("✅ 全选", use_container_width=True):
                st.session_state["selected_images"] = set(range(len(download_results)))
                st.rerun()
        with col2:
            if st.button("❌ 取消全选", use_container_width=True):
                st.session_state["selected_images"] = set()
                st.rerun()
        with col3:
            st.caption(f"已选择 {len(st.session_state['selected_images'])} 张")

        # 图片网格
        cols_per_row = 4
        selected = st.session_state["selected_images"]

        for row_start in range(0, len(download_results), cols_per_row):
            cols = st.columns(cols_per_row)
            for col_idx in range(cols_per_row):
                idx = row_start + col_idx
                if idx >= len(download_results):
                    break

                with cols[col_idx]:
                    result = download_results[idx]
                    prod = result.product

                    # 显示图片
                    try:
                        if result.local_path and Path(result.local_path).exists():
                            from PIL import Image
                            img = Image.open(result.local_path)
                            img.thumbnail((200, 200))
                            st.image(img, use_container_width=True)
                        else:
                            st.image("https://via.placeholder.com/200x200?text=加载失败", use_container_width=True)
                    except Exception:
                        st.image("https://via.placeholder.com/200x200?text=加载失败", use_container_width=True)

                    # 标题
                    st.caption(prod.title[:30] + "..." if len(prod.title) > 30 else prod.title)

                    # 价格
                    st.caption(f"¥{prod.price}  |  月销{prod.monthly_sales}")

                    # 选择框
                    checked = st.checkbox(
                        "选择",
                        value=idx in selected,
                        key=f"sel_{idx}",
                        label_visibility="collapsed",
                    )
                    if checked:
                        selected.add(idx)
                    else:
                        selected.discard(idx)

        st.session_state["selected_images"] = selected

        # 完成按钮
        if selected:
            if st.button("确认选择，进入下一步 →", use_container_width=True, type="primary"):
                from src.ui.components.progress_bar import mark_step_complete
                mark_step_complete(2)
                st.rerun()
        else:
            st.info("请至少选择一张图片")
