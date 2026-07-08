"""
图片卡片组件 — 在网格中展示图片缩略图。
"""

import streamlit as st
from PIL import Image
from pathlib import Path


def render_image_grid(
    image_paths: list[str],
    titles: list[str],
    prices: list[str],
    monthly_sales: list[str],
    selected: set[int],
    key_prefix: str = "img",
    cols_per_row: int = 4,
) -> set[int]:
    """
    渲染图片选择网格。

    Args:
        image_paths: 图片路径列表
        titles: 对应的标题
        prices: 对应的价格
        monthly_sales: 对应的月销量
        selected: 已选中的索引集合
        key_prefix: Streamlit key 前缀
        cols_per_row: 每行列数

    Returns:
        更新后的选中索引集合
    """
    if not image_paths:
        st.info("暂无图片")
        return selected

    new_selected = set(selected)

    for row_start in range(0, len(image_paths), cols_per_row):
        cols = st.columns(cols_per_row)
        row_end = min(row_start + cols_per_row, len(image_paths))

        for col_idx in range(row_end - row_start):
            idx = row_start + col_idx
            with cols[col_idx]:
                _render_single_card(
                    image_paths[idx],
                    titles[idx] if idx < len(titles) else "",
                    prices[idx] if idx < len(prices) else "",
                    monthly_sales[idx] if idx < len(monthly_sales) else "",
                    idx in selected,
                    f"{key_prefix}_{idx}",
                )

                # Checkbox
                checked = st.checkbox(
                    "选择",
                    value=idx in selected,
                    key=f"{key_prefix}_chk_{idx}",
                    label_visibility="collapsed",
                )
                if checked:
                    new_selected.add(idx)
                else:
                    new_selected.discard(idx)

    return new_selected


def _render_single_card(
    image_path: str,
    title: str,
    price: str,
    monthly_sales: str,
    is_selected: bool,
    key: str,
):
    """渲染单张图片卡片。"""
    try:
        if Path(image_path).exists():
            img = Image.open(image_path)
            # 缩放到统一大小
            img.thumbnail((250, 250))
            st.image(img, use_container_width=True)
        else:
            st.image("https://via.placeholder.com/250x250?text=图片加载失败", use_container_width=True)
    except Exception:
        st.image("https://via.placeholder.com/250x250?text=图片加载失败", use_container_width=True)

    # 标题（截断）
    if title:
        caption = title[:25] + "..." if len(title) > 25 else title
        st.caption(caption)

    # 价格和销量
    if price or monthly_sales:
        info_parts = []
        if price:
            info_parts.append(f"¥{price}")
        if monthly_sales:
            info_parts.append(f"月销{monthly_sales}")
        st.caption("  |  ".join(info_parts))


def render_before_after(
    original_path: str,
    cleaned_path: str,
    status: str,
    index: int,
):
    """
    渲染去水印前后对比。

    Args:
        original_path: 原图路径
        cleaned_path: 处理后图片路径
        status: 状态 "ok" | "not_found" | "failed" | "skipped"
        index: 序号
    """
    cols = st.columns([1, 1])

    with cols[0]:
        st.markdown("**原图**")
        try:
            img = Image.open(original_path)
            img.thumbnail((300, 300))
            st.image(img, use_container_width=True)
        except Exception:
            st.warning("图片无法加载")

    with cols[1]:
        st.markdown("**处理后**")
        if status == "ok" and cleaned_path and Path(cleaned_path).exists():
            try:
                img = Image.open(cleaned_path)
                img.thumbnail((300, 300))
                st.image(img, use_container_width=True)
            except Exception:
                st.warning("图片无法加载")
        else:
            st.warning("处理中...")

    # 状态标签
    status_map = {
        "ok": "✅ 水印已去除",
        "not_found": "⚠️ 未检测到水印",
        "failed": "❌ 处理失败",
        "skipped": "⏭️ 已跳过",
    }
    st.caption(status_map.get(status, status))
