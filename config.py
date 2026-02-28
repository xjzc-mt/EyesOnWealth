"""
配置文件 - 存储应用程序的常量配置
"""
from enum import Enum


class StockStatus(Enum):
    """股票状态枚举"""
    NORMAL = '正常'
    LIMIT_UP = '涨停'
    LIMIT_DOWN = '跌停'
    NEAR_LIMIT_UP = '临近涨停'
    NEAR_LIMIT_DOWN = '临近跌停'
    UNKNOWN = '未知状态'


class AppConstants:
    """应用程序常量配置"""
    
    # 窗口配置
    DEFAULT_WINDOW_WIDTH = 600
    DEFAULT_WINDOW_HEIGHT = 300
    DEFAULT_WINDOW_X = 100
    DEFAULT_WINDOW_Y = 100
    MIN_WINDOW_WIDTH = 200
    MIN_WINDOW_HEIGHT = 200
    RESIZE_MARGIN = 10
    
    # 定时器配置
    UPDATE_INTERVAL_MS = 1000  # 1秒更新一次
    TIME_UPDATE_INTERVAL_MS = 1000  # 时间更新间隔
    
    # 线程池配置
    BASE_THREAD_COUNT = 4
    MAX_THREAD_COUNT = 20
    THREADS_PER_STOCKS = 5  # 每N只股票增加2个线程
    
    # 表格配置
    COLUMN_WIDTHS = {
        0: 60,   # 代码
        1: 70,   # 名称
        2: 60,   # 价格
        3: 65,   # 涨跌幅
        4: 70,   # 委托金额
        5: 45,   # 状态
        6: 65,   # 最高
        7: 65,   # 最低
        8: 40,   # 操作
    }
    
    # 字体配置
    DEFAULT_FONT_SIZE = 18
    TITLE_FONT_SIZE = 18
    
    # 透明度配置
    DEFAULT_OPACITY = 1.0
    MIN_OPACITY = 0.1
    MAX_OPACITY = 1.0
    
    # 文件名
    CONFIG_FILE = "user_config.json"
    STOCK_FILE = "stocks.json"
    STOCK_CODES_EXCEL = "EyesOnWealth_stock_codes.xlsx"
    DATA_DIR = "EyesOnWealthData"


class ColorConfig:
    """颜色配置"""
    
    # 状态颜色映射
    STATUS_COLOR_MAP = {
        StockStatus.LIMIT_UP.value: {"color": "black", "font_weight": "bold"},
        StockStatus.LIMIT_DOWN.value: {"color": "black", "font_weight": "bold"},
        StockStatus.NEAR_LIMIT_UP.value: {"color": "orange", "font_weight": "bold"},
        StockStatus.NEAR_LIMIT_DOWN.value: {"color": "orange", "font_weight": "bold"},
        StockStatus.NORMAL.value: {"color": "black", "font_weight": "normal"},
        StockStatus.UNKNOWN.value: {"color": "gray", "font_weight": "normal"},
    }
    
    # 默认颜色
    DEFAULT_BACKGROUND_COLOR = "white"
    DEFAULT_FONT_COLOR = "black"
    DIMMED_CELL_COLOR = "lightgray"
    DROP_INDICATOR_COLOR = "red"
