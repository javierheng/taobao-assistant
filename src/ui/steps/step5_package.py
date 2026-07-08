"""
Step 5: 预览与打包导出。
"""

import streamlit as st
from pathlib import Path
from src.config import load_config
from src.packager.packager import PackageItem, create_upload_package
from src.logger import log


def render_step5():
    """渲染步骤 5：预览与打包导出。"""
    st.markdown("## 📦 步骤五：预览与导出")
    st.markdown("预览最终素材包内容，一键下载 ZIP 文件。")

    config = load_config()

    # 收集所有数据
    download_results = st.session_state.get("download_results", [])
    selected_indices = st.session_state.get("selected_images", set())
    cleaned_images = st.session_state.get("cleaned_images", {})
    watermark_status = st.session_state.get("watermark_status", {})
    rewritten_titles = st.session_state.get("rewritten_titles", {})

    # 筛选有效数据
    package_items = []

    for i in sorted(selected_indices):
        if i >= len(download_results):
            continue

        result = download_results[i]
        img_path = result.local_path
        status = watermark_status.get(img_path, "")

        # 只包含去水印成功的图片
        if status != "ok" and status != "not_found":
            continue

        # 取处理后的图片（如果有），否则用原图
        final_image = cleaned_images.get(img_path, img_path)
        if not final_image or not Path(final_image).exists():
            final_image = img_path

        if not Path(final_image).exists():
            continue

        # 取改写后的标题
        original_title = result.product.title
        rewritten_title = rewritten_titles.get(original_title, original_title)

        package_items.append(PackageItem(
            image_path=final_image,
            title=rewritten_title,
            original_title=original_title,
            keyword=result.product.keyword,
            product_url=result.product.product_url,
        ))

    if not package_items:
        st.warning("没有可打包的素材。请先完成前面的步骤。")
        return

    # ---- 预览表格 ----
    st.markdown(f"### 📊 本次打包内容 ({len(package_items)} 个商品)")

    # 构建表格数据
    table_data = []
    for i, item in enumerate(package_items):
        table_data.append({
            "序号": i + 1,
            "图片": Path(item.image_path).name,
            "标题": item.title[:40] + "..." if len(item.title) > 40 else item.title,
            "关键词": item.keyword,
        })

    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True,
        column_config={
            "序号": st.column_config.NumberColumn(width="small"),
            "图片": st.column_config.TextColumn(width="medium"),
            "标题": st.column_config.TextColumn(width="large"),
            "关键词": st.column_config.TextColumn(width="small"),
        },
    )

    # ---- 预览图片 ----
    st.markdown("### 🖼️ 图片预览")
    cols_per_row = 4
    for row_start in range(0, len(package_items), cols_per_row):
        cols = st.columns(cols_per_row)
        for col_idx in range(cols_per_row):
            idx = row_start + col_idx
            if idx >= len(package_items):
                break
            with cols[col_idx]:
                item = package_items[idx]
                try:
                    from PIL import Image
                    img = Image.open(item.image_path)
                    img.thumbnail((200, 200))
                    st.image(img, use_container_width=True)
                except Exception:
                    st.image("https://via.placeholder.com/200x200?text=加载失败", use_container_width=True)
                st.caption(item.title[:25] + "..." if len(item.title) > 25 else item.title)

    st.markdown("---")

    # ---- 打包下载 ----
    st.markdown("### 📥 下载素材包")
    st.info("💡 下载后请解压 ZIP 文件，按照里面的 checklist.txt 指引上传到淘宝卖家中心。")

    # 生成 ZIP
    if st.button("📦 生成并下载打包文件", type="primary", use_container_width=True):
        with st.spinner("正在生成素材包..."):
            try:
                zip_path = create_upload_package(
                    items=package_items,
                    output_dir=config.exports_dir,
                )

                # 读取 ZIP 文件内容
                with open(zip_path, "rb") as f:
                    zip_bytes = f.read()

                st.success(f"✅ 素材包已生成！({len(package_items)} 张图片)")

                # 下载按钮
                st.download_button(
                    label="📥 点击下载 ZIP 文件",
                    data=zip_bytes,
                    file_name=Path(zip_path).name,
                    mime="application/zip",
                    use_container_width=True,
                )

                log.info(f"素材包下载: {zip_path}")

            except Exception as e:
                st.error(f"打包失败: {e}")
                log.error(f"打包失败: {e}")

    # ---- 上传指引 ----
    st.markdown("---")
    st.markdown("### 📋 上传步骤指引")
    st.markdown("""
    1. 打开 **淘宝卖家中心**: https://myseller.taobao.com
    2. 点击左侧「**宝贝管理**」→「**发布宝贝**」
    3. 选择正确类目（如: 娱乐休闲 → 明星周边）
    4. 从 CSV 中**复制标题**粘贴到标题框
    5. 上传对应的图片
    6. 填写价格、库存等信息
    7. 点击「**发布**」
    """)
