"""
热搜关键词采集 — 多源聚合淘宝热搜关键词。
数据来源：suggest API + 首页热搜模块 + 搜索下拉建议。
"""

import time
import requests
from dataclasses import dataclass, field
from src.logger import log


@dataclass
class KeywordResult:
    keyword: str                  # 关键词文本
    popularity: str = ""          # 热度描述 (如 "710.5w")
    trend_direction: str = ""     # "up" | "down" | "stable"
    category: str = "明星周边"    # 分类
    source: str = ""              # 数据来源


# 明星相关的搜索前缀，用于生成搜索建议
CELEBRITY_SEARCH_PREFIXES = [
    "明星签名",
    "签名照",
    "明星周边",
    "亲笔签名",
    "明星卡片",
    "偶像签名",
    "明星海报",
]

# 热门明星姓名（用于生成搜索词）
HOT_CELEBRITIES = [
    "周杰伦", "蔡徐坤", "王一博", "肖战", "易烊千玺",
    "王俊凯", "王源", "迪丽热巴", "杨幂", "赵丽颖",
    "刘德华", "周星驰", "林俊杰", "陈奕迅", "邓紫棋",
    "BLACKPINK", "BTS", "TFBOYS", "时代少年团", "鞠婧祎",
    "檀健次", "张凌赫", "白鹿", "王鹤棣", "虞书欣",
]


def get_trending_from_suggest_api() -> list[KeywordResult]:
    """
    从淘宝 suggest API 获取热搜关键词（免费，无需认证）。
    API: https://suggest.taobao.com/sug?area=sug_hot
    """
    try:
        resp = requests.get(
            "https://suggest.taobao.com/sug",
            params={"area": "sug_hot"},
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Referer": "https://www.taobao.com",
            },
            timeout=10,
        )
        data = resp.json()
        results = []
        for item in data.get("result", []):
            keyword = item[0] if isinstance(item, list) and len(item) > 0 else str(item)
            results.append(KeywordResult(
                keyword=keyword,
                popularity="",
                trend_direction="stable",
                source="suggest_api",
            ))
        log.info(f"从 suggest API 获取到 {len(results)} 个热搜词")
        return results
    except Exception as e:
        log.warning(f"suggest API 调用失败: {e}")
        return []


def get_celebrity_keywords() -> list[KeywordResult]:
    """
    生成明星相关的搜索关键词。
    结合热门明星 + 周边类型前缀。
    """
    results = []
    suffixes = ["签名照", "签名", "周边", "卡片", "海报", "小卡", "写真"]

    for celebrity in HOT_CELEBRITIES[:15]:  # 限制数量
        for suffix in suffixes[:3]:  # 取前3个后缀
            keyword = f"{celebrity}{suffix}"
            results.append(KeywordResult(
                keyword=keyword,
                popularity="",
                trend_direction="stable",
                category="明星周边",
                source="generated",
            ))

    log.info(f"生成 {len(results)} 个明星关键词")
    return results


def get_manual_star_keywords(star_names: list[str]) -> list[KeywordResult]:
    """
    根据用户输入的明星名字生成关键词。
    """
    results = []
    suffixes = ["签名照", "签名", "周边", "卡片", "海报", "小卡"]

    for name in star_names:
        name = name.strip()
        if not name:
            continue
        for suffix in suffixes:
            keyword = f"{name}{suffix}"
            results.append(KeywordResult(
                keyword=keyword,
                popularity="",
                trend_direction="stable",
                category="明星周边",
                source="manual_input",
            ))

    return results


def aggregate_keywords(
    star_names: list[str] | None = None,
    use_api: bool = True,
    max_keywords: int = 50,
) -> list[KeywordResult]:
    """
    聚合所有来源的关键词，去重后返回。

    Args:
        star_names: 用户输入的明星名字列表
        use_api: 是否尝试调用淘宝 suggest API
        max_keywords: 最多返回的关键词数量
    """
    all_keywords: list[KeywordResult] = []
    seen = set()

    # 1. 尝试淘宝 suggest API
    if use_api:
        api_keywords = get_trending_from_suggest_api()
        for kw in api_keywords:
            if kw.keyword not in seen:
                seen.add(kw.keyword)
                all_keywords.append(kw)

    # 2. 明星相关关键词
    if star_names:
        manual_keywords = get_manual_star_keywords(star_names)
        for kw in manual_keywords:
            if kw.keyword not in seen:
                seen.add(kw.keyword)
                all_keywords.append(kw)
    else:
        celebrity_keywords = get_celebrity_keywords()
        for kw in celebrity_keywords:
            if kw.keyword not in seen:
                seen.add(kw.keyword)
                all_keywords.append(kw)

    log.info(f"关键词聚合完成，共 {len(all_keywords)} 个（去重后）")

    # 限制数量
    return all_keywords[:max_keywords]
