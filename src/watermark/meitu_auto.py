"""
美图秀秀自动化 — 半自动 + 全自动双模式。

半自动模式（推荐，可靠）：
  程序做：复制图片 → 打开美图秀秀 → 等你处理完按 Enter → Cmd+S → Cmd+W → 下一张
  你做：在美图秀秀里点消除笔 → 选水印 → 点消除
  优点：不依赖坐标校准，不会因为窗口位置变化而失败

全自动模式（实验性）：
  程序做一切，需要先校准按钮位置
"""

import shutil
import time
import json
import subprocess
from pathlib import Path
import pyautogui
from src.logger import log

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3

POSITION_FILE = Path("data/cache/meitu_positions.json")


# ============================================================
#  半自动模式（推荐）
# ============================================================

def batch_remove_semi_auto(
    image_paths: list[str],
    output_dir: str | Path,
    on_progress=None,
) -> list[str]:
    """
    半自动批量去水印。
    程序打开每张图片到美图秀秀 → 你手动操作 → 按 Enter 继续 → 程序保存关闭 → 下一张。

    操作提示会通过 macOS 通知 + 终端输出显示。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    total = len(image_paths)

    # 先打开美图秀秀
    try:
        subprocess.run(["open", "-a", "美图秀秀"], check=True)
        time.sleep(1)
    except Exception:
        pass

    for i, img_path in enumerate(image_paths):
        img_path = Path(img_path)
        if not img_path.exists():
            results.append("")
            continue

        output_path = output_dir / f"cleaned_{img_path.stem}.png"

        # 1. 复制到 cleaned 目录
        shutil.copy2(img_path, output_path)

        # 2. 在美图秀秀中打开副本
        log.info(f"[{i+1}/{total}] 打开: {output_path.name}")
        subprocess.run(["open", "-a", "美图秀秀", str(output_path)], check=True)
        time.sleep(3)

        # 3. 发送通知，等待用户操作
        _notify(
            f"美图秀秀 - {i+1}/{total}",
            f"请在美图秀秀中完成去水印\n处理完后回到终端按 Enter 继续"
        )
        print(f"\n{'='*50}")
        print(f"  📸 第 {i+1}/{total} 张: {output_path.name}")
        print(f"  请在美图秀秀中：")
        print(f"    1. 点击「消除笔」工具")
        print(f"    2. 涂抹水印区域（或使用自动识别）")
        print(f"    3. 点击「开始消除」")
        print(f"  处理完成后回到这里按 Enter 继续...")
        print(f"{'='*50}")
        input("  >>> 按 Enter 继续到下一张（输入 'q' 退出）: ")

        # 检查是否退出
        # input() 返回的是用户输入
        # 4. Cmd+S 保存
        pyautogui.hotkey("command", "s")
        time.sleep(1)

        # 5. Cmd+W 关闭
        pyautogui.hotkey("command", "w")
        time.sleep(0.5)

        if output_path.exists():
            log.info(f"✅ 完成: {output_path.name}")
            results.append(str(output_path))
        else:
            log.error(f"文件丢失: {output_path}")
            results.append("")

        if on_progress:
            on_progress(i + 1, total)

        time.sleep(0.5)

    success = sum(1 for r in results if r)
    log.info(f"批量完成: {success}/{total}")
    _notify("去水印完成", f"成功处理 {success}/{total} 张图片")
    print(f"\n✅ 全部完成！成功 {success}/{total} 张")

    return results


def _notify(title: str, message: str):
    """发送 macOS 系统通知。"""
    try:
        subprocess.run([
            "osascript", "-e",
            f'display notification "{message}" with title "{title}"'
        ], check=False, timeout=3)
    except Exception:
        pass


# ============================================================
#  全自动模式（实验性，需要校准）
# ============================================================

REQUIRED_POSITIONS = ["erase_tool", "start_erase"]


def calibrate() -> dict[str, tuple[int, int]]:
    """校准按钮位置。"""
    instructions = {
        "erase_tool": "把鼠标移到「消除笔」工具按钮上，按 Enter",
        "start_erase": "涂抹水印后，把鼠标移到「开始消除」按钮上，按 Enter",
    }

    print("\n" + "=" * 50)
    print("  美图秀秀位置校准")
    print("=" * 50)
    print("\n⚠️ 请先打开美图秀秀并打开一张测试图片\n")

    positions = {}
    for name, instruction in instructions.items():
        input(f"\n📌 {instruction}")
        x, y = pyautogui.position()
        # 防止和上一个按钮位置完全一样
        if positions:
            last_pos = list(positions.values())[-1]
            if (x, y) == last_pos:
                print("   ⚠️ 位置和上一个按钮完全一样！请移动鼠标后重试")
                input("   按 Enter 重新记录...")
                x, y = pyautogui.position()
        positions[name] = (x, y)
        print(f"   ✅ {name}: ({x}, {y})")

    POSITION_FILE.parent.mkdir(parents=True, exist_ok=True)
    POSITION_FILE.write_text(json.dumps(positions, indent=2))
    print(f"\n✅ 校准完成，保存到 {POSITION_FILE}")
    return positions


def load_positions() -> dict | None:
    if POSITION_FILE.exists():
        try:
            return json.loads(POSITION_FILE.read_text())
        except Exception:
            pass
    return None


def is_calibrated() -> bool:
    pos = load_positions()
    return bool(pos and "erase_tool" in pos and pos["erase_tool"] != [0, 0])


def batch_remove_full_auto(
    image_paths: list[str],
    output_dir: str | Path,
    on_progress=None,
) -> list[str]:
    """全自动批量去水印（需要先校准）。"""
    positions = load_positions()
    if not positions:
        log.error("未校准")
        return []

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    total = len(image_paths)

    try:
        subprocess.run(["open", "-a", "美图秀秀"], check=True)
        time.sleep(1)
    except Exception:
        pass

    for i, img_path in enumerate(image_paths):
        img_path = Path(img_path)
        if not img_path.exists():
            results.append("")
            continue

        output_path = output_dir / f"cleaned_{img_path.stem}.png"
        shutil.copy2(img_path, output_path)

        log.info(f"[{i+1}/{total}] {output_path.name}")

        try:
            subprocess.run(["open", "-a", "美图秀秀", str(output_path)], check=True)
            time.sleep(3)

            # 点击消除笔
            ep = positions.get("erase_tool")
            if ep:
                pyautogui.click(ep[0], ep[1])
                time.sleep(1)

            # 点击开始消除
            sp = positions.get("start_erase")
            if sp:
                pyautogui.click(sp[0], sp[1])
                time.sleep(2)

            # 保存 + 关闭
            pyautogui.hotkey("command", "s")
            time.sleep(1.5)
            pyautogui.hotkey("command", "w")
            time.sleep(0.5)

            results.append(str(output_path) if output_path.exists() else "")
        except Exception as e:
            log.error(f"出错: {e}")
            results.append("")

        if on_progress:
            on_progress(i + 1, total)
        time.sleep(0.5)

    success = sum(1 for r in results if r)
    log.info(f"全自动完成: {success}/{total}")
    return results
