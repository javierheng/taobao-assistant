#!/usr/bin/env python3
"""
淘宝电商助手 - Streamlit 入口

用法:
    streamlit run run.py
"""

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 直接导入并运行 app 的 main 函数
# 这样 streamlit run run.py 等同于 streamlit run src/ui/app.py
from src.ui.app import main

if __name__ == "__main__":
    main()
