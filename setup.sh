#!/bin/bash
# ============================================================
#  淘宝电商助手 - 一键安装脚本
#  适用于 macOS / Linux
# ============================================================

set -e

echo ""
echo "=========================================="
echo "  🛒 淘宝电商助手 - 安装向导"
echo "=========================================="
echo ""

# ---- 检查 Python ----
echo "📌 检查 Python 环境..."
if command -v python3 &> /dev/null; then
    PYTHON=python3
    echo "   ✅ Python $(python3 --version)"
elif command -v python &> /dev/null; then
    PYTHON=python
    echo "   ✅ Python $(python --version)"
else
    echo "   ❌ 未找到 Python，请先安装 Python 3.10+"
    echo "   下载地址: https://www.python.org/downloads/"
    exit 1
fi

# ---- 创建虚拟环境 ----
echo ""
echo "📦 创建 Python 虚拟环境..."
if [ ! -d "venv" ]; then
    $PYTHON -m venv venv
    echo "   ✅ 虚拟环境已创建"
else
    echo "   ✅ 虚拟环境已存在"
fi

source venv/bin/activate

# ---- 安装依赖 ----
echo ""
echo "📥 安装 Python 依赖..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "   ✅ 依赖安装完成"

# ---- 创建数据目录 ----
echo ""
echo "📁 创建数据目录..."
mkdir -p data/downloads data/cleaned data/exports data/cache
echo "   ✅ 数据目录已创建"

# ---- 检测 Ollama ----
echo ""
echo "🤖 检测 Ollama (AI 标题改写引擎)..."
if command -v ollama &> /dev/null; then
    echo "   ✅ Ollama 已安装"
    echo ""
    echo "   是否下载 Qwen2.5 模型? (需要约 4GB 空间)"
    read -p "   [y/N] " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "   正在下载 Qwen2.5 模型..."
        ollama pull qwen2.5:7b
        echo "   ✅ 模型下载完成"
    else
        echo "   ⏭️ 跳过模型下载（将使用备选改写方案）"
    fi
else
    echo "   ⚠️ 未检测到 Ollama"
    echo "   标题改写将使用备选方案。"
    echo "   如需更好的效果，请访问 https://ollama.com 安装 Ollama"
fi

# ---- 完成 ----
echo ""
echo "=========================================="
echo "  ✅ 安装完成！"
echo "=========================================="
echo ""
echo "启动方式:"
echo "   source venv/bin/activate"
echo "   streamlit run run.py"
echo ""
echo "或在终端直接运行:"
echo "   bash run.sh"
echo ""
