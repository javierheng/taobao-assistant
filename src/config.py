"""
配置管理器 — 加载并验证 config.yaml。
"""

import os
import yaml
from pathlib import Path
from pydantic import BaseModel, Field


class BrowserConfig(BaseModel):
    chrome_profile_path: str = ""
    headless: bool = False
    page_load_timeout: int = 30


class CrawlingConfig(BaseModel):
    max_products_per_keyword: int = 20
    min_delay_seconds: float = 2.0
    max_delay_seconds: float = 5.0
    max_retries: int = 3
    search_sort_by: str = "sales"


class OllamaConfig(BaseModel):
    base_url: str = "http://localhost:11434"
    model: str = "qwen2.5:7b"
    temperature: float = 0.8
    max_tokens: int = 128


class IOPaintConfig(BaseModel):
    model: str = "lama"
    device: str = "cpu"
    model_dir: str = "./models/iopaint"
    server_port: int = 8087


class WatermarkDefaultRegion(BaseModel):
    x: float = 0.70
    y: float = 0.75
    width: float = 0.30
    height: float = 0.25


class WatermarkConfig(BaseModel):
    mode: str = "default"
    mask_padding_px: int = 10
    default_region: WatermarkDefaultRegion = WatermarkDefaultRegion()


class OutputConfig(BaseModel):
    data_dir: str = "./data"
    image_format: str = "png"


class Config(BaseModel):
    browser: BrowserConfig = BrowserConfig()
    crawling: CrawlingConfig = CrawlingConfig()
    ollama: OllamaConfig = OllamaConfig()
    iopaint: IOPaintConfig = IOPaintConfig()
    watermark: WatermarkConfig = WatermarkConfig()
    output: OutputConfig = OutputConfig()

    @property
    def project_root(self) -> Path:
        return Path(__file__).parent.parent

    @property
    def downloads_dir(self) -> Path:
        p = Path(self.output.data_dir) / "downloads"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cleaned_dir(self) -> Path:
        p = Path(self.output.data_dir) / "cleaned"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def exports_dir(self) -> Path:
        p = Path(self.output.data_dir) / "exports"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cache_dir(self) -> Path:
        p = Path(self.output.data_dir) / "cache"
        p.mkdir(parents=True, exist_ok=True)
        return p


def load_config(config_path: str | None = None) -> Config:
    """
    加载配置文件。优先级：
    1. 传入的 config_path
    2. 环境变量 TAOBAO_ASSISTANT_CONFIG
    3. 项目根目录下的 config.yaml
    """
    if config_path is None:
        config_path = os.environ.get("TAOBAO_ASSISTANT_CONFIG")

    if config_path is None:
        project_root = Path(__file__).parent.parent
        config_path = project_root / "config.yaml"
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        # 使用默认配置
        return Config()

    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if raw is None:
        return Config()

    return Config(**raw)
