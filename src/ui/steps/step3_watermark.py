"""
Step 3: 去水印 — 半自动（推荐） + 全自动（实验性） + 手动。
"""

import streamlit as st
import subprocess
import shutil
import time
from pathlib import Path
from PIL import Image
import pyautogui
from src.config import load_config
from src.watermark.meitu_auto import (
    load_positions, is_calibrated, calibrate,
    POSITION_FILE,
)
from src.logger import log


def render_step3():
    """渲染步骤 3：去除水印。"""
    st.markdown("## 🖼️ 步骤三：去除水印")

    config = load_config()

    # ---- 获取图片 ----
    download_results = st.session_state.get("download_results", [])
    selected_indices = st.session_state.get("selected_images", set())

    if download_results and selected_indices:
        selected_results = [download_results[i] for i in sorted(selected_indices)
                            if i < len(download_results)]
    else:
        _render_local_loader()
        return

    if not selected_results:
        st.warning("没有可处理的图片。")
        return

    # ---- 初始化 session state ----
    if "cleaned_images" not in st.session_state:
        st.session_state["cleaned_images"] = {}
    if "watermark_status" not in st.session_state:
        st.session_state["watermark_status"] = {}
    if "meitu_batch_index" not in st.session_state:
        st.session_state["meitu_batch_index"] = 0
    if "meitu_batch_paths" not in st.session_state:
        st.session_state["meitu_batch_paths"] = []

    st.markdown(f"**待处理: {len(selected_results)} 张图片**")

    # ---- 模式选择 ----
    st.markdown("---")
    mode = st.radio(
        "选择处理方式",
        options=["semi_auto", "full_auto", "manual"],
        format_func=lambda x: {
            "semi_auto": "🤝 半自动（推荐）— 程序打开图片，你操作美图秀秀，点按钮继续",
            "full_auto": "🤖 全自动（实验性）— 程序操控美图秀秀，需先校准",
            "manual": "🖐️ 手动 — 自己打开文件夹处理",
        }[x],
        horizontal=False,
        key="watermark_mode",
    )

    if mode == "semi_auto":
        _render_semi_auto(selected_results, config)
    elif mode == "full_auto":
        _render_full_auto(selected_results, config)
    else:
        _render_manual_mode(selected_results, config)


# ============================================================
#  半自动模式
# ============================================================

