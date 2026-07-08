#!/bin/bash
# ============================================================
#  淘宝电商助手 - 快速启动脚本
# ============================================================

cd "$(dirname "$0")"

if [ -d "venv" ]; then
    source venv/bin/activate
fi

echo "🛒 启动淘宝电商助手..."
echo "浏览器将自动打开，如未打开请访问: http://localhost:8501"
echo "按 Ctrl+C 停止运行。"
echo ""

streamlit run src/ui/app.py --server.port 8501 --server.headless false
