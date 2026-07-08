"""
Ollama 标题改写器 — 主方案。
通过 Ollama API 调用 Qwen2.5 模型进行中文标题改写。
"""

import requests
from src.config import OllamaConfig
from src.rewriter.prompts import REWRITE_SYSTEM_PROMPT, REWRITE_USER_TEMPLATE
from src.exceptions import OllamaUnavailableError
from src.logger import log


class OllamaRewriter:
    """
    通过 Ollama API 调用 Qwen2.5 进行标题改写。

    使用前调用 check_available() 确认 Ollama 服务可用。
    不可用时自动切到 FallbackRewriter。
    """

    def __init__(self, config: OllamaConfig):
        self.config = config
        self._available: bool | None = None  # None = 未检查

    @property
    def base_url(self) -> str:
        return self.config.base_url.rstrip("/")

    def check_available(self) -> bool:
        """
        检查 Ollama 服务是否可用。
        结果会被缓存，后续调用直接返回。
        """
        if self._available is not None:
            return self._available

        log.info(f"检查 Ollama 服务: {self.base_url}")
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                # 检查目标模型是否已下载
                models = resp.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                target = self.config.model

                # 模糊匹配（qwen2.5:7b 可能匹配 qwen2.5:7b-instruct 等）
                found = any(target in name for name in model_names)

                if found:
                    log.info(f"✅ Ollama 可用，模型 {target} 已就绪")
                    self._available = True
                else:
                    log.warning(f"⚠️ Ollama 可用，但模型 {target} 未下载。请运行: ollama pull {target}")
                    log.info(f"可用模型: {model_names}")
                    self._available = False

                return self._available
            else:
                log.warning(f"Ollama 返回异常状态码: {resp.status_code}")
                self._available = False
                return False
        except requests.ConnectionError:
            log.warning(f"无法连接 Ollama ({self.base_url})")
            self._available = False
            return False
        except Exception as e:
            log.warning(f"检查 Ollama 时出错: {e}")
            self._available = False
            return False

    def rewrite_title(
        self,
        original_title: str,
        trending_keyword: str = "",
    ) -> str:
        """
        改写单个标题。

        Args:
            original_title: 原标题
            trending_keyword: 关联的热搜关键词（可选）

        Returns:
            改写后的标题

        Raises:
            OllamaUnavailableError: Ollama 不可用
        """
        if not self.check_available():
            raise OllamaUnavailableError()

        # 构造 Prompt
        user_prompt = REWRITE_USER_TEMPLATE.format(
            original_title=original_title,
            trending_keyword=trending_keyword or "明星周边",
        )

        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": False,
        }

        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=30,
            )
            resp.raise_for_status()

            data = resp.json()
            rewritten = data.get("message", {}).get("content", "").strip()

            # 清理输出（去除引号、多余空白等）
            rewritten = rewritten.strip('"').strip("'").strip("「").strip("」")
            rewritten = rewritten.replace("\n", " ").strip()

            if not rewritten:
                log.warning(f"Ollama 返回空内容，使用原标题")
                return original_title

            log.debug(f"改写: 「{original_title[:30]}...」 → 「{rewritten[:30]}...」")
            return rewritten

        except requests.RequestException as e:
            log.error(f"Ollama API 调用失败: {e}")
            raise OllamaUnavailableError() from e

    def batch_rewrite(
        self,
        items: list[tuple[str, str]],  # [(original_title, keyword), ...]
        on_progress=None,  # Callable[[int, int], None] | None
    ) -> list[str]:
        """
        批量改写标题。

        Args:
            items: [(原标题, 热搜关键词), ...]
            on_progress: 进度回调

        Returns:
            改写后的标题列表
        """
        results = []
        total = len(items)

        for i, (original, keyword) in enumerate(items):
            try:
                rewritten = self.rewrite_title(original, keyword)
                results.append(rewritten)
            except OllamaUnavailableError:
                # 第一次失败就停止，全部降级到 fallback
                log.warning("Ollama 不可用，批量改写中断，剩余标题将使用备选方案")
                # 填充剩余为原文（上层会调用 fallback）
                results.extend([original] * (total - i))
                break
            except Exception as e:
                log.warning(f"标题改写失败 [{i+1}/{total}]: {e}")
                results.append(original)

            if on_progress:
                on_progress(i + 1, total)

        return results
