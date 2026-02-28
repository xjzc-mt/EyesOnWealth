import os
import json
import re
from enum import Enum

from PyQt5.QtCore import Qt, QTimer, QThreadPool, QObject, pyqtSignal, QEvent, QRunnable
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton,
                             QSpacerItem, QSizePolicy, QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QCheckBox,
                             QMenu, QColorDialog, QInputDialog, QAbstractItemView, QLayout)
from PyQt5.QtGui import QFont, QColor, QPainter, QPen
import tushare as ts
import akshare as ak
from datetime import datetime
import pandas as pd
import numpy as np
import sys


def resource_path(relative_path):
    """ 获取持久化存储路径 """
    if getattr(sys, 'frozen', False):  # 打包后模式
        base_path = os.path.join(os.path.dirname(sys.executable), "EyesOnWealthData")  # 用户目录下新建文件夹
    else:  # 开发模式
        base_path = os.path.dirname(os.path.abspath(__file__))

    # 确保目录存在
    os.makedirs(base_path, exist_ok=True)
    return os.path.join(base_path, relative_path)

EXCEL_FILE = resource_path("EyesOnWealth_stock_codes.xlsx")

def update_stock_codes_excel():
    try:
        if os.path.exists(EXCEL_FILE):
            # 检查文件是否可写
            if not os.access(EXCEL_FILE, os.W_OK):
                print("警告：股票代码文件不可写，尝试重新生成...")
                os.remove(EXCEL_FILE)

        need_update = True
        if os.path.exists(EXCEL_FILE):
            mtime = os.path.getmtime(EXCEL_FILE)
            file_date = datetime.fromtimestamp(mtime).date()
            today = datetime.today().date()
            if file_date == today:
                print("今天的股票代码数据已更新，不再更新。")
                need_update = False

        if need_update:
            print("数据库股票代码数据同步中...")
            df = ak.stock_info_a_code_name()
            df.to_excel(EXCEL_FILE, index=False)
            print("股票代码数据更新成功！")
    except Exception as e:
        print("更新股票代码数据失败：", e)
        # 检查错误类型
        if isinstance(e, PermissionError):
            print(f"请检查文件权限：{EXCEL_FILE}")

def convert_name_to_code(name):
    """
    从 Excel 文件中查找证券名称对应的股票代码，使用模糊匹配方式：
      - 如果找到匹配项，则返回第一个匹配到的股票代码；
      - 如果未找到，则返回 None。
    """
    if not os.path.exists(EXCEL_FILE):
        # 如果文件不存在，则先尝试更新
        update_stock_codes_excel()
    try:
        df = pd.read_excel(EXCEL_FILE, dtype={'code': str})
        # 使用 contains 模糊匹配证券名称（注意匹配时区分大小写，可根据实际情况调整）
        result = df[df['name'].str.contains(name, na=False)]
        if not result.empty:
            code = result.iloc[0]['code']
            return str(code)
        else:
            print(f"未找到名称包含 '{name}' 的股票")
            return None
    except Exception as e:
        print(f"转换证券名称 {name} 到代码失败: {e}")
        return None

