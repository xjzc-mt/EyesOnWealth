#!/bin/bash
# EyesOnWealth 快速启动脚本

echo "========================================"
echo "  EyesOnWealth 股票监控工具"
echo "  优化版本启动器"
echo "========================================"
echo ""

# 检查Python版本
PYTHON_CMD=""
if command -v python3.9 &> /dev/null; then
    PYTHON_CMD="python3.9"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "❌ 错误: 未找到Python解释器"
    exit 1
fi

echo "✓ 使用Python: $PYTHON_CMD"
$PYTHON_CMD --version
echo ""

# 检查依赖
echo "检查依赖..."
$PYTHON_CMD -c "import PyQt5" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 缺少依赖: PyQt5"
    echo "请运行: pip install PyQt5"
    exit 1
fi

$PYTHON_CMD -c "import tushare" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 缺少依赖: tushare"
    echo "请运行: pip install tushare"
    exit 1
fi

$PYTHON_CMD -c "import akshare" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 缺少依赖: akshare"
    echo "请运行: pip install akshare"
    exit 1
fi

echo "✓ 所有依赖已安装"
echo ""

# 运行测试
echo "运行快速测试..."
$PYTHON_CMD test_imports.py
if [ $? -ne 0 ]; then
    echo ""
    echo "❌ 测试失败，请检查代码"
    exit 1
fi

echo ""
echo "========================================"
echo "  启动应用程序..."
echo "========================================"
echo ""

# 启动应用
$PYTHON_CMD main_optimized.py
