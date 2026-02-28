# EyesOnWealth - 股票实时监控工具

一个基于PyQt5的股票实时监控工具，支持多股票同时监控、拖拽排序、自定义显示等功能。

## 🚀 快速开始

### 方式一：使用启动脚本（推荐）

```bash
./run.sh
```

### 方式二：直接运行

```bash
python3.9 main_optimized.py
```

### 方式三：运行原始版本

```bash
python3.9 main.py
```

## 📋 系统要求

- Python 3.9+
- PyQt5
- tushare
- akshare
- pandas
- numpy

## 🔧 安装依赖

```bash
pip install PyQt5 tushare akshare pandas numpy
```

## 📁 项目结构

```
EyesOnWealth/
├── config.py              # 配置管理
├── utils.py               # 工具函数
├── stock_api.py           # 股票API
├── widgets.py             # UI组件
├── settings_manager.py    # 设置管理
├── stock_manager.py       # 股票管理
├── workers.py             # 工作线程
├── main_optimized.py      # 优化版主程序 ⭐
├── main.py                # 原始主程序
├── test_imports.py        # 测试脚本
├── run.sh                 # 启动脚本
├── README.md              # 本文件
└── REFACTORING_README.md  # 优化说明
```

## ✨ 主要功能

- ✅ 实时股票数据监控
- ✅ 多股票同时显示
- ✅ 拖拽排序功能
- ✅ 自定义显示列
- ✅ 窗口置顶
- ✅ 透明度调节
- ✅ 颜色主题自定义
- ✅ 股票代码/名称搜索
- ✅ 数据持久化保存

## 🎯 使用说明

### 添加股票

1. 在输入框输入股票代码（如：000001）
2. 或输入股票名称（如：平安银行）
3. 多个股票用逗号分隔
4. 按回车或点击"添加"按钮

### 删除股票

点击对应行的"删除"按钮

### 拖拽排序

直接拖动表格行进行排序

### 右键菜单

- 更改字体颜色
- 更改背景颜色
- 更改透明度
- 自定义显示列

### 窗口操作

- 🔝 按钮：切换窗口置顶
- ● 按钮：切换显示模式
- - 按钮：最小化窗口
- x 按钮：关闭窗口

## 🧪 测试

运行测试脚本验证所有模块：

```bash
python3.9 test_imports.py
```

## 📊 性能对比

| 指标 | 原始版本 | 优化版本 | 改进 |
|------|---------|---------|------|
| 主程序行数 | 980+ | ~600 | 减少40% |
| 模块数量 | 1 | 8 | 模块化 |
| 类型提示 | 0% | 100% | 显著提升 |
| 文档覆盖 | 20% | 100% | 显著提升 |

## 🔍 故障排除

### 问题1：导入错误

```
ImportError: cannot import name 'XXX' from 'PyQt5.QtCore'
```

**解决方案**：确保使用最新版本的代码，已修复所有导入问题。

### 问题2：缺少依赖

```
ModuleNotFoundError: No module named 'XXX'
```

**解决方案**：
```bash
pip install XXX
```

### 问题3：股票数据获取失败

**可能原因**：
- 网络连接问题
- API限流
- 股票代码错误

**解决方案**：
- 检查网络连接
- 稍后重试
- 确认股票代码正确

## 📝 更新日志

### v2.0 (优化版)

- ✅ 模块化重构
- ✅ 配置集中管理
- ✅ 类型提示完善
- ✅ 文档注释优化
- ✅ 性能优化
- ✅ 错误处理改进
- ✅ 资源管理优化

### v1.0 (原始版)

- ✅ 基本股票监控功能
- ✅ 拖拽排序
- ✅ 自定义显示

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 👨‍💻 作者

EyesOnWealth Team

---

**注意**：本工具仅供学习和研究使用，不构成任何投资建议。股市有风险，投资需谨慎。