def _render_semi_auto(selected_results, config):
    """半自动：逐个处理，用户点按钮推进。"""
    st.markdown("### 🤝 半自动模式")

    # 初始化批次
    image_paths = [r.local_path for r in selected_results if Path(r.local_path).exists()]
    total = len(image_paths)

    if st.button("🚀 开始半自动处理", type="primary", use_container_width=True):
        # 准备：复制所有图片到 cleaned 目录
        for img_path in image_paths:
            img_path = Path(img_path)
            out_path = config.cleaned_dir / f"cleaned_{img_path.stem}.png"
            if not out_path.exists():
                shutil.copy2(img_path, out_path)

        # 打开美图秀秀
        subprocess.run(["open", "-a", "美图秀秀"], check=False)
        st.session_state["meitu_batch_index"] = 0
        st.session_state["meitu_batch_paths"] = image_paths
        st.rerun()

    # 当前正在处理的图片
    batch_idx = st.session_state.get("meitu_batch_index", 0)
    batch_paths = st.session_state.get("meitu_batch_paths", [])

    if batch_paths and batch_idx < total:
        img_path = Path(batch_paths[batch_idx])
        out_path = config.cleaned_dir / f"cleaned_{img_path.stem}.png"

        # 打开当前图片到美图秀秀
        if st.button(f"📸 在美图秀秀中打开: {out_path.name}", use_container_width=True,
                     key=f"open_meitu_{batch_idx}"):
            subprocess.run(["open", "-a", "美图秀秀", str(out_path)], check=False)
            st.success(f"已在美图秀秀中打开: {out_path.name}")

        st.markdown(f"""
        ### 📸 第 {batch_idx+1}/{total} 张
        **文件**: `{out_path.name}`

        **请在美图秀秀中操作：**
        1. 找到并点击「消除笔」工具
        2. 涂抹水印区域（或使用自动识别）
        3. 点击「开始消除」

        完成后点下方按钮：
        """)

        col1, col2 = st.columns(2)
        with col1:
            if st.button("✅ 已完成，保存并继续 →", type="primary", use_container_width=True,
                         key=f"done_{batch_idx}"):
                # Cmd+S 保存
                pyautogui.hotkey("command", "s")
                time.sleep(1)
                # Cmd+W 关闭
                pyautogui.hotkey("command", "w")
                time.sleep(0.5)

                # 记录完成
                orig_path = batch_paths[batch_idx]
                if out_path.exists():
                    st.session_state["cleaned_images"][orig_path] = str(out_path)
                    st.session_state["watermark_status"][orig_path] = "ok"
                    st.success(f"✅ 已保存: {out_path.name}")

                st.session_state["meitu_batch_index"] = batch_idx + 1
                st.rerun()

        with col2:
            if st.button("⏭️ 跳过此图", use_container_width=True, key=f"skip_{batch_idx}"):
                orig_path = batch_paths[batch_idx]
                st.session_state["cleaned_images"][orig_path] = orig_path
                st.session_state["watermark_status"][orig_path] = "ok"
                st.session_state["meitu_batch_index"] = batch_idx + 1
                st.rerun()

        # 显示当前图片
        try:
            img = Image.open(out_path)
            img.thumbnail((400, 400))
            st.image(img, caption=f"当前: {out_path.name}", width=300)
        except Exception:
            pass

    elif batch_paths and batch_idx >= total:
        st.success("🎉 全部处理完成！")
        st.session_state["meitu_batch_index"] = 0
        st.session_state["meitu_batch_paths"] = []

    # 统计
    ok_count = sum(
        1 for r in selected_results
        if st.session_state["watermark_status"].get(r.local_path) == "ok"
    )
    st.markdown(f"### 📸 处理进度: {ok_count}/{total}")

    if ok_count >= total:
        if st.button("✅ 进入下一步 →", use_container_width=True, type="primary"):
            from src.ui.components.progress_bar import mark_step_complete
            mark_step_complete(3)
            st.rerun()


# ============================================================
#  全自动模式
# ============================================================

def _render_full_auto(selected_results, config):
    """全自动：校准后程序操控美图秀秀。"""
    st.markdown("### 🤖 全自动模式（实验性）")

    calibrated = is_calibrated()
    positions = load_positions()

    if not calibrated:
        st.warning("⚠️ 需要先校准美图秀秀按钮位置")
        st.markdown("""
        **步骤：**
        1. 打开美图秀秀并加载一张测试图片
        2. 点「开始校准」
        3. 按终端提示依次移动鼠标到对应按钮上按 Enter
        """)
        if st.button("🎯 开始校准", type="primary", use_container_width=True):
            try:
                pos = calibrate()
                st.success(f"✅ 已记录 {len(pos)} 个位置")
                st.rerun()
            except Exception as e:
                st.error(f"校准失败: {e}")
        return

    st.success("✅ 已校准")
    for name, coord in positions.items():
        st.caption(f"  {name}: ({coord[0]}, {coord[1]})")

    if st.button("🔁 重新校准"):
        calibrate()
        st.rerun()

    image_paths = [r.local_path for r in selected_results if Path(r.local_path).exists()]

    if st.button("🤖 开始全自动去水印", type="primary", use_container_width=True):
        st.info("⚠️ 处理中不要动鼠标键盘！")
        progress = st.progress(0)
        status = st.empty()

        from src.watermark.meitu_auto import batch_remove_full_auto
        results = batch_remove_full_auto(
            image_paths, config.cleaned_dir,
            on_progress=lambda c, t: (
                progress.progress(c / t),
                status.text(f"处理中: {c}/{t}")
            ),
        )

        for i, (r, cp) in enumerate(zip(selected_results, results)):
            if cp and Path(cp).exists():
                st.session_state["cleaned_images"][r.local_path] = cp
                st.session_state["watermark_status"][r.local_path] = "ok"
            else:
                st.session_state["watermark_status"][r.local_path] = "failed"

        progress.empty()
        status.empty()
        ok = sum(1 for x in results if x)
        st.success(f"完成: {ok}/{len(results)}")

    ok_count = sum(1 for r in selected_results
                   if st.session_state["watermark_status"].get(r.local_path) == "ok")
    if ok_count >= len(selected_results):
        if st.button("✅ 进入下一步 →", use_container_width=True, type="primary"):
            from src.ui.components.progress_bar import mark_step_complete
            mark_step_complete(3)
            st.rerun()


