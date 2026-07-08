"""
自定义异常层级 — 用于优雅降级和中文错误提示。
"""


class TaobaoAssistantError(Exception):
    """所有自定义异常的基类。"""
    def __init__(self, message: str, user_msg: str | None = None):
        self.user_msg = user_msg or message
        super().__init__(message)


# ===== 爬虫异常 =====

class CrawlerError(TaobaoAssistantError):
    """爬虫模块异常的基类。"""


class LoginRequiredError(CrawlerError):
    """需要登录淘宝。"""
    def __init__(self):
        super().__init__(
            message="Taobao login required",
            user_msg="淘宝登录状态已过期，请在浏览器中重新登录淘宝后点击重试。"
        )


class CaptchaDetectedError(CrawlerError):
    """出现滑块验证码。"""
    def __init__(self):
        super().__init__(
            message="Captcha detected",
            user_msg="淘宝要求验证，请在浏览器窗口完成滑块验证后点击继续。"
        )


class RateLimitError(CrawlerError):
    """请求频率限制。"""
    def __init__(self, wait_seconds: int = 60):
        self.wait_seconds = wait_seconds
        super().__init__(
            message=f"Rate limited, need to wait {wait_seconds}s",
            user_msg=f"请求过于频繁，请等待 {wait_seconds} 秒后重试。"
        )


class NetworkError(CrawlerError):
    """网络连接错误。"""
    def __init__(self, detail: str = ""):
        super().__init__(
            message=f"Network error: {detail}",
            user_msg=f"网络连接失败{('：' + detail) if detail else ''}，请检查网络后重试。"
        )


class SearchFailedError(CrawlerError):
    """搜索失败。"""
    def __init__(self, keyword: str, detail: str = ""):
        super().__init__(
            message=f"Search failed for '{keyword}': {detail}",
            user_msg=f"搜索「{keyword}」失败，请稍后重试。{detail}"
        )


# ===== 去水印异常 =====

class WatermarkError(TaobaoAssistantError):
    """去水印模块异常的基类。"""


class ModelNotAvailableError(WatermarkError):
    """IOPaint 模型不可用。"""
    def __init__(self):
        super().__init__(
            message="IOPaint model not available",
            user_msg=(
                "水印去除功能未就绪。可能原因：\n"
                "1. IOPaint 未安装 → 终端运行: pip install iopaint\n"
                "2. LaMa 模型未下载 → 首次使用会自动下载\n"
                "3. 内存不足 → 尝试关闭其他程序后重试"
            )
        )


class WatermarkNotFoundError(WatermarkError):
    """未检测到水印。"""
    def __init__(self, image_path: str = ""):
        super().__init__(
            message=f"No watermark detected in {image_path}",
            user_msg="未检测到明显水印。您可以手动标记水印区域，或跳过此图片。"
        )


# ===== 改写异常 =====

class RewriterError(TaobaoAssistantError):
    """标题改写模块异常的基类。"""


class OllamaUnavailableError(RewriterError):
    """Ollama 服务不可用，触发备选方案。"""
    def __init__(self):
        super().__init__(
            message="Ollama not available",
            user_msg="本地 AI 改写服务未启动，已自动切换为备选改写方案。如需更好的效果，请安装并启动 Ollama。"
        )


# ===== 打包异常 =====

class PackageError(TaobaoAssistantError):
    """打包模块异常的基类。"""
