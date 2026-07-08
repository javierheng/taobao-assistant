"""
浏览器管理器 — DrissionPage 生命周期管理。
连接已有 Chrome 浏览器，保持淘宝登录态。
"""

import time
from pathlib import Path
from DrissionPage import ChromiumPage, ChromiumOptions
from src.config import BrowserConfig
from src.logger import log
from src.exceptions import LoginRequiredError


class TaobaoBrowser:
    """
    管理 DrissionPage ChromiumPage 实例。

    策略：
    - 连接已有的 Chrome 浏览器以保持登录态
    - 绝不使用 headless 模式（淘宝会检测）
    - 浏览器窗口保持可见，用户可手动干预（如过验证码）
    """

    def __init__(self, config: BrowserConfig):
        self.config = config
        self._page: ChromiumPage | None = None

    @property
    def page(self) -> ChromiumPage:
        """获取或创建浏览器页面。"""
        if self._page is None:
            self._page = self._create_page()
        return self._page

    def _create_page(self) -> ChromiumPage:
        """创建 ChromiumPage 实例。"""
        log.info("正在初始化浏览器...")

        co = ChromiumOptions()

        # 配置 Chrome 用户数据目录以保持登录态
        if self.config.chrome_profile_path:
            co.set_user_data_path(self.config.chrome_profile_path)
            log.info(f"使用 Chrome 配置目录: {self.config.chrome_profile_path}")

        # 关键：绝不 headless
        co.headless(False)

        # 反自动化检测参数
        co.set_argument("--disable-blink-features=AutomationControlled")
        co.set_argument("--no-sandbox")
        co.set_argument("--disable-gpu")
        co.set_argument("--disable-dev-shm-usage")

        # 窗口大小
        co.set_argument("--window-size=1280,900")

        page = ChromiumPage(co)
        log.info("浏览器初始化完成")
        return page

    def ensure_logged_in(self) -> bool:
        """
        检查是否已登录淘宝。
        如果未登录，导航到登录页等待用户扫码。
        返回 True 表示已登录。
        """
        log.info("检查淘宝登录状态...")

        try:
            self.page.get("https://www.taobao.com")
            time.sleep(3)

            # 检查页面是否显示已登录状态
            # 已登录的标志：页面上存在用户昵称或"我的淘宝"链接
            html = self.page.html
            logged_in_indicators = [
                "我的淘宝",
                "site-nav-login",
                "J_SiteNavLogin",
                "site-nav-user",
            ]

            is_logged_in = any(indicator in html for indicator in logged_in_indicators)

            if is_logged_in:
                log.info("✅ 淘宝登录状态正常")
                return True

            # 未登录 — 提示用户扫码
            log.warning("⚠️ 未登录淘宝，正在跳转登录页...")
            self.page.get("https://login.taobao.com/member/login.jhtml")
            log.info("请在浏览器窗口中扫码登录淘宝，然后返回此工具继续操作。")

            # 等待用户登录（最多等 5 分钟）
            for i in range(150):  # 150 * 2秒 = 5分钟
                time.sleep(2)
                try:
                    current_url = self.page.url
                    # 登录成功后通常会跳转到淘宝首页或之前访问的页面
                    if "login.taobao.com" not in current_url:
                        log.info("✅ 登录成功！")
                        return True
                except Exception:
                    pass

            # 超时
            log.error("登录超时")
            return False

        except Exception as e:
            log.error(f"登录检查失败: {e}")
            return False

    def navigate(self, url: str):
        """导航到指定 URL，带加载等待。"""
        log.debug(f"导航: {url}")
        self.page.get(url)
        self._wait_for_page_ready()

    def _wait_for_page_ready(self):
        """等待页面 JS 渲染完成。"""
        try:
            self.page.wait.load_complete()
            # 淘宝页面有很多异步请求，额外等几秒
            time.sleep(3)
        except Exception:
            time.sleep(self.config.page_load_timeout)

    def get_page_html(self) -> str:
        """获取当前页面的渲染后 HTML。"""
        return self.page.html

    def check_captcha(self) -> bool:
        """
        检查是否出现了验证码。
        返回 True 表示检测到验证码。
        """
        html = self.get_page_html()
        captcha_indicators = [
            "nc_1_n1z",           # 阿里滑块验证码
            "baxia-dialog",       # 阿里风控弹窗
            "captcha",
            "验证码",
            "请按住滑块",
            "请完成安全验证",
        ]
        detected = any(indicator in html for indicator in captcha_indicators)
        if detected:
            log.warning("⚠️ 检测到验证码，请在浏览器中手动完成验证")
        return detected

    def wait_for_captcha(self, timeout: int = 120) -> bool:
        """
        等待用户手动完成验证码。
        返回 True 表示验证已通过。
        """
        log.info("等待手动验证...")
        for i in range(timeout):
            time.sleep(1)
            if not self.check_captcha():
                log.info("✅ 验证已通过")
                return True
        log.error("验证超时")
        return False

    def close(self):
        """
        关闭浏览器连接。
        注意：不会关闭浏览器窗口，用户手动关闭即可。
        """
        if self._page is not None:
            try:
                self._page.quit()
            except Exception:
                pass
            self._page = None
            log.info("浏览器连接已关闭")

    def __del__(self):
        self.close()
