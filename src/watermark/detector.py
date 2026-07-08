"""
水印检测器 — 检测图片中的水印位置。

策略：
1. DEFAULT MODE: 检测右下角半透明水印（覆盖 90%+ 淘宝店铺水印场景）
2. TILED MODE: 检测平铺水印（暂未实现，预留接口）
3. SMART MODE: 先尝试 default，失败则尝试 tiled
"""

import cv2
import numpy as np
from dataclasses import dataclass
from pathlib import Path
from src.config import WatermarkConfig
from src.logger import log


@dataclass
class WatermarkRegion:
    """水印区域（归一化坐标 0-1）。"""
    x: float        # 左边界
    y: float        # 上边界
    width: float    # 宽度
    height: float   # 高度
    confidence: float = 0.0
    method: str = ""

    @property
    def pixel_rect(self, image_w: int, image_h: int) -> tuple[int, int, int, int]:
        """返回像素坐标 (left, top, right, bottom)。"""
        left = int(self.x * image_w)
        top = int(self.y * image_h)
        right = int((self.x + self.width) * image_w)
        bottom = int((self.y + self.height) * image_h)
        return left, top, right, bottom


def detect_watermarks(
    image_path: str | Path,
    config: WatermarkConfig,
) -> list[WatermarkRegion]:
    """
    检测图片中的水印区域。

    Args:
        image_path: 图片路径
        config: 水印配置

    Returns:
        检测到的水印区域列表
    """
    image_path = Path(image_path)

    if not image_path.exists():
        log.warning(f"图片不存在: {image_path}")
        return []

    img = cv2.imread(str(image_path))
    if img is None:
        log.warning(f"无法读取图片: {image_path}")
        return []

    h, w = img.shape[:2]

    if config.mode == "default":
        return _detect_bottom_right_watermark(img, w, h, config)
    elif config.mode == "tiled":
        return _detect_tiled_watermarks(img, w, h, config)
    elif config.mode == "smart":
        # 先尝试 default
        regions = _detect_bottom_right_watermark(img, w, h, config)
        if regions and regions[0].confidence > 0.3:
            return regions
        # 再尝试 tiled
        tiled_regions = _detect_tiled_watermarks(img, w, h, config)
        if tiled_regions:
            return tiled_regions
        # 都失败则返回 default 的兜底区域
        return regions if regions else [_fallback_region(w, h, config)]
    else:
        log.warning(f"未知的水印检测模式: {config.mode}，使用默认模式")
        return _detect_bottom_right_watermark(img, w, h, config)


def _detect_bottom_right_watermark(
    img: np.ndarray, w: int, h: int, config: WatermarkConfig
) -> list[WatermarkRegion]:
    """
    检测右下角半透明水印。

    方法：
    1. 裁剪出图片右下角 30%x25% 的区域
    2. 对裁剪区域做 Canny 边缘检测
    3. 找到轮廓 → 如果边缘密度高于阈值，认为存在水印
    4. 返回水印边界框
    """
    # 裁剪右下角区域
    crop_x = int(w * 0.65)    # 从 65% 处开始
    crop_y = int(h * 0.70)    # 从 70% 处开始
    crop_w = w - crop_x       # 宽度为剩余 35%
    crop_h = h - crop_y       # 高度为剩余 30%

    if crop_w < 50 or crop_h < 50:
        return [_fallback_region(w, h, config)]

    crop = img[crop_y:crop_y + crop_h, crop_x:crop_x + crop_w]

    # 转灰度
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

    # 对半透明水印：背景与前景对比度低，使用自适应阈值增强
    # CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Canny 边缘检测
    edges = cv2.Canny(enhanced, 30, 100)

    # 计算边缘密度
    edge_density = np.sum(edges > 0) / (crop_w * crop_h)

    # 找到轮廓
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if contours and edge_density > 0.005:
        # 合并所有轮廓为一个边界框
        all_points = np.vstack(contours)
        x_min, y_min = np.min(all_points[:, 0, :], axis=0)
        x_max, y_max = np.max(all_points[:, 0, :], axis=0)

        # 稍微扩大区域
        padding = config.mask_padding_px
        x_min = max(0, x_min - padding)
        y_min = max(0, y_min - padding)
        x_max = min(crop_w, x_max + padding)
        y_max = min(crop_h, y_max + padding)

        # 转换为归一化坐标
        confidence = min(edge_density * 50, 0.95)

        log.debug(f"检测到水印: 边缘密度={edge_density:.4f}, 置信度={confidence:.2f}")

        return [WatermarkRegion(
            x=(crop_x + x_min) / w,
            y=(crop_y + y_min) / h,
            width=(x_max - x_min) / w,
            height=(y_max - y_min) / h,
            confidence=confidence,
            method="edge_detection",
        )]
    else:
        # 未检测到明显边缘 → 使用固定兜底区域
        log.debug(f"右下角边缘密度过低 ({edge_density:.4f})，使用兜底区域")
        return [WatermarkRegion(
            x=config.default_region.x,
            y=config.default_region.y,
            width=config.default_region.width,
            height=config.default_region.height,
            confidence=0.1,
            method="fallback",
        )]


def _detect_tiled_watermarks(
    img: np.ndarray, w: int, h: int, config: WatermarkConfig
) -> list[WatermarkRegion]:
    """
    检测平铺水印（整图重复文字/Logo）。
    目前为简化实现：如果 default 模式未检测到明确水印，
    返回空列表，由上层决定如何处理。
    """
    # TODO: 实现基于自相关/频率域的水印平铺周期检测
    # 目前返回空，交由上层处理
    log.debug("平铺水印检测暂未实现")
    return []


def _fallback_region(w: int, h: int, config: WatermarkConfig) -> WatermarkRegion:
    """返回配置中的兜底水印区域。"""
    return WatermarkRegion(
        x=config.default_region.x,
        y=config.default_region.y,
        width=config.default_region.width,
        height=config.default_region.height,
        confidence=0.05,
        method="fallback_config",
    )
