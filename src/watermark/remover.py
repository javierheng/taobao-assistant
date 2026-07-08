"""
水印去除器 — IOPaint/LaMa 封装。

两种运行模式：
1. 子进程模式（推荐）：启动 iopaint 本地 HTTP 服务，通过 API 调用
2. 直接 API 模式：直接调 IOPaint Python API（需要版本兼容）

去水印流程：
  image + mask → LaMa inpainting → cleaned image
"""

import time
import subprocess
import requests
import tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from src.config import IOPaintConfig
from src.logger import log
from src.exceptions import ModelNotAvailableError, WatermarkError


class WatermarkRemover:
    """
    IOPaint/LaMa 水印去除封装。

    使用前调用 ensure_ready() 初始化模型。
    使用后调用 shutdown() 释放资源。
    """

    def __init__(self, config: IOPaintConfig):
        self.config = config
        self._server_process: subprocess.Popen | None = None
        self._ready = False
        self._use_server_mode = True  # 默认使用 HTTP 服务器模式

    @property
    def server_url(self) -> str:
        return f"http://localhost:{self.config.server_port}"

    # ===== 生命周期 =====

    def ensure_ready(self) -> bool:
        """
        确保模型就绪。
        返回 True 表示可以开始处理图片。
        """
        if self._ready:
            return True

        log.info("正在初始化 IOPaint 水印去除服务...")

        # 尝试子进程模式启动 IOPaint 服务
        try:
            success = self._start_server()
            if success:
                self._ready = True
                self._use_server_mode = True
                log.info("✅ IOPaint 服务子进程模式就绪")
                return True
        except Exception as e:
            log.warning(f"子进程模式启动失败: {e}")

        # 尝试直接 Python API 模式
        try:
            success = self._init_direct_api()
            if success:
                self._ready = True
                self._use_server_mode = False
                log.info("✅ IOPaint 直接 API 模式就绪")
                return True
        except Exception as e:
            log.warning(f"直接 API 模式初始化失败: {e}")

        # 两种模式都失败了
        log.error("IOPaint 初始化失败，水印去除功能不可用")
        return False

    def _start_server(self) -> bool:
        """启动 IOPaint HTTP 服务器子进程。"""
        try:
            cmd = [
                "iopaint", "start",
                "--model", self.config.model,
                "--device", self.config.device,
                "--port", str(self.config.server_port),
                "--model-dir", self.config.model_dir,
            ]

            self._server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            # 等待服务就绪（最多等 60 秒）
            for i in range(60):
                time.sleep(1)
                try:
                    resp = requests.get(f"{self.server_url}/api/v1/health", timeout=2)
                    if resp.status_code == 200:
                        return True
                except requests.ConnectionError:
                    pass

                # 检查进程是否异常退出
                if self._server_process.poll() is not None:
                    stderr = self._server_process.stderr.read() if self._server_process.stderr else ""
                    log.error(f"IOPaint 进程异常退出: {stderr[:500]}")
                    return False

            log.error("IOPaint 服务启动超时")
            return False

        except FileNotFoundError:
            log.error("未找到 iopaint 命令，请确保已安装: pip install iopaint")
            return False
        except Exception as e:
            log.error(f"启动 IOPaint 服务失败: {e}")
            return False

    def _init_direct_api(self) -> bool:
        """尝试直接导入 IOPaint Python API。"""
        try:
            from iopaint.model_manager import ModelManager
            from iopaint.schema import InpaintRequest

            self._model_manager = ModelManager(
                name=self.config.model,
                device=self.config.device,
            )
            return True
        except ImportError:
            log.warning("无法导入 IOPaint Python API")
            return False
        except Exception as e:
            log.warning(f"IOPaint 直接 API 初始化失败: {e}")
            return False

    def shutdown(self):
        """关闭 IOPaint 服务。"""
        if self._server_process is not None:
            try:
                self._server_process.terminate()
                self._server_process.wait(timeout=10)
            except Exception:
                try:
                    self._server_process.kill()
                except Exception:
                    pass
            self._server_process = None
        self._ready = False
        log.info("IOPaint 服务已关闭")

    # ===== 水印去除 =====

    def remove_watermark(
        self,
        image_path: str | Path,
        mask: np.ndarray,
        output_path: str | Path,
    ) -> str:
        """
        对单张图片去水印。

        Args:
            image_path: 原图路径
            mask: 二值 mask (H, W)，白色=修复区域
            output_path: 输出路径

        Returns:
            输出图片的绝对路径

        Raises:
            WatermarkError: 处理失败
        """
        if not self._ready:
            if not self.ensure_ready():
                raise ModelNotAvailableError()

        image_path = Path(image_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if self._use_server_mode:
            return self._remove_via_server(image_path, mask, output_path)
        else:
            return self._remove_via_direct_api(image_path, mask, output_path)

    def _remove_via_server(
        self,
        image_path: Path,
        mask: np.ndarray,
        output_path: Path,
    ) -> str:
        """
        通过 IOPaint HTTP API 去水印。
        API 文档: POST /api/v1/inpaint
        - image: 上传的图片文件
        - mask: 上传的 mask 文件
        """
        import io

        # 读取原图
        img = Image.open(image_path).convert("RGB")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        # 保存 mask 为临时文件
        mask_img = Image.fromarray(mask)
        mask_bytes = io.BytesIO()
        mask_img.save(mask_bytes, format="PNG")
        mask_bytes.seek(0)

        # 调用 API
        try:
            resp = requests.post(
                f"{self.server_url}/api/v1/inpaint",
                files={
                    "image": ("image.png", img_bytes, "image/png"),
                    "mask": ("mask.png", mask_bytes, "image/png"),
                },
                timeout=60,
            )

            if resp.status_code == 200:
                result = Image.open(io.BytesIO(resp.content))
                result.save(output_path, format=self._get_format(output_path))
                log.debug(f"去水印完成: {output_path.name}")
                return str(output_path.absolute())
            else:
                raise WatermarkError(f"IOPaint API 返回错误: {resp.status_code} {resp.text[:200]}")

        except requests.RequestException as e:
            raise WatermarkError(f"IOPaint API 调用失败: {e}")

    def _remove_via_direct_api(
        self,
        image_path: Path,
        mask: np.ndarray,
        output_path: Path,
    ) -> str:
        """通过 IOPaint 直接 Python API 去水印。"""
        try:
            from iopaint.schema import InpaintRequest

            img = cv2.imread(str(image_path))
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

            request = InpaintRequest(
                image=img_rgb,
                mask=mask,
            )
            result = self._model_manager(request)
            result.save(str(output_path))

            return str(output_path.absolute())
        except Exception as e:
            raise WatermarkError(f"IOPaint 直接处理失败: {e}")

    def batch_remove(
        self,
        image_paths: list[str],
        masks: list[np.ndarray],
        output_dir: str | Path,
        on_progress=None,  # Callable[[int, int], None] | None
    ) -> list[str]:
        """
        批量去除水印。

        Args:
            image_paths: 原图路径列表
            masks: 对应的 mask 列表
            output_dir: 输出目录
            on_progress: 进度回调 (当前完成数, 总数)

        Returns:
            处理后的图片路径列表（失败的为 None）
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        results = []
        total = len(image_paths)

        for i, (img_path, mask) in enumerate(zip(image_paths, masks)):
            try:
                out_name = f"cleaned_{Path(img_path).stem}.png"
                out_path = output_dir / out_name
                result = self.remove_watermark(img_path, mask, out_path)
                results.append(result)
            except Exception as e:
                log.warning(f"去水印失败 [{i+1}/{total}]: {Path(img_path).name} - {e}")
                results.append("")  # 空字符串表示失败

            if on_progress:
                on_progress(i + 1, total)

        success_count = sum(1 for r in results if r)
        log.info(f"批量去水印完成: {success_count}/{total} 成功")
        return results

    # ===== 工具方法 =====

    @staticmethod
    def _get_format(path: Path) -> str:
        ext = path.suffix.lower()
        fmt_map = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
        return fmt_map.get(ext, "PNG")

    def __del__(self):
        self.shutdown()
