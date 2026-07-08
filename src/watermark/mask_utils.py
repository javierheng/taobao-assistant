"""
Mask 生成工具 — 为 LaMa inpainting 生成二值 mask。
"""

import cv2
import numpy as np
from src.watermark.detector import WatermarkRegion


def create_rectangular_mask(
    image_size: tuple[int, int],
    regions: list[WatermarkRegion],
    padding_px: int = 10,
) -> np.ndarray:
    """
    根据水印区域创建二值 mask（H, W），白色=需要修复的区域。

    Args:
        image_size: 图片尺寸 (width, height)
        regions: 水印区域列表
        padding_px: 区域扩充像素（确保完全覆盖水印边缘）
    """
    w, h = image_size
    mask = np.zeros((h, w), dtype=np.uint8)

    for region in regions:
        left, top, right, bottom = region.pixel_rect(w, h)

        # 扩充区域
        left = max(0, left - padding_px)
        top = max(0, top - padding_px)
        right = min(w, right + padding_px)
        bottom = min(h, bottom + padding_px)

        # 填充白色（255 = 需要修复）
        mask[top:bottom, left:right] = 255

    return mask


def dilate_mask(mask: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """
    膨胀 mask — 让修复区域略大于水印区域，过渡更自然。

    Args:
        mask: 原始二值 mask
        kernel_size: 膨胀核大小（奇数）
    """
    if kernel_size % 2 == 0:
        kernel_size += 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    dilated = cv2.dilate(mask, kernel, iterations=1)

    # 轻微模糊 mask 边缘（让修复过渡更自然）
    blurred = cv2.GaussianBlur(dilated, (kernel_size, kernel_size), 0)
    # 转回二值
    _, binary = cv2.threshold(blurred, 127, 255, cv2.THRESH_BINARY)

    return binary


def create_manual_mask(
    image_size: tuple[int, int],
    x1: int, y1: int, x2: int, y2: int,
) -> np.ndarray:
    """
    根据用户手动标记的坐标创建 mask。
    坐标是相对于图片实际尺寸的像素值。

    Args:
        image_size: 图片尺寸 (width, height)
        x1, y1: 左上角坐标
        x2, y2: 右下角坐标
    """
    w, h = image_size
    mask = np.zeros((h, w), dtype=np.uint8)

    # 确保坐标在图片范围内
    x1 = max(0, min(x1, w - 1))
    y1 = max(0, min(y1, h - 1))
    x2 = max(0, min(x2, w))
    y2 = max(0, min(y2, h))

    # 确保 x1 < x2, y1 < y2
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1

    mask[y1:y2, x1:x2] = 255
    return mask


def mask_to_alpha(mask: np.ndarray) -> np.ndarray:
    """
    将二值 mask 转为 0-1 范围的 alpha 通道（用于某些 API）。
    """
    return mask.astype(np.float32) / 255.0
