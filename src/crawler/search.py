"""
商品搜索与解析 — 在淘宝搜索关键词，提取商品信息和图片 URL。

淘宝搜索结果页结构（当前版本 2026-07）：
- 商品卡片: div[class*="doubleCard"]
- 主图: img[class*="mainPic"] 或 img[class*="mainImg"]
- 文本内容包含: 标题 + 价格 + 销量 + 店铺名
"""

import time
import re
import json
from dataclasses import dataclass
from src.crawler.browser import TaobaoBrowser
from src.crawler.anti_detect import human_delay, human_scroll, random_viewport_dwell
from src.config import CrawlingConfig
from src.logger import log
from src.exceptions import SearchFailedError


@dataclass
class ProductResult:
    title: str
    image_url: str
    price: str
    monthly_sales: str
    shop_name: str
    product_url: str
    keyword: str = ""
    product_id: str = ""


def search_products(
    browser: TaobaoBrowser,
    keyword: str,
    config: CrawlingConfig,
) -> list[ProductResult]:
    """搜索淘宝商品。"""
    log.info(f"搜索关键词: {keyword}")

    search_url = f"https://s.taobao.com/search?q={keyword}"
    if config.search_sort_by == "sales":
        search_url += "&sort=sale-desc"

    browser.navigate(search_url)
    time.sleep(3)

    if browser.check_captcha():
        log.warning("检测到验证码，等待手动处理...")
        browser.wait_for_captcha()
        browser.navigate(search_url)
        time.sleep(3)

    # 滚动加载商品
    human_scroll(browser.page, scrolls=6, min_pause=0.8, max_pause=1.5)
    random_viewport_dwell(browser.page, min_s=0.5, max_s=1.5)

    products = _extract_products_via_js(browser, keyword)

    if not products:
        log.warning(f"搜索「{keyword}」未提取到商品")
        return []

    products = products[:config.max_products_per_keyword]

    for i, p in enumerate(products):
        if not p.product_id:
            p.product_id = f"{hash(p.title + p.image_url) & 0x7FFFFFFF:08d}"

    log.info(f"搜索「{keyword}」得到 {len(products)} 个商品")
    return products


def _extract_products_via_js(browser: TaobaoBrowser, keyword: str) -> list[ProductResult]:
    """用 JavaScript 批量提取商品卡片数据。"""

    js_code = """
    var cards = document.querySelectorAll('div[class*="doubleCard"]');
    var results = [];

    for (var i = 0; i < cards.length; i++) {
        try {
            var card = cards[i];

            var mainImg = card.querySelector('img[class*="mainPic"], img[class*="mainImg"]');
            var imgSrc = '';
            if (mainImg) {
                imgSrc = mainImg.src || mainImg.getAttribute('data-src') || '';
                imgSrc = imgSrc.replace(/_\\d+x\\d+q\\d+\\.jpg_(\\.webp)?/g, '');
                if (imgSrc.indexOf('http:') === 0) imgSrc = imgSrc.replace('http:', 'https:');
            }

            var allLinks = card.querySelectorAll('a');
            var productLink = '';
            for (var j = 0; j < allLinks.length; j++) {
                var href = allLinks[j].href || '';
                if (href.indexOf('item.taobao.com') > -1 || href.indexOf('detail.tmall.com') > -1) {
                    productLink = href;
                    break;
                }
            }

            var text = (card.textContent || '').trim();

            var priceEl = card.querySelector('[class*="price"]');
            var price = '';
            if (priceEl) {
                var pm = priceEl.textContent.trim().match(/[¥￥]([\\d.]+)/);
                if (pm) price = pm[1];
            }

            var sales = '';
            var sm = text.match(/(\\d+[+万]*)人付款/);
            if (sm) sales = sm[0];

            var shopName = '';
            var parts = text.split('旺旺在线');
            if (parts.length >= 2) {
                var beforeWang = parts[parts.length - 2];
                var words = beforeWang.split(/\\s+/);
                shopName = words[words.length - 1] || '';
            }
            if (!shopName || shopName.length > 15) {
                var tailParts = text.split(/\\s+/);
                for (var k = tailParts.length - 1; k >= 0; k--) {
                    if (tailParts[k] && tailParts[k].length <= 15 &&
                        !/\\d/.test(tailParts[k]) &&
                        tailParts[k] !== '旺旺在线' &&
                        tailParts[k] !== '退货宝' &&
                        tailParts[k].indexOf('包邮') === -1) {
                        shopName = tailParts[k];
                        break;
                    }
                }
            }

            var title = text.split(/[¥￥]/)[0].trim();
            if (title.length > 80) title = title.substring(0, 80);
            if (title.length < 3) title = text.substring(0, 40).trim();

            if (imgSrc && title) {
                results.push({
                    title: title,
                    image_url: imgSrc,
                    price: price,
                    monthly_sales: sales,
                    shop_name: shopName,
                    product_url: productLink,
                    keyword: arguments[0] || ''
                });
            }
        } catch(e) {
            // skip bad cards
        }
    }

    return JSON.stringify(results);
    """

    try:
        raw = browser.page.run_js(js_code, keyword)
        if not raw:
            log.warning("JS 返回空结果")
            return []

        items = json.loads(raw)

        products = []
        for item in items:
            products.append(ProductResult(
                title=item.get("title", ""),
                image_url=item.get("image_url", ""),
                price=item.get("price", ""),
                monthly_sales=item.get("monthly_sales", ""),
                shop_name=item.get("shop_name", ""),
                product_url=item.get("product_url", ""),
                keyword=keyword,
            ))
        return products
    except Exception as e:
        log.error(f"JS 提取商品失败: {e}")
        return []


def extract_full_image_url(thumbnail_url: str) -> str:
    """清理淘宝图片 URL，去掉尺寸限制后缀。"""
    url = thumbnail_url.replace("http:", "https:")
    url = re.sub(r'_\d+x\d+q\d+\.jpg_(\.webp)?', '', url)
    url = re.sub(r'_\d+x\d+\.(jpg|png|webp|jpeg)', r'.\1', url)
    url = re.sub(r'\.(jpg|png)_\d+x\d+', r'.\1', url)
    if "?" in url:
        url = url.split("?")[0]
    return url
