"""
人类行为模拟 — 贝塞尔鼠标轨迹、随机延迟、模拟滚动。
"""

import time
import random
import math


def human_delay(min_s: float = 2.0, max_s: float = 5.0) -> float:
    """带抖动的随机延迟，返回实际等待秒数。"""
    delay = random.uniform(min_s, max_s)
    # 加入微小抖动（高斯噪声）
    jitter = random.gauss(0, delay * 0.1)
    delay = max(0.3, delay + jitter)
    time.sleep(delay)
    return delay


def generate_bezier_curve(start: tuple[float, float], end: tuple[float, float], steps: int = 30) -> list[tuple[float, float]]:
    """
    生成贝塞尔曲线上的点列表，模拟人类鼠标轨迹。
    使用两个随机控制点。
    """
    cx1 = start[0] + random.uniform(-50, 50)
    cy1 = start[1] + random.uniform(-50, 50)
    cx2 = end[0] + random.uniform(-50, 50)
    cy2 = end[1] + random.uniform(-50, 50)

    points = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 3 * start[0] + 3 * (1 - t) ** 2 * t * cx1 + 3 * (1 - t) * t ** 2 * cx2 + t ** 3 * end[0]
        y = (1 - t) ** 3 * start[1] + 3 * (1 - t) ** 2 * t * cy1 + 3 * (1 - t) * t ** 2 * cy2 + t ** 3 * end[1]
        points.append((x, y))
    return points


def human_mouse_move(page, target_x: int, target_y: int):
    """
    沿贝塞尔曲线移动鼠标到目标位置，模拟人类操作。
    仅在 DrissionPage 的 ChromiumPage 上可用。
    """
    try:
        # 获取当前鼠标位置（默认从随机起点开始）
        start_x = random.randint(100, 400)
        start_y = random.randint(100, 400)

        curve = generate_bezier_curve((start_x, start_y), (target_x, target_y), steps=random.randint(20, 40))

        for x, y in curve:
            page.move_to(int(x), int(y))
            time.sleep(random.uniform(0.005, 0.02))

        page.move_to(target_x, target_y)
    except Exception:
        # 如果模拟失败，直接跳转（不阻塞主流程）
        try:
            page.move_to(target_x, target_y)
        except Exception:
            pass


def human_scroll(page, scrolls: int = 5, min_pause: float = 0.5, max_pause: float = 2.0):
    """
    模拟人类滚动：分段滚动 + 随机停顿。
    """
    for _ in range(scrolls):
        scroll_distance = random.randint(200, 600)
        page.scroll(scroll_distance)
        time.sleep(random.uniform(min_pause, max_pause))


def random_viewport_dwell(page, min_s: float = 1.0, max_s: float = 3.0):
    """在页面随机位置停留，模拟阅读行为。"""
    try:
        w = page.viewport_size[0]
        h = page.viewport_size[1]
        x = random.randint(50, w - 50)
        y = random.randint(50, h - 50)
        page.move_to(x, y)
        time.sleep(random.uniform(min_s, max_s))
    except Exception:
        time.sleep(random.uniform(min_s, max_s))


# 真实的 Chrome User-Agent 池（定期更新）
_USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


def rotate_user_agent() -> str:
    """返回一个随机的真实 User-Agent。"""
    return random.choice(_USER_AGENTS)