def get_stock_info(symbol):
    """获取股票的实时信息"""
    try:
        # 获取实时行情
        df = ts.get_realtime_quotes(symbol)
        if df is None or df.empty:
            print(f"获取股票 {symbol} 数据失败: 数据为空")
            return None

        # 提取数据
        raw_data = df.iloc[0]
        name = raw_data["name"]
        price = float(raw_data["price"])
        pre_close = float(raw_data["pre_close"])
        change = ((price - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        high = ((float(raw_data["high"]) - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        low = ((float(raw_data["low"]) - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        amount = float(raw_data["b1_v"]) * 100 * float(raw_data["b1_p"]) if float(raw_data["b1_p"]) > 0 \
            else float(raw_data["a1_v"]) * 100 * float(raw_data["a1_p"]) if float(raw_data["a1_p"]) > 0 \
            else 0  # 委托金额
        status = "涨停" if (change >= 9) and (not raw_data.get("a1_v", "0").strip())\
            else "跌停" if (change <= -9) and (not raw_data.get("b1_v", "0").strip()) \
            else "正常"

        query_time = raw_data["date"] + ' ' + raw_data["time"]

        return {"symbol": symbol, "name": name, "price": price, "change": change, "amount": amount, "status": status,
                "high": high, "low": low, "query_time": query_time}
    except Exception as e:
        print(f"获取股票 {symbol} 信息失败：{e}")
        return {
            "symbol": symbol,
            "name": "数据异常",
            "price": 0.0,
            "change": 0.0,
            "amount": 0.0,
            "status": "未知状态",
            "high": 0.0,
            "low": 0.0,
            "query_time": ""
        }

# ================= 新增：自定义可拖拽表格（带红色虚线落点指示） =================
class DraggableTableWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        # 开启内部拖拽移动模式
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.dropIndicatorRow = None
        self._callback_ref = None  # 确保已定义这个成员变量
        self.setDragDropOverwriteMode(False)  # 新增：禁止覆盖模式


    def dragMoveEvent(self, event):
        super().dragMoveEvent(event)
        pos = event.pos()
        index = self.indexAt(pos)
        if index.isValid():
            visual_rect = self.visualRect(index)
            # 当鼠标在行中间下方时，落点在下一行
            self.dropIndicatorRow = index.row() + 1 if pos.y() > visual_rect.center().y() else index.row()
        else:
            # 允许拖放到最后一行之后
            self.dropIndicatorRow = self.rowCount()
        self.viewport().update()


    def dropEvent(self, event):
        if event.source() == self:
            from_row = self.currentRow() # 获取拖拽起始行
            pos = event.pos() # 计算目标位置

            # 使用与dragMoveEvent相同的逻辑计算目标行
            index = self.indexAt(pos)
            if index.isValid():
                visual_rect = self.visualRect(index)
                to_row = index.row() + 1 if pos.y() > visual_rect.center().y() else index.row()
            else:
                to_row = self.rowCount()  # 直接使用最后一行之后的位置

            # 修复：如果目标行等于当前行数，说明要插入到最后，不需要额外处理
            if to_row == self.rowCount():
                # 直接插入到最后一行
                self.insertRow(to_row)
            else:
                self.insertRow(to_row)  # 插入新行

            if to_row <= from_row:  # 向上移动时，因为插入了一条新行所以要+1
                from_row += 1

            self.blockSignals(True)
            items = [self.takeItem(from_row, col) for col in range(self.columnCount())]
            widgets = [self.cellWidget(from_row, col) for col in range(self.columnCount())]
            for col in range(self.columnCount()):
                self.setItem(to_row, col, items[col])
                if widgets[col]:
                    self.setCellWidget(to_row, col, widgets[col])

            self.blockSignals(False)

            # 删除原来的空行
            remove_row = from_row
            if remove_row < self.rowCount():
                self.removeRow(remove_row)

            # 触发回调并更新
            if self._callback_ref and (callback := self._callback_ref()):
                callback()
            self.dropIndicatorRow = None
            self.viewport().update()


    def register_order_callback(self, callback):
        from weakref import WeakMethod
        self._callback_ref = WeakMethod(callback)  # 替换原有弱引用方式




    def paintEvent(self, event):
        super().paintEvent(event)
        if self.dropIndicatorRow is not None and self.dropIndicatorRow <= self.rowCount():
            current_row = self.currentRow()
            if current_row != self.dropIndicatorRow and current_row + 1 != self.dropIndicatorRow:
                painter = QPainter(self.viewport())
                pen = QPen(Qt.red, 2, Qt.DashLine)
                painter.setPen(pen)

                # 修正落点位置计算逻辑
                if self.rowCount() == 0:  # 空表格时显示在顶部
                    y = 0
                elif self.dropIndicatorRow == self.rowCount():  # 最后一行之后的位置
                    last_row = self.rowCount() - 1
                    y = self.rowViewportPosition(last_row) + self.rowHeight(last_row)
                else:
                    y = self.rowViewportPosition(min(self.dropIndicatorRow, self.rowCount() - 1))

                painter.drawLine(0, y, self.viewport().width(), y)



class WorkerSignals(QObject):
    result = pyqtSignal(str, object)

class StockFetchWorker(QRunnable):
    def __init__(self, symbol):
        super().__init__()
        self.symbol = symbol
        self.signals = WorkerSignals()
        self.signals.moveToThread(QApplication.instance().thread())  # 新增



    def run(self):
        # 调用同步的 get_stock_info 函数获取数据
        info = get_stock_info(self.symbol)
        if info is None:
            info = {"error": f"获取 {self.symbol} 数据错误"}
        try:
            self.signals.result.emit(self.symbol, info)
        except RuntimeError:
            pass  # 安全忽略已销毁对象的信号发送


# ===================== 定义股票状态枚举及颜色映射 =====================
class StockStatus(Enum):
    NORMAL = '正常'
    LIMIT_UP = '涨停'
    LIMIT_DOWN = '跌停'
    NEAR_LIMIT_UP = '临近涨停'
    NEAR_LIMIT_DOWN = '临近跌停'
    UNKNOWN = '未知状态'

# 状态颜色和字体粗细配置（后续可以考虑从配置文件中加载，实现动态定制）
STATUS_COLOR_MAP = {
    StockStatus.LIMIT_UP.value: {"color": "black", "font_weight": QFont.Bold},
    StockStatus.LIMIT_DOWN.value: {"color": "black", "font_weight": QFont.Bold},
    StockStatus.NEAR_LIMIT_UP.value: {"color": "orange", "font_weight": QFont.Bold},
    StockStatus.NEAR_LIMIT_DOWN.value: {"color": "orange", "font_weight": QFont.Bold},
    StockStatus.NORMAL.value: {"color": "black", "font_weight": QFont.Normal},
    StockStatus.UNKNOWN.value: {"color": "gray", "font_weight": QFont.Normal},
}

# ================== 自定义显示列对话框 ==================
class ColumnConfigDialog(QDialog):
    def __init__(self, current_config, parent=None):
        super().__init__(parent)
        self.setWindowTitle("自定义显示列")
        self.resize(300, 250)
        self.layout = QVBoxLayout(self)

        # 定义所有列名称与对应索引
        self.columns = [
            (0, "代码"),
            (1, "名称"),
            (2, "价格"),
            (3, "涨跌幅"),
            (4, "委托金额"),
            (5, "状态"),
            (6, "最高"),
            (7, "最低")
        ]
        self.checkboxes = {}
        # 如果没有配置，则默认全部显示
        default_config = [col[0] for col in self.columns]
        self.current_config = current_config if current_config is not None else default_config

        for index, name in self.columns:
            cb = QCheckBox(name)
            cb.setChecked(index in self.current_config)
            self.checkboxes[index] = cb
            self.layout.addWidget(cb)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("保存")
        cancel_btn = QPushButton("取消")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        self.layout.addLayout(btn_layout)

    def get_config(self):
        selected = [index for index, cb in self.checkboxes.items() if cb.isChecked()]
        return selected


# ================== 主界面类 ==================
class StockWindow(QMainWindow):
    CONFIG_FILE = "user_config.json"
    STOCK_FILE = "stocks.json"

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool.globalInstance()  # 使用全局线程池
        # 设置动态线程数（新增CPU核心数检测）
        cpu_count = max(os.cpu_count() or 4, 4)
        max_threads = min(cpu_count * 4, 20)  # 核心数*4，最大不超过20
        self.threadpool.setMaxThreadCount(max_threads)

        # 设置窗口
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setStyleSheet("background-color: white;")
        self.setAttribute(Qt.WA_TranslucentBackground)
        # 设置初始化窗口
        self.setWindowTitle("Eyes on wealth")
        self.setGeometry(100, 100, 600, 300)

        self.setMouseTracking(True)  # 开启主窗口的鼠标追踪

        self.old_pos = None
        self.previous_prices = {}  # 保存上一次的股票价格
        self.alert_status = {}  # 保存涨停、跌停状态
        self.stocks = {}  # 初始化股票代码映射：symbol -> 行号


        # 主容器和布局
        self.container = QWidget(self)
        self.setCentralWidget(self.container)
        if self.centralWidget():
            self.centralWidget().setMouseTracking(True)
        self.layout = QVBoxLayout(self.container)

        #================== 标题栏构成 ==================
        # 自定义标题栏
        self.title_bar = QWidget(self)
        self.title_layout = QHBoxLayout(self.title_bar)
        self.title_layout.setContentsMargins(0, 0, 0, 0)
        # 添加标题
        self.title_label = QLabel("Eyes on wealth 2.0", self)
        self.title_label.setStyleSheet("color: black; font-size: 18px; ")
        # 弹性间隔
        spacer = QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum)
        # 新增置顶按钮
        self.topmost_button = QPushButton("🔝", self)
        self.topmost_button.setFixedSize(30, 30)
        self.topmost_button.setCheckable(True)
        self.topmost_button.setChecked(True)
        self.topmost_button.clicked.connect(self.toggle_topmost)
        # 新增全部显示按钮
        self.toggle_mode_button = QPushButton("●", self)  # 默认半圆表示自定义显示
        self.toggle_mode_button.setFixedSize(30, 30)
        self.toggle_mode_button.clicked.connect(self.toggle_display_mode)
        # 添加最小化按钮
        self.minimize_button = QPushButton("-", self)
        self.minimize_button.setFixedSize(30, 30)
        self.minimize_button.clicked.connect(self.showMinimized)
        # 添加关闭按钮
        self.close_button = QPushButton("x", self)
        self.close_button.setFixedSize(30, 30)
        self.close_button.clicked.connect(self.close)
        # 组装标题栏（先标题，再弹性间隔，然后置顶按钮、缩小按钮、关闭按钮）
        self.title_layout.addWidget(self.title_label)
        self.title_layout.addItem(spacer)
        self.title_layout.addWidget(self.topmost_button)
        self.title_layout.addWidget(self.toggle_mode_button)
        self.title_layout.addWidget(self.minimize_button)
        self.title_layout.addWidget(self.close_button)
        # 将标题栏添加到主布局
        self.layout.addWidget(self.title_bar)

        #================== 主功能区域整体构成 ==================
        # 代码输入区域
        self.input = QLineEdit(self)
        self.input.setPlaceholderText("输入代码，多个代码用逗号分隔")
        self.input.returnPressed.connect(self.add_stocks)  # 新增回车事件绑定
        self.layout.addWidget(self.input)
        # 添加按钮区域
        self.update_button = QPushButton("添加", self)
        self.update_button.clicked.connect(self.add_stocks)
        self.layout.addWidget(self.update_button)
        # 在添加按钮下方增加时间显示标签（使用水平布局）
        self.time_layout = QHBoxLayout()
        self.current_time_label = QLabel("当前时间：")
        self.query_time_label = QLabel("查询时间：")
        self.diff_time_label = QLabel("误差时间：")
        for label in [self.current_time_label, self.query_time_label, self.diff_time_label]:
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            label.setMinimumWidth(10)
        # 将标签添加到布局中
        self.time_layout.addWidget(self.current_time_label)
        self.time_layout.addWidget(self.query_time_label)
        self.time_layout.addWidget(self.diff_time_label)
        # 添加一个弹性间隔，使布局更灵活
        self.time_layout.addItem(QSpacerItem(20, 10, QSizePolicy.Expanding, QSizePolicy.Minimum))

        # 允许布局缩小
        self.time_layout.setSizeConstraint(QLayout.SetNoConstraint)
        # 添加 time_layout 到主布局
        self.layout.addLayout(self.time_layout)

        #==================  表格构造 ==================
        # 修改此处，使用自定义可拖拽表格类实现拖拽排序功能
        self.stock_table = DraggableTableWidget(self)
        self.stock_table.register_order_callback(self.update_stocks_order_from_table)  # 直接传递方法引用
        self.stock_table.setColumnCount(9)
        headers = ["代码", "名称", "价格", "涨跌幅", "委托金额", "状态", "最高", "最低", "操作"]
        self.stock_table.setHorizontalHeaderLabels(headers)
        self.stock_table.setColumnWidth(0, 60)  # 代码
        self.stock_table.setColumnWidth(1, 70)  # 名称
        self.stock_table.setColumnWidth(2, 60)  # 价格
        self.stock_table.setColumnWidth(3, 65)  # 涨跌幅
        self.stock_table.setColumnWidth(4, 70)  # 封单金额
        self.stock_table.setColumnWidth(5, 45)  # 状态
        self.stock_table.setColumnWidth(6, 65)  # 最高涨幅
        self.stock_table.setColumnWidth(7, 65)  # 最低涨幅
        self.stock_table.setColumnWidth(8, 40)  # 操作
        header = self.stock_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        self.layout.addWidget(self.stock_table)

        self.dimmed_cells = {}  # 键：(股票代码, 列号)，值：True/False
        # 连接单元格点击信号，启用标记功能
        # self.stock_table.cellClicked.connect(self.toggle_cell_highlight)
        self._connections = []
        self.setup_connections()


        # 用于统计本次异步更新待返回结果数
        self.pending_results = 0
        # 用于记录所有股票中最新的查询时间
        self.max_dt = None

        # 定义stock_labels
        self.stock_labels = {}
        # 定义共享变量
        self.current_time = None
        # 初始化时立即获取当前时间
        self.update_current_time()
        # 初始化时立即更新一次价格
        self.update_prices()
        # 获取当前时间
        self.current_time_timer = QTimer(self)
        self.current_time_timer.timeout.connect(self.update_current_time)
        self.current_time_timer.start(1000)  # 每秒更新一次
        # 股票数据定时更新
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_prices)
        self.timer.start(1000)

        self._timers = []
        self.create_timers()

        # 整体框架
        self.settings = {
            "font_color": "white",
            "background_color": "white",
            "opacity": 1.0,
        }
        self.is_resizing = False  # 标记是否处于缩放操作状态
        self.old_pos = None  # 保存上一次鼠标位置
        self.resize_margin = 10   # 缩放触发区域边距
        self.min_width = 200      # 最小宽度
        self.min_height = 200     # 最小高度
        self.load_settings() # 加载设置
        self.load_window_geometry()  # 加载上次保存的窗口位置和大小
        self.load_stock_list() # 加载已保存的股票代码
        self.custom_mode_enabled = False # 默认采用全显示模式

    def create_timers(self):
        """安全创建定时器"""
        self.clear_timers()
        timer = QTimer(self)
        timer.timeout.connect(self.update_prices)
        timer.start(1000)
        self._timers.append(timer)

    def clear_timers(self):
        """清理所有定时器"""
        for t in self._timers:
            t.stop()
            t.deleteLater()
        self._timers.clear()

    def setup_connections(self):
        """集中管理信号槽连接"""
        self.disconnect_connections()
        conn = self.stock_table.cellClicked.connect(self.toggle_cell_highlight)
        self._connections.append(conn)

    def disconnect_connections(self):
        """断开所有信号槽"""
        for conn in self._connections:
            try:
                conn.disconnect()
            except:
                pass
        self._connections.clear()

    def is_in_resize_area(self, pos):
        return pos.x() >= self.width() - self.resize_margin and pos.y() >= self.height() - self.resize_margin

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.old_pos = event.globalPos()
            # 根据鼠标位置判断是否进入缩放状态
            if self.is_in_resize_area(event.pos()):
                self.is_resizing = True
                self.setCursor(Qt.SizeFDiagCursor)
            else:
                self.is_resizing = False

    def mouseMoveEvent(self, event):
        if self.is_resizing:
            self.setCursor(Qt.SizeFDiagCursor)  # 缩放状态下始终显示缩放光标
            if event.buttons() & Qt.LeftButton:
                delta = event.globalPos() - self.old_pos
                new_width = max(self.width() + delta.x(), self.min_width)
                new_height = max(self.height() + delta.y(), self.min_height)
                self.resize(new_width, new_height)
                self.old_pos = event.globalPos()
        else:
            # 拖动窗口的逻辑
            if event.buttons() & Qt.LeftButton and self.old_pos:
                delta = event.globalPos() - self.old_pos
                self.move(self.x() + delta.x(), self.y() + delta.y())
                self.old_pos = event.globalPos()
            else:
                # 更新鼠标光标样式
                if self.is_in_resize_area(event.pos()):
                    self.setCursor(Qt.SizeFDiagCursor)
                else:
                    self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_resizing = False
            self.old_pos = None
            self.setCursor(Qt.ArrowCursor)
            self.save_window_geometry()  # 保存窗口几何信息

    def update_current_time(self):
        self.current_time = datetime.now()  # 保存当前时间到共享变量
        self.current_time_label.setText("当前时间：" + self.current_time.strftime("%Y-%m-%d %H:%M:%S"))

    def toggle_display_mode(self):
        """切换列显示模式"""
        self.custom_mode_enabled = not self.custom_mode_enabled
        if self.custom_mode_enabled:
            # 恢复自定义显示模式
            self.apply_display_columns()
            self.toggle_mode_button.setText("○")
        else:
            # 切换到全部显示模式：显示所有列
            self.show_all_columns()
            self.toggle_mode_button.setText("●")

    def show_all_columns(self):
        """显示所有表格列"""
        total_columns = self.stock_table.columnCount()
        for col in range(total_columns):
            self.stock_table.showColumn(col)

    def apply_display_columns(self):
        """
        根据保存的设置（自定义列配置）动态隐藏或显示表格列，
        并确保【操作】这一列始终显示。
        """
        total_columns = self.stock_table.columnCount()
        # 从设置中获取用户配置，不存在时默认显示前8列（不含【操作】列）
        selected_columns = set(self.settings.get("display_columns", list(range(8))))
        # 强制确保【操作】列（假设索引8）显示
        selected_columns.add(8)
        for col in range(total_columns):
            if col in selected_columns:
                self.stock_table.showColumn(col)
            else:
                self.stock_table.hideColumn(col)

    def toggle_topmost(self):
        """
        切换窗口置顶状态：
          - 当按钮处于选中状态时，窗口保持置顶；
          - 当按钮取消选中时，取消窗口置顶。
        调用 self.show() 刷新窗口，使设置生效。
        """
        flags = self.windowFlags()
        if self.topmost_button.isChecked():
            # 置顶：添加 Qt.WindowStaysOnTopHint 标志
            if not (flags & Qt.WindowStaysOnTopHint):
                self.setWindowFlags(flags | Qt.WindowStaysOnTopHint)
        else:
            # 取消置顶：移除 Qt.WindowStaysOnTopHint 标志
            if flags & Qt.WindowStaysOnTopHint:
                self.setWindowFlags(flags & ~Qt.WindowStaysOnTopHint)
        self.show()  # 刷新窗口以应用新的窗口标志

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        # 设置菜单样式
        menu.setStyleSheet("""
                QMenu::item:selected { 
                    background-color: #007AFF; /* 悬停时的背景色 */
                    color: black; /* 悬停时的字体颜色 */
                }
            """)
        change_font_color = menu.addAction("更改字体颜色")
        change_bg_color = menu.addAction("更改背景颜色")
        change_opacity = menu.addAction("更改透明度")
        configure_columns = menu.addAction("自定义显示列")

        change_font_color.triggered.connect(self.change_font_color)
        change_bg_color.triggered.connect(self.change_bg_color)
        change_opacity.triggered.connect(self.change_opacity)
        configure_columns.triggered.connect(self.configure_display_columns)
        menu.exec_(event.globalPos())


    def configure_display_columns(self):
        """弹出对话框让用户选择要显示的列"""
        current_config = self.settings.get("display_columns", None)
        dialog = ColumnConfigDialog(current_config, self)
        if dialog.exec_() == QDialog.Accepted:
            selected_columns = dialog.get_config()
            self.settings["display_columns"] = selected_columns
            self.save_settings()

    def change_font_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.settings["font_color"] = color.name()
            self.save_settings()
            for label in self.stock_labels.values():
                label.setStyleSheet(f"color: {color.name()}; font-size: 18px;")

    def change_bg_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.settings["background_color"] = color.name()
            self.save_settings()
            self.setStyleSheet(f"background-color: {color.name()};")

    def change_opacity(self):
        current_opacity = round(self.windowOpacity() * 100)
        value, ok = QInputDialog.getInt(self, "设置透明度", "输入透明度 (0 - 100%):", current_opacity, 10, 100, 1)
        if ok:
            opacity = value / 100.0  # 转换为 0.0 - 1.0
            self.settings["opacity"] = opacity
            self.save_settings()
            self.setWindowOpacity(opacity)  # 应用透明度


    def add_stocks(self):
        """处理输入框中的股票代码并添加(切分用户输入的多个股票并传给add_stock_label)"""
        symbols = re.split('[,，]', self.input.text().strip())
        symbols = [s.strip() for s in symbols if s.strip()]
        for s in symbols:
            s = s.strip()
            if not s:
                continue
            # 判断输入是否为股票代码：如果全数字或者以“sh”、“sz”开头，则认为是代码
            if s.isdigit() or s.lower().startswith("sh") or s.lower().startswith("sz"):
                self.add_stock_label(s)
            else:
                # 否则视为证券中文名称，通过AKSHARE转换成股票代码
                code = convert_name_to_code(s)
                if code:
                    self.add_stock_label(code)
                else:
                    print(f"未能找到证券名称 {s} 对应的股票代码")
        self.input.clear()


    def add_stock_label(self, symbol):
        symbol = symbol.strip()
        if symbol and symbol not in self.stocks:
            # 在表格中新插入一行
            row_position = self.stock_table.rowCount()
            self.stock_table.insertRow(row_position)
            # 第一列填入股票代码
            self.stock_table.setItem(row_position, 0, QTableWidgetItem(symbol))
            # 其他列先填入“正在获取数据...”占位符
            for col in range(1, 8):
                self.stock_table.setItem(row_position, col, QTableWidgetItem("正在获取数据..."))
            # 第9列添加删除按钮
            delete_button = QPushButton("删除")
            delete_button.clicked.connect(lambda _, sym=symbol: self.remove_stock(sym))
            self.stock_table.setCellWidget(row_position, 8, delete_button)

            # 保存股票代码和对应的行号
            self.stocks[symbol] = row_position
            self.save_stock_list()
            # 添加完后立即更新数据
            self.update_prices()

    def remove_stock(self, symbol):
        if symbol in self.stocks:
            stock_count = len(self.stocks) - 1
            base_threads = max(os.cpu_count() or 4, 4)
            dynamic_threads = min(base_threads + (stock_count // 5) * 2, 20)
            self.threadpool.setMaxThreadCount(dynamic_threads)

            row = self.stocks[symbol]
            self.stock_table.removeRow(row)
            del self.stocks[symbol]
            self.save_stock_list()
            new_stocks = {}
            for r in range(self.stock_table.rowCount()):
                item = self.stock_table.item(r, 0)
                if item:
                    new_stocks[item.text()] = r
            self.stocks = new_stocks

    def update_prices(self):
        stock_count = len(self.stocks)
        base_threads = max(os.cpu_count() or 4, 4)
        # 动态计算规则：每5只股票增加2个线程，最大不超过20
        dynamic_threads = min(base_threads + (stock_count // 5) * 2, 20)
        self.threadpool.setMaxThreadCount(dynamic_threads)

        # 重置计数和最大查询时间
        self.pending_results = 0
        self.max_dt = None
        # 遍历当前所有股票代码（注意使用 list() 拷贝 keys 避免边遍历边修改）
        for symbol in list(self.stocks.keys()):
            worker = StockFetchWorker(symbol)
            worker.signals.result.connect(self.handle_stock_result)
            self.threadpool.start(worker)
            self.pending_results += 1


    def handle_stock_result(self, symbol, info):
        """
        槽函数：处理单个股票数据返回，并更新对应表格行的数据显示。
        """
        if symbol not in self.stocks:

            # 可能该股票已被删除
            self.pending_results -= 1
            return

        row = self.stocks[symbol]

        if info is not None:
            # 尝试解析查询时间，记录最新的查询时间
            query_time_str = info.get("query_time", "")
            if query_time_str:
                try:
                    dt = datetime.strptime(query_time_str, "%Y-%m-%d %H:%M:%S")
                    if self.max_dt is None or dt > self.max_dt:
                        self.max_dt = dt
                except Exception as e:
                    print(f"解析查询时间失败: {e}")

            # 格式化各项数据
            try:
                change = f"{info.get('change', 0.0):.2f}%"
                high = f"{info.get('high', 0.0):.2f}%"
                low = f"{info.get('low', 0.0):.2f}%"
                amount = ( f"{info.get('amount', 0.0) / 10000:.2f}万" if info.get('status') == '正常' and info.get('symbol', symbol) != 'sh'
                          else f"{info.get('amount', 0.0) / 100000000:.2f}亿" if info.get('status') == '涨停' or info.get('status') == '跌停'
                          else 0.00)
            except Exception as e:
                print(f"格式化数据失败: {e}")

            # 更新表格各单元格（可以在更新前加入数据比对以减少不必要的重绘）
            self.stock_table.setItem(row, 0, QTableWidgetItem(info.get('symbol', symbol)))
            self.apply_dim_state_to_cell(row, 0, symbol)
            self.stock_table.setItem(row, 1, QTableWidgetItem(info.get('name', '未知股票')))
            self.apply_dim_state_to_cell(row, 1, symbol)
            self.stock_table.setItem(row, 2, QTableWidgetItem(f"{info.get('price', 0.0):.2f}"))
            self.apply_dim_state_to_cell(row, 2, symbol)
            self.stock_table.setItem(row, 3, QTableWidgetItem(change))
            self.apply_dim_state_to_cell(row, 3, symbol)
            self.stock_table.setItem(row, 4, QTableWidgetItem(str(amount)))
            self.apply_dim_state_to_cell(row, 4, symbol)

            status = info['status']
            status_item = QTableWidgetItem("-" if info['symbol'] == 'sh' else status)
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            # 根据状态设置字体样式
            if status in STATUS_COLOR_MAP:
                config = STATUS_COLOR_MAP[status]
                font = QFont()
                font.setBold(True if config["font_weight"] == QFont.Bold else False)
                status_item.setFont(font)
                status_item.setForeground(QColor(config["color"]))
            else:
                status_item.setForeground(QColor("black"))
            self.stock_table.setItem(row, 5, status_item)
            self.apply_dim_state_to_cell(row, 5, symbol)

            self.stock_table.setItem(row, 6, QTableWidgetItem(high))
            self.apply_dim_state_to_cell(row, 6, symbol)
            self.stock_table.setItem(row, 7, QTableWidgetItem(low))
            self.apply_dim_state_to_cell(row, 7, symbol)
        else:
            # 数据获取失败，统一显示错误提示
            for col in range(8):
                self.stock_table.setItem(row, col, QTableWidgetItem("获取数据失败"))

        # 处理完一个任务后减少待返回结果数
        self.pending_results -= 1

        # 当所有任务都完成后，更新查询时间和误差时间显示
        if self.pending_results == 0:
            if self.max_dt:
                self.query_time_label.setText("查询时间：" + self.max_dt.strftime("%Y-%m-%d %H:%M:%S"))
                delta = self.current_time - self.max_dt
                error_seconds = int(delta.total_seconds())
                if error_seconds < 60:
                    error_str = f"{error_seconds}秒"
                else:
                    minutes = error_seconds // 60
                    seconds = error_seconds % 60
                    error_str = f"{minutes}分{seconds}秒"
                self.diff_time_label.setText("误差时间：" + error_str)
            else:
                self.query_time_label.setText("查询时间：暂无数据")
                self.diff_time_label.setText("误差时间：暂无数据")

    # ================== 新增：根据表格当前顺序更新底层股票代码存储顺序 ==================
    def update_stocks_order_from_table(self):
        new_stocks = {}
        current_order = []
        # 遍历表格行，根据第一列（股票代码）的顺序更新self.stocks
        for r in range(self.stock_table.rowCount()):
            item = self.stock_table.item(r, 0)
            if item:
                current_order.append(item.text())
                new_stocks[item.text()] = r
        self.stocks = new_stocks
        # 重刷整个表格，保证后续更新顺序与拖拽顺序一致
        self.refresh_table()
        self.save_stock_list()  # 正确保存到文件

    def refresh_table(self):
        """根据self.stocks的顺序重绘表格数据"""
        # 先清空表格，再重新添加所有股票标签，注意保留表头
        self.stock_table.setRowCount(0)
        temp_stocks = list(self.stocks.keys())
        self.stocks = {}
        for symbol in temp_stocks:
            self.add_stock_label(symbol)

    # ================== 设置相关 ==================
    def save_settings(self):
        """保存用户设置到文件"""
        with open(self.CONFIG_FILE, "w") as f:
            json.dump(self.settings, f)

    def load_settings(self):
        """加载用户设置"""
        if os.path.exists(self.CONFIG_FILE):
            with open(self.CONFIG_FILE, "r") as f:
                self.settings = json.load(f)
            # 应用加载的设置
            self.apply_settings()

    def apply_settings(self):
        """应用加载的设置"""
        self.setStyleSheet(f"background-color: {self.settings['background_color']};")
        self.setWindowOpacity(self.settings["opacity"])
        for label in self.stock_labels.values():
            label.setStyleSheet(f"color: {self.settings['font_color']}; font-size: 18px;")

    def load_window_geometry(self):
        # 若设置中存在窗口几何信息，则恢复窗口位置和大小
        if "window_geometry" in self.settings:
            geom = self.settings["window_geometry"]
            self.setGeometry(geom["x"], geom["y"], geom["width"], geom["height"])

    def save_window_geometry(self):
        geom = self.geometry()
        self.settings["window_geometry"] = {
            "x": geom.x(),
            "y": geom.y(),
            "width": geom.width(),
            "height": geom.height()
        }
        self.save_settings()  # 将 settings 保存到文件

    def save_stock_list(self):
        try:
            with open(self.STOCK_FILE, "w") as f:
                # 使用集合去重后存储
                json.dump(list({k: 1 for k in self.stocks.keys()}), f, separators=(',', ':'))  # 压缩存储
        except Exception as e:
            print(f"保存股票列表失败: {e}")

    def load_stock_list(self):
        """加载保存的股票代码并显示"""
        if os.path.exists(self.STOCK_FILE):
            with open(self.STOCK_FILE, "r") as f:
                saved_stocks = json.load(f)
                for symbol in saved_stocks:
                    self.add_stock_label(symbol)

    def toggle_cell_highlight(self, row, col):
        """
        单击单元格时切换“置灰”标记：
         - 点击一次，将单元格背景置为灰色（lightgray），表示重点标记（也可以理解为暂时不关注）。
         - 再次点击恢复默认背景（使用当前设置的背景色）。
        """
        # 获取该行第一列的股票代码作为标识
        symbol_item = self.stock_table.item(row, 0)
        if symbol_item is None:
            return
        symbol = symbol_item.text()
        key = (symbol, col)
        # 切换当前状态
        current_state = self.dimmed_cells.get(key, False)
        self.dimmed_cells[key] = not current_state

        # 根据状态设置背景色
        item = self.stock_table.item(row, col)
        if item:
            if self.dimmed_cells[key]:
                item.setBackground(QColor("lightgray"))
            else:
                bg_color = self.settings.get("background_color", "white")
                item.setBackground(QColor(bg_color))

    def apply_dim_state_to_cell(self, row, col, symbol):
        """
        辅助方法：在更新单元格内容后检查并应用置灰状态
        """
        key = (symbol, col)
        if self.dimmed_cells.get(key, False):
            item = self.stock_table.item(row, col)
            if item:
                item.setBackground(QColor("lightgray"))
        else:
            item = self.stock_table.item(row, col)
            if item:
                bg_color = self.settings.get("background_color", "white")
                item.setBackground(QColor(bg_color))

if __name__ == '__main__':
    import sys
    from multiprocessing import freeze_support
    freeze_support()
    if not os.path.exists("stock_codes.xlsx"):
        update_stock_codes_excel()
    app = QApplication(sys.argv)
    window = StockWindow()
    window.show()
    sys.exit(app.exec_())















