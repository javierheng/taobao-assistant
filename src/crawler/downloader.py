"""
图片下载器 — 下载淘宝商品主图，带限速、重试、Referer 防盗链。
"""

import time
import random
from pathlib import Path
from dataclasses import dataclass
import requests
from src.crawler.search import ProductResult
from src.crawler.anti_detect import human_delay
from src.config import CrawlingConfig
from src.logger import log


@dataclass
class DownloadResult:
    product: ProductResult
    local_path: str           # 保存到本地的路径
    success: bool
    error_msg: str = ""


def download_images(
    products: list[ProductResult],
    output_dir: Path,
    config: CrawlingConfig,
    on_progress=None,  # Callable[[int, int], None] | None
) -> list[DownloadResult]:
    """
    下载商品图片。

    Args:
        products: 要下载的商品列表
        output_dir: 输出目录
        config: 爬取配置
        on_progress: 进度回调 (当前完成数, 总数)

    Returns:
        下载结果列表（包含成功和失败）
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    results: list[DownloadResult] = []
    total = len(products)

    log.info(f"开始下载 {total} 张图片到 {output_dir}")

    # 通用的请求头（模拟从淘宝页面发起的请求）
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Referer": "https://www.taobao.com",
    }

    session = requests.Session()
    session.headers.update(headers)

    for i, product in enumerate(products):
        try:
            if not product.image_url:
                results.append(DownloadResult(
                    product=product,
                    local_path="",
                    success=False,
                    error_msg="无图片 URL",
                ))
                continue

            # 生成文件名
            ext = _guess_extension(product.image_url)
            safe_title = _sanitize_filename(product.title[:30])
            filename = f"{i+1:03d}_{product.product_id}_{safe_title}{ext}"
            filepath = output_dir / filename

            # 下载图片（带重试）
            success = False
            last_error = ""
            for attempt in range(config.max_retries):
                try:
                    resp = session.get(product.image_url, timeout=30, stream=True)
                    resp.raise_for_status()

                    # 检查是否被重定向到占位图
                    content_type = resp.headers.get("Content-Type", "")
                    if "image" not in content_type and len(resp.content) < 10000:
                        # 可能不是真正的图片
                        last_error = "不是有效的图片文件"
                        continue

                    with open(filepath, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=8192):
                            f.write(chunk)

                    success = True
                    break
                except requests.RequestException as e:
                    last_error = str(e)
                    if attempt < config.max_retries - 1:
                        wait = 2 ** attempt + random.uniform(0, 1)
                        log.debug(f"下载失败，{wait:.1f}秒后重试: {product.title[:20]} - {e}")
                        time.sleep(wait)
                except Exception as e:
                    last_error = str(e)
                    break

            if success:
                results.append(DownloadResult(
                    product=product,
                    local_path=str(filepath),
                    success=True,
                ))
                log.debug(f"✅ [{i+1}/{total}] {product.title[:30]}")
            else:
                results.append(DownloadResult(
                    product=product,
                    local_path="",
                    success=False,
                    error_msg=last_error,
                ))
                log.warning(f"❌ [{i+1}/{total}] 下载失败: {product.title[:30]} - {last_error}")

        except Exception as e:
            results.append(DownloadResult(
                product=product,
                local_path="",
                success=False,
                error_msg=str(e),
            ))

        # 进度回调
        if on_progress:
            on_progress(i + 1, total)

        # 下载间隔（防反爬）
        if i < total - 1:
            human_delay(config.min_delay_seconds, config.max_delay_seconds)

    success_count = sum(1 for r in results if r.success)
    log.info(f"下载完成: {success_count}/{total} 成功")

    return results


def _guess_extension(url: str) -> str:
    """从 URL 推断文件扩展名。"""
    url_lower = url.lower()
    if ".webp" in url_lower:
        return ".webp"
    elif ".png" in url_lower:
        return ".png"
    elif ".jpg" in url_lower or ".jpeg" in url_lower:
        return ".jpg"
    return ".jpg"  # 默认


def _sanitize_filename(name: str) -> str:
    """清理文件名中的非法字符。"""
    import re
    # 保留中文、英文、数字、下划线、连字符
    name = re.sub(r'[^\w一-鿿\-]', '_', name)
    # 移除连续下划线
    name = re.sub(r'_+', '_', name)
    return name[:50]