# ============================================================
#  手动模式
# ============================================================

def _render_manual_mode(selected_results, config):
    """手动模式：打开文件夹自己处理。"""
    st.markdown("### 🖐️ 手动模式")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📁 打开下载文件夹", use_container_width=True):
            _open_folder(config.downloads_dir)
    with col2:
        if st.button("📁 打开保存文件夹", use_container_width=True):
            _open_folder(config.cleaned_dir)

    st.markdown("用美图秀秀处理图片，另存为到 `data/cleaned/`，文件名加 `cleaned_` 前缀。")

    if st.button("🔄 检测已处理图片"):
        for r in selected_results:
            cleaned_p = config.cleaned_dir / f"cleaned_{Path(r.local_path).stem}.png"
            if cleaned_p.exists():
                st.session_state["cleaned_images"][r.local_path] = str(cleaned_p)
                st.session_state["watermark_status"][r.local_path] = "ok"
        st.rerun()

    # 显示状态
    for i, r in enumerate(selected_results):
        status = st.session_state["watermark_status"].get(r.local_path, "")
        if status == "ok":
            st.success(f"✅ #{i+1}: {Path(r.local_path).name}")
        else:
            st.info(f"⏳ #{i+1}: {Path(r.local_path).name}")
            # 上传替换
            up = st.file_uploader(f"上传处理后的 #{i+1}", type=["png","jpg","jpeg"],
                                  key=f"manual_{i}", label_visibility="collapsed")
            if up:
                cp = config.cleaned_dir / f"cleaned_{Path(r.local_path).stem}.png"
                cp.write_bytes(up.read())
                st.session_state["cleaned_images"][r.local_path] = str(cp)
                st.session_state["watermark_status"][r.local_path] = "ok"
                st.rerun()

    ok_count = sum(1 for r in selected_results
                   if st.session_state["watermark_status"].get(r.local_path) == "ok")
    if ok_count >= len(selected_results):
        if st.button("✅ 进入下一步 →", use_container_width=True, type="primary"):
            from src.ui.components.progress_bar import mark_step_complete
            mark_step_complete(3)
            st.rerun()


# ============================================================
#  本地图片加载
# ============================================================

def _render_local_loader():
    config = load_config()
    st.info("💡 没有搜索图片，可以从本地加载。")

    local = st.text_input("图片文件夹路径", value=str(config.downloads_dir), key="local3")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📂 加载文件夹图片", use_container_width=True):
            folder = Path(local)
            if folder.exists():
                imgs = []
                for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
                    imgs.extend(sorted(folder.glob(ext)))
                if imgs:
                    _set_local_images(imgs)
                    st.success(f"加载 {len(imgs)} 张")
                    st.rerun()
                else:
                    st.warning("无图片")
    with col2:
        ups = st.file_uploader("上传图片", type=["png","jpg","jpeg","webp"],
                               accept_multiple_files=True, key="loc3",
                               label_visibility="visible")
        if ups:
            imgs = []
            for u in ups:
                sp = config.downloads_dir / u.name
                sp.write_bytes(u.read())
                imgs.append(sp)
            _set_local_images(imgs)
            st.success(f"上传 {len(imgs)} 张")
            st.rerun()


def _set_local_images(paths: list[Path]):
    FP = type("_", (), {"title": "", "image_url": "", "price": "", "monthly_sales": "",
                          "shop_name": "", "product_url": "", "keyword": "", "product_id": ""})
    FR = type("_", (), {"product": None, "local_path": "", "success": True, "error_msg": ""})
    rs = []
    for p in paths:
        r = FR()
        r.local_path = str(p)
        r.product = FP()
        r.product.title = p.stem
        rs.append(r)
    st.session_state["download_results"] = rs
    st.session_state["selected_images"] = set(range(len(rs)))


def _open_folder(path: Path):
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["open", str(path)], check=False)
