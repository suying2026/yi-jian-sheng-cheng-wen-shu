#!/bin/bash
# 一键生成文书 — 双击启动脚本
# 使用方法：双击此文件，或在终端执行 bash "启动应用.command"

cd "$(dirname "$0")"

echo "============================================================"
echo "  一键生成文书 — 正在启动..."
echo "============================================================"

# 检查 Python3
if ! command -v python3 &>/dev/null; then
    echo "❌ 未找到 Python3，请先安装: https://www.python.org/downloads/"
    read -n 1 -s -r -p "按任意键退出..."
    exit 1
fi

# 检查并安装依赖（首次运行需要联网）
echo "→ 检查依赖..."
python3 -c "import flask, docxtpl, docx" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "→ 首次运行，正在安装依赖（约需 1 分钟）..."
    python3 -m pip install -r requirements.txt --quiet
    if [ $? -ne 0 ]; then
        echo "❌ 依赖安装失败，请检查网络后重试"
        read -n 1 -s -r -p "按任意键退出..."
        exit 1
    fi
fi

echo "→ 启动服务..."
python3 app.py &

# 等待服务就绪
sleep 3

# 自动打开浏览器
URL="http://127.0.0.1:5005"
open "$URL"
echo "✅ 已打开浏览器: $URL"
echo ""
echo "  使用完毕后，关闭本窗口即可停止服务。"
echo "  若此窗口被关闭，服务也会停止。"
echo ""
wait
