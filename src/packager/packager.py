"""
素材打包器 — 将处理好的图片和标题打包为 ZIP 文件。
"""

import csv
import zipfile
import shutil
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from src.logger import log


@dataclass
class PackageItem:
    image_path: str              # 去水印后的图片路径
    title: str                   # 改写后的标题
    original_title: str          # 原标题（参考）
    keyword: str                 # 热搜关键词
    product_url: str = ""        # 竞品链接（参考）
    notes: str = ""              # 用户备注


def create_upload_package(
    items: list[PackageItem],
    output_dir: Path,
    package_name: str = "",
) -> str:
    """
    创建上传素材 ZIP 包。

    ZIP 包内容：
    ├── images/                  # 去水印后的图片
    ├── titles.csv               # 图片与标题对应表
    ├── README.txt               # 上传说明（中文）
    └── checklist.txt            # 上传步骤清单

    Args:
        items: 打包素材列表
        output_dir: 输出目录
        package_name: ZIP 文件名（不含后缀），为空则自动生成

    Returns:
        ZIP 文件的绝对路径
    """
    if not items:
        raise ValueError("没有可打包的素材")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not package_name:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        package_name = f"taobao_upload_{timestamp}"

    # 创建临时目录
    temp_dir = output_dir / package_name
    temp_dir.mkdir(parents=True, exist_ok=True)
    images_dir = temp_dir / "images"
    images_dir.mkdir(exist_ok=True)

    # 1. 复制图片到 images/ 目录
    image_mapping = []
    for i, item in enumerate(items):
        src = Path(item.image_path)
        if not src.exists():
            log.warning(f"图片不存在，跳过: {src}")
            continue

        # 生成规范的文件名
        ext = src.suffix or ".png"
        new_name = f"product_{i+1:03d}{ext}"
        dst = images_dir / new_name
        shutil.copy2(src, dst)

        image_mapping.append({
            "filename": new_name,
            "title": item.title,
            "original_title": item.original_title,
            "keyword": item.keyword,
            "product_url": item.product_url,
            "notes": item.notes,
        })

    if not image_mapping:
        # 清理空目录
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise ValueError("没有成功复制任何图片")

    # 2. 生成 CSV
    csv_path = temp_dir / "titles.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "filename", "title", "original_title", "keyword", "product_url", "notes"
        ])
        writer.writeheader()
        writer.writerows(image_mapping)

    # 3. 生成 README
    readme_path = temp_dir / "README.txt"
    readme_content = _generate_readme(len(image_mapping))
    readme_path.write_text(readme_content, encoding="utf-8")

    # 4. 生成上传清单
    checklist_path = temp_dir / "checklist.txt"
    checklist_content = _generate_checklist(image_mapping)
    checklist_path.write_text(checklist_content, encoding="utf-8")

    # 5. 打包 ZIP
    zip_path = output_dir / f"{package_name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in temp_dir.rglob("*"):
            if file_path.is_file():
                arcname = file_path.relative_to(output_dir)
                zf.write(file_path, arcname)

    # 6. 清理临时目录
    shutil.rmtree(temp_dir, ignore_errors=True)

    log.info(f"打包完成: {zip_path} ({len(image_mapping)} 张图片, {zip_path.stat().st_size / 1024:.0f} KB)")
    return str(zip_path.absolute())


def _generate_readme(image_count: int) -> str:
    """生成使用说明。"""
    return f"""========================================
  淘宝电商助手 - 素材包使用说明
========================================

本素材包包含 {image_count} 个商品的图片和标题，可直接用于淘宝店铺发布。

📁 文件说明：
  - images/         去水印后的商品图片
  - titles.csv      图片与标题对应表（可用 Excel 打开）
  - checklist.txt   发布步骤清单

📋 CSV 表格列说明：
  - filename        对应的图片文件名
  - title           改写后的标题（可以直接复制使用）
  - original_title  原标题（仅供参考）
  - keyword         热搜关键词
  - product_url     竞品链接（仅供参考）
  - notes           备注

⚠️ 注意事项：
  1. 上传前请再次检查图片是否符合淘宝要求
  2. 建议根据实际情况调整价格和库存
  3. 发布后关注淘宝后台的商品审核状态

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""


def _generate_checklist(image_mapping: list[dict]) -> str:
    """生成上传步骤清单。"""
    lines = [
        "=" * 40,
        "  淘宝商品发布步骤清单",
        "=" * 40,
        "",
        "请按照以下步骤逐条发布商品：",
        "",
    ]

    for i, item in enumerate(image_mapping, 1):
        lines.append(f"--- 商品 {i} ---")
        lines.append(f"标题: {item['title']}")
        lines.append(f"图片: images/{item['filename']}")
        lines.append(f"热搜词: {item['keyword']}")
        lines.append("")

    lines.extend([
        "=" * 40,
        "  发布操作步骤",
        "=" * 40,
        "",
        "1. 打开淘宝卖家中心: https://myseller.taobao.com",
        "2. 点击左侧菜单「宝贝管理」→「发布宝贝」",
        "3. 选择正确的商品类目（如: 娱乐休闲 → 明星周边）",
        "4. 复制上面对应的标题粘贴到标题框",
        "5. 上传对应的图片（支持拖拽上传）",
        "6. 填写价格、库存、运费等信息",
        "7. 检查无误后点击「发布」",
        "8. 重复以上步骤发布其他商品",
        "",
        "💡 提示: 建议先发布 1-2 个商品测试，确认无误后再批量发布。",
    ])

    return "\n".join(lines)
