"""
备选标题改写器 — 基于 jieba 分词 + 同义词替换。

当 Ollama 不可用时的降级方案。
"""

import json
import random
from pathlib import Path
import jieba
from src.logger import log


class FallbackRewriter:
    """
    基于分词和同义词替换的标题改写器。
    不依赖任何外部服务，永远可用。

    改写策略：
    1. jieba 分词
    2. 识别核心词（明星名、商品类型）和修饰词
    3. 对修饰词进行同义词替换
    4. 重新排列语序（把热搜关键词放前面）
    """

    # 核心词性标注：这些类型的词必须保留
    CORE_POS = {"nr", "nz", "eng"}  # 人名、专有名词、英文

    def __init__(self):
        self.synonyms: dict[str, list[str]] = {}
        self._load_synonyms()

    def _load_synonyms(self):
        """加载同义词词典。"""
        # 尝试从 data/synonyms.json 加载
        synonym_paths = [
            Path("data/synonyms.json"),
            Path(__file__).parent.parent.parent / "data" / "synonyms.json",
        ]
        for path in synonym_paths:
            if path.exists():
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        self.synonyms = json.load(f)
                    log.info(f"加载同义词词典: {path} ({len(self.synonyms)} 组)")
                    break
                except Exception as e:
                    log.warning(f"加载同义词词典失败: {e}")

        if not self.synonyms:
            self.synonyms = self._default_synonyms()
            log.info("使用内置默认同义词词典")

    @staticmethod
    def _default_synonyms() -> dict[str, list[str]]:
        """内置的默认同义词词典。"""
        return {
            "热门": ["爆款", "热销", "流行", "人气", "畅销"],
            "正品": ["官方", "认证", "真品", "原版", "正版"],
            "限量": ["珍藏", "稀有", "限定", "绝版", "限量版"],
            "精美": ["精致", "高端", "华丽", "精美绝伦", "考究"],
            "全新": ["崭新", "未拆封", "完好", "全新未用"],
            "收藏": ["珍藏", "典藏", "藏品", "精品"],
            "实物": ["实拍", "实图", "实物拍摄"],
            "高清": ["超清", "高清大图", "高画质"],
            "明星": ["偶像", "艺人", "名人"],
            "周边": ["衍生品", "纪念品", "收藏品"],
            "粉丝": ["歌迷", "影迷", "爱好者"],
            "经典": ["传奇", "不朽", "殿堂级"],
            "超值": ["划算", "实惠", "性价比高"],
            "促销": ["特价", "优惠", "折扣", "活动价"],
            "包邮": ["免运费", "全国包邮", "运费险"],
        }

    def rewrite_title(
        self,
        original_title: str,
        trending_keyword: str = "",
    ) -> str:
        """
        改写标题。

        Args:
            original_title: 原标题
            trending_keyword: 热搜关键词（会尽量放到标题前面）

        Returns:
            改写后的标题
        """
        if not original_title:
            return ""

        # 1. 分词
        words = list(jieba.cut(original_title))

        # 2. 对每个词决定是否替换
        rewritten_words = []
        for word in words:
            word_stripped = word.strip()
            if not word_stripped:
                continue

            # 检查是否有同义词
            if word_stripped in self.synonyms:
                # 30% 概率替换（不是每个词都要换，保持自然）
                if random.random() < 0.5:
                    replacement = random.choice(self.synonyms[word_stripped])
                    rewritten_words.append(replacement)
                    continue

            rewritten_words.append(word_stripped)

        # 3. 如果有关键词，尝试放到前面
        if trending_keyword:
            kw_core = trending_keyword.replace("明星", "").replace("周边", "").replace("签名", "")
            # 搜索关键词中的核心部分是否已经在标题中
            keyword_in_title = any(kw_core in w for w in rewritten_words)

            if keyword_in_title:
                # 把包含关键词的词移到前面
                for i, w in enumerate(rewritten_words):
                    if kw_core in w:
                        word = rewritten_words.pop(i)
                        rewritten_words.insert(0, word)
                        break

        # 4. 重新组合
        result = " ".join(rewritten_words)  # 用空格分隔

        # 5. 如果结果和原文太像，随机调换一些词的顺序
        if result.replace(" ", "") == original_title.replace(" ", ""):
            if len(rewritten_words) >= 4:
                # 交换前两个和后两个修饰词的位置
                mid = len(rewritten_words) // 2
                rewritten_words = (
                    rewritten_words[mid:] + rewritten_words[:mid]
                )
            result = " ".join(rewritten_words)

        # 6. 长度控制
        if len(result) > 60:
            result = result[:60]

        log.debug(f"备选改写: 「{original_title[:30]}...」 → 「{result[:30]}...」")
        return result

    def batch_rewrite(
        self,
        items: list[tuple[str, str]],
        on_progress=None,
    ) -> list[str]:
        """批量改写。"""
        results = []
        total = len(items)
        for i, (original, keyword) in enumerate(items):
            result = self.rewrite_title(original, keyword)
            results.append(result)
            if on_progress:
                on_progress(i + 1, total)
        return results
