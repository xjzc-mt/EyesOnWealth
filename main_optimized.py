"""
EyesOnWealth - 股票实时监控工具
优化后的主程序文件
"""
import os
import sys
from datetime import datetime
from typing import Optional, Dict, Any, List

from PyQt5.QtCore import Qt, QTimer, QThreadPool, QEvent
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QSpacerItem, QSizePolicy, 
    QHeaderView, QDialog, QMenu, QColorDialog, QInputDialog, 
    QAbstractItemView, QLayout, QTableWidgetItem
)
from PyQt5.QtGui import QFont, QColor

# 导入自定义模块
from config import AppConstants, ColorConfig, StockStatus
from utils import (
    get_resource_path, update_stock_codes_excel, convert_name_to_code,
    format_time_delta, calculate_thread_count
)
from stock_api import get_stock_info, format_stock_data
from widgets import DraggableTableWidget, ColumnConfigDialog
from settings_manager import SettingsManager
from stock_manager import StockManager
from workers import StockFetchWorker, WorkerSignals


class StockWindow(QMainWindow):
    """主窗口类"""
    
    # 表格列定义
    TABLE_HEADERS = ["代码", "名称", "价格", "涨跌幅", "委托金额", "状态", "最高", "最低", "操作"]
    
    def __init__(self):
        super().__init__()
        self._init_managers()
        self._init_thread_pool()
        self._init_window()
        self._init_ui()
        self._init_timers()
        self._load_saved_data()
    
    def _init_managers(self) -> None:
        """初始化管理器"""
        self.settings_manager = SettingsManager()
        self.stock_manager = StockManager()
        self.settings = self.settings_manager.load()
    
    def _init_thread_pool(self) -> None:
        """初始化线程池"""
        self.threadpool = QThreadPool.globalInstance()
        cpu_count = max(os.cpu_count() or AppConstants.BASE_THREAD_COUNT, AppConstants.BASE_THREAD_COUNT)
        max_threads = min(cpu_count * 4, AppConstants.MAX_THREAD_COUNT)
        self.threadpool.setMaxThreadCount(max_threads)
    
    def _init_window(self) -> None:
        """初始化窗口属性"""
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(f"background-color: {self.settings.get('background_color', ColorConfig.DEFAULT_BACKGROUND_COLOR)};")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Eyes on wealth")
        self.setGeometry(
            AppConstants.DEFAULT_WINDOW_X,
            AppConstants.DEFAULT_WINDOW_Y,
            AppConstants.DEFAULT_WINDOW_WIDTH,
            AppConstants.DEFAULT_WINDOW_HEIGHT
        )
        
        # 鼠标追踪
        self.setMouseTracking(True)
        self.old_pos = None
        self.is_resizing = False
        
        # 数据存储
        self.previous_prices: Dict[str, float] = {}
        self.alert_status: Dict[str, str] = {}
        self.pending_results = 0
        self.max_dt: Optional[datetime] = None
        self.current_time: Optional[datetime] = None
        self.dimmed_cells: Dict[tuple, bool] = {}
        self.stock_labels: Dict[str, QLabel] = {}
        
        # 模式标志
        self.custom_mode_enabled = False
        
        # 信号连接
        self._connections = []
    
    def _init_ui(self) -> None:
        """初始化用户界面"""
        self.container = QWidget(self)
        self.setCentralWidget(self.container)
        if self.centralWidget():
            self.centralWidget().setMouseTracking(True)
        
        self.layout = QVBoxLayout(self.container)
        
        self._create_title_bar()
        self._create_input_area()
        self._create_time_display()
        self._create_stock_table()
        self._setup_connections()
    
    def _create_title_bar(self) -> None:
        """创建标题栏"""
        self.title_bar = QWidget(self)
        self.title_layout = QHBoxLayout(self.title_bar)
        self.title_layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        self.title_label = QLabel("Eyes on wealth 2.0", self)
        self.title_label.setStyleSheet(f"color: black; font-size: {AppConstants.TITLE_FONT_SIZE}px;")
        
        # 弹性间隔
        spacer = QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum)
        
        # 按钮
        self.topmost_button = QPushButton("🔝", self)
        self.topmost_button.setFixedSize(30, 30)
        self.topmost_button.setCheckable(True)
        self.topmost_button.setChecked(True)
        self.topmost_button.clicked.connect(self.toggle_topmost)
        
        self.toggle_mode_button = QPushButton("●", self)
        self.toggle_mode_button.setFixedSize(30, 30)
        self.toggle_mode_button.clicked.connect(self.toggle_display_mode)
        
        self.minimize_button = QPushButton("-", self)
        self.minimize_button.setFixedSize(30, 30)
        self.minimize_button.clicked.connect(self.showMinimized)
        
        self.close_button = QPushButton("x", self)
        self.close_button.setFixedSize(30, 30)
        self.close_button.clicked.connect(self.close)
        
        # 布局
        self.title_layout.addWidget(self.title_label)
        self.title_layout.addItem(spacer)
        self.title_layout.addWidget(self.topmost_button)
        self.title_layout.addWidget(self.toggle_mode_button)
        self.title_layout.addWidget(self.minimize_button)
        self.title_layout.addWidget(self.close_button)
        
        self.layout.addWidget(self.title_bar)
    
    def _create_input_area(self) -> None:
        """创建输入区域"""
        self.input = QLineEdit(self)
        self.input.setPlaceholderText("输入代码，多个代码用逗号分隔")
        self.input.returnPressed.connect(self.add_stocks)
        self.layout.addWidget(self.input)
        
        self.update_button = QPushButton("添加", self)
        self.update_button.clicked.connect(self.add_stocks)
        self.layout.addWidget(self.update_button)
    
    def _create_time_display(self) -> None:
        """创建时间显示区域"""
        self.time_layout = QHBoxLayout()
        
        self.current_time_label = QLabel("当前时间：")
        self.query_time_label = QLabel("查询时间：")
        self.diff_time_label = QLabel("误差时间：")
        
        for label in [self.current_time_label, self.query_time_label, self.diff_time_label]:
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            label.setMinimumWidth(10)
        
        self.time_layout.addWidget(self.current_time_label)
        self.time_layout.addWidget(self.query_time_label)
        self.time_layout.addWidget(self.diff_time_label)
        self.time_layout.addItem(QSpacerItem(20, 10, QSizePolicy.Expanding, QSizePolicy.Minimum))
        self.time_layout.setSizeConstraint(QLayout.SetNoConstraint)
        
        self.layout.addLayout(self.time_layout)
    
    def _create_stock_table(self) -> None:
        """创建股票表格"""
        self.stock_table = DraggableTableWidget(self)
        self.stock_table.register_order_callback(self.on_table_order_changed)
        
        self.stock_table.setColumnCount(len(self.TABLE_HEADERS))
        self.stock_table.setHorizontalHeaderLabels(self.TABLE_HEADERS)
        
        # 设置列宽
        for col, width in AppConstants.COLUMN_WIDTHS.items():
            self.stock_table.setColumnWidth(col, width)
        
        header = self.stock_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        
        self.layout.addWidget(self.stock_table)
    
    def _init_timers(self) -> None:
        """初始化定时器"""
        self._timers: List[QTimer] = []
        
        # 当前时间更新定时器
        self.current_time_timer = QTimer(self)
        self.current_time_timer.timeout.connect(self.update_current_time)
        self.current_time_timer.start(AppConstants.TIME_UPDATE_INTERVAL_MS)
        
        # 股票数据更新定时器
        self.stock_update_timer = QTimer(self)
        self.stock_update_timer.timeout.connect(self.update_prices)
        self.stock_update_timer.start(AppConstants.UPDATE_INTERVAL_MS)
        
        self._timers.extend([self.current_time_timer, self.stock_update_timer])
    
    def _setup_connections(self) -> None:
        """设置信号连接"""
        self.disconnect_connections()
        conn = self.stock_table.cellClicked.connect(self.toggle_cell_highlight)
        self._connections.append(conn)
    
    def _load_saved_data(self) -> None:
        """加载保存的数据"""
        # 加载窗口几何信息
        geom = self.settings_manager.get_window_geometry()
        if geom:
            self.setGeometry(geom["x"], geom["y"], geom["width"], geom["height"])
        
        # 应用设置
        self.apply_settings()
        
        # 加载股票列表
        self.stock_manager.load()
        for symbol in self.stock_manager.get_all_stocks():
            self.add_stock_to_table(symbol, skip_check=True)
        
        # 初始化时立即更新
        self.update_current_time()
        self.update_prices()
    
    # ==================== 窗口事件处理 ====================
    
    def mousePressEvent(self, event) -> None:
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self.old_pos = event.globalPos()
            if self._is_in_resize_area(event.pos()):
                self.is_resizing = True
                self.setCursor(Qt.SizeFDiagCursor)
            else:
                self.is_resizing = False
    
    def mouseMoveEvent(self, event) -> None:
        """鼠标移动事件"""
        if self.is_resizing:
            self.setCursor(Qt.SizeFDiagCursor)
            if event.buttons() & Qt.LeftButton:
                delta = event.globalPos() - self.old_pos
                new_width = max(self.width() + delta.x(), AppConstants.MIN_WINDOW_WIDTH)
                new_height = max(self.height() + delta.y(), AppConstants.MIN_WINDOW_HEIGHT)
                self.resize(new_width, new_height)
                self.old_pos = event.globalPos()
        else:
            if event.buttons() & Qt.LeftButton and self.old_pos:
                delta = event.globalPos() - self.old_pos
                self.move(self.x() + delta.x(), self.y() + delta.y())
                self.old_pos = event.globalPos()
            else:
                if self._is_in_resize_area(event.pos()):
                    self.setCursor(Qt.SizeFDiagCursor)
                else:
                    self.setCursor(Qt.ArrowCursor)
    
    def mouseReleaseEvent(self, event) -> None:
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.is_resizing = False
            self.old_pos = None
            self.setCursor(Qt.ArrowCursor)
            self._save_window_geometry()
    
    def _is_in_resize_area(self, pos) -> bool:
        """检查是否在缩放区域"""
        return (pos.x() >= self.width() - AppConstants.RESIZE_MARGIN and 
                pos.y() >= self.height() - AppConstants.RESIZE_MARGIN)
    
    def _save_window_geometry(self) -> None:
        """保存窗口几何信息"""
        geom = self.geometry()
        self.settings_manager.save_window_geometry(
            geom.x(), geom.y(), geom.width(), geom.height()
        )
    
    def contextMenuEvent(self, event) -> None:
        """右键菜单事件"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu::item:selected { 
                background-color: #007AFF;
                color: black;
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
    
    # ==================== 功能方法 ====================
    
    def update_current_time(self) -> None:
        """更新当前时间显示"""
        self.current_time = datetime.now()
        self.current_time_label.setText(
            "当前时间：" + self.current_time.strftime("%Y-%m-%d %H:%M:%S")
        )
    
    def add_stocks(self) -> None:
        """添加股票"""
        import re
        symbols = re.split('[,，]', self.input.text().strip())
        symbols = [s.strip() for s in symbols if s.strip()]
        
        for symbol in symbols:
            if not symbol:
                continue
            
            # 判断是代码还是名称
            if symbol.isdigit() or symbol.lower().startswith(("sh", "sz")):
                self.add_stock_to_table(symbol)
            else:
                code = convert_name_to_code(symbol)
                if code:
                    self.add_stock_to_table(code)
                else:
                    print(f"未能找到证券名称 {symbol} 对应的股票代码")
        
        self.input.clear()
    
    def add_stock_to_table(self, symbol: str, skip_check: bool = False) -> None:
        """
        添加股票到表格
        
        Args:
            symbol: 股票代码
            skip_check: 是否跳过重复检查（用于加载已保存的股票）
        """
        symbol = symbol.strip()
        if not symbol:
            return
        
        # 如果不是跳过检查，且股票已存在，则返回
        if not skip_check and self.stock_manager.contains(symbol):
            return
        
        row_position = self.stock_table.rowCount()
        self.stock_table.insertRow(row_position)
        
        # 填充数据
        self.stock_table.setItem(row_position, 0, QTableWidgetItem(symbol))
        
        for col in range(1, 8):
            self.stock_table.setItem(row_position, col, QTableWidgetItem("正在获取数据..."))
        
        # 添加删除按钮
        delete_button = QPushButton("删除")
        delete_button.clicked.connect(lambda _, sym=symbol: self.remove_stock(sym))
        self.stock_table.setCellWidget(row_position, 8, delete_button)
        
        # 保存到管理器
        self.stock_manager.add_stock(symbol, row_position)
        
        # 立即更新数据
        self.update_prices()
    
    def remove_stock(self, symbol: str) -> None:
        """
        移除股票
        
        Args:
            symbol: 股票代码
        """
        if not self.stock_manager.contains(symbol):
            return
        
        # 更新线程数
        stock_count = self.stock_manager.count() - 1
        self.threadpool.setMaxThreadCount(calculate_thread_count(stock_count))
        
        # 从表格移除
        row = self.stock_manager.get_stock_row(symbol)
        if row is not None:
            self.stock_table.removeRow(row)
        
        # 从管理器移除
        self.stock_manager.remove_stock(symbol)
        
        # 同步表格行号
        self.stock_manager.sync_with_table(self.stock_table)
    
    def update_prices(self) -> None:
        """更新所有股票价格"""
        stock_count = self.stock_manager.count()
        self.threadpool.setMaxThreadCount(calculate_thread_count(stock_count))
        
        # 重置计数
        self.pending_results = 0
        self.max_dt = None
        
        # 启动工作线程
        for symbol in self.stock_manager.get_all_stocks():
            worker = StockFetchWorker(symbol)
            worker.signals.result.connect(self.handle_stock_result)
            worker.signals.error.connect(self.handle_stock_error)
            self.threadpool.start(worker)
            self.pending_results += 1
    
    def handle_stock_result(self, symbol: str, info: Dict[str, Any]) -> None:
        """
        处理股票数据结果
        
        Args:
            symbol: 股票代码
            info: 股票信息
        """
        if not self.stock_manager.contains(symbol):
            self.pending_results -= 1
            return
        
        row = self.stock_manager.get_stock_row(symbol)
        if row is None:
            self.pending_results -= 1
            return
        
        # 更新查询时间
        self._update_query_time(info)
        
        # 更新表格
        self._update_table_row(row, symbol, info)
        
        # 完成计数
        self.pending_results -= 1
        
        # 所有任务完成后更新时间显示
        if self.pending_results == 0:
            self._update_time_display()
    
    def handle_stock_error(self, symbol: str, error_msg: str) -> None:
        """
        处理股票数据错误
        
        Args:
            symbol: 股票代码
            error_msg: 错误信息
        """
        print(f"{symbol}: {error_msg}")
        self.pending_results -= 1
    
    def _update_query_time(self, info: Dict[str, Any]) -> None:
        """更新查询时间"""
        query_time_str = info.get("query_time", "")
        if query_time_str:
            try:
                dt = datetime.strptime(query_time_str, "%Y-%m-%d %H:%M:%S")
                if self.max_dt is None or dt > self.max_dt:
                    self.max_dt = dt
            except Exception as e:
                print(f"解析查询时间失败: {e}")
    
    def _update_table_row(self, row: int, symbol: str, info: Dict[str, Any]) -> None:
        """更新表格行数据"""
        # 格式化数据
        formatted_data = format_stock_data(info)
        
        # 更新单元格
        self._set_table_item(row, 0, info.get('symbol', symbol), symbol)
        self._set_table_item(row, 1, info.get('name', '未知股票'), symbol)
        self._set_table_item(row, 2, f"{info.get('price', 0.0):.2f}", symbol)
        self._set_table_item(row, 3, formatted_data['change'], symbol)
        self._set_table_item(row, 4, formatted_data['amount'], symbol)
        
        # 状态列
        status = formatted_data['status']
        status_item = QTableWidgetItem("-" if info.get('symbol') == 'sh' else status)
        status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self._apply_status_style(status_item, status)
        self.stock_table.setItem(row, 5, status_item)
        self._apply_dim_state(row, 5, symbol)
        
        # 最高最低
        self._set_table_item(row, 6, formatted_data['high'], symbol)
        self._set_table_item(row, 7, formatted_data['low'], symbol)
    
    def _set_table_item(self, row: int, col: int, text: str, symbol: str) -> None:
        """设置表格项"""
        self.stock_table.setItem(row, col, QTableWidgetItem(text))
        self._apply_dim_state(row, col, symbol)
    
    def _apply_status_style(self, item: QTableWidgetItem, status: str) -> None:
        """应用状态样式"""
        if status in ColorConfig.STATUS_COLOR_MAP:
            config = ColorConfig.STATUS_COLOR_MAP[status]
            font = QFont()
            font.setBold(config["font_weight"] == "bold")
            item.setFont(font)
            item.setForeground(QColor(config["color"]))
        else:
            item.setForeground(QColor("black"))
    
    def _apply_dim_state(self, row: int, col: int, symbol: str) -> None:
        """应用置灰状态"""
        key = (symbol, col)
        item = self.stock_table.item(row, col)
        
        if item:
            if self.dimmed_cells.get(key, False):
                item.setBackground(QColor(ColorConfig.DIMMED_CELL_COLOR))
            else:
                bg_color = self.settings.get("background_color", ColorConfig.DEFAULT_BACKGROUND_COLOR)
                item.setBackground(QColor(bg_color))
    
    def _update_time_display(self) -> None:
        """更新时间显示"""
        if self.max_dt:
            self.query_time_label.setText(
                "查询时间：" + self.max_dt.strftime("%Y-%m-%d %H:%M:%S")
            )
            
            if self.current_time:
                delta = self.current_time - self.max_dt
                error_seconds = int(delta.total_seconds())
                error_str = format_time_delta(error_seconds)
                self.diff_time_label.setText("误差时间：" + error_str)
        else:
            self.query_time_label.setText("查询时间：暂无数据")
            self.diff_time_label.setText("误差时间：暂无数据")
    
    def on_table_order_changed(self) -> None:
        """表格顺序改变回调"""
        self.stock_manager.sync_with_table(self.stock_table)
        self.refresh_table()
    
    def refresh_table(self) -> None:
        """刷新表格"""
        self.stock_table.setRowCount(0)
        temp_stocks = self.stock_manager.get_all_stocks()
        self.stock_manager.clear()
        
        for symbol in temp_stocks:
            self.add_stock_to_table(symbol)
    
    # ==================== 设置相关 ====================
    
    def toggle_topmost(self) -> None:
        """切换窗口置顶状态"""
        flags = self.windowFlags()
        if self.topmost_button.isChecked():
            if not (flags & Qt.WindowStaysOnTopHint):
                self.setWindowFlags(flags | Qt.WindowStaysOnTopHint)
        else:
            if flags & Qt.WindowStaysOnTopHint:
                self.setWindowFlags(flags & ~Qt.WindowStaysOnTopHint)
        self.show()
    
    def toggle_display_mode(self) -> None:
        """切换列显示模式"""
        self.custom_mode_enabled = not self.custom_mode_enabled
        
        if self.custom_mode_enabled:
            self.apply_display_columns()
            self.toggle_mode_button.setText("○")
        else:
            self.show_all_columns()
            self.toggle_mode_button.setText("●")
    
    def show_all_columns(self) -> None:
        """显示所有列"""
        total_columns = self.stock_table.columnCount()
        for col in range(total_columns):
            self.stock_table.showColumn(col)
    
    def apply_display_columns(self) -> None:
        """应用列显示配置"""
        total_columns = self.stock_table.columnCount()
        selected_columns = set(self.settings.get("display_columns", list(range(8))))
        selected_columns.add(8)  # 强制显示操作列
        
        for col in range(total_columns):
            if col in selected_columns:
                self.stock_table.showColumn(col)
            else:
                self.stock_table.hideColumn(col)
    
    def configure_display_columns(self) -> None:
        """配置显示列"""
        current_config = self.settings.get("display_columns", None)
        dialog = ColumnConfigDialog(current_config, self)
        
        if dialog.exec_() == QDialog.Accepted:
            selected_columns = dialog.get_config()
            self.settings["display_columns"] = selected_columns
            self.settings_manager.save()
    
    def change_font_color(self) -> None:
        """更改字体颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.settings["font_color"] = color.name()
            self.settings_manager.save()
            self.apply_settings()
    
    def change_bg_color(self) -> None:
        """更改背景颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.settings["background_color"] = color.name()
            self.settings_manager.save()
            self.apply_settings()
    
    def change_opacity(self) -> None:
        """更改透明度"""
        current_opacity = round(self.windowOpacity() * 100)
        value, ok = QInputDialog.getInt(
            self, "设置透明度", "输入透明度 (0 - 100%):",
            current_opacity, 10, 100, 1
        )
        
        if ok:
            opacity = value / 100.0
            self.settings["opacity"] = opacity
            self.settings_manager.save()
            self.setWindowOpacity(opacity)
    
    def apply_settings(self) -> None:
        """应用设置"""
        bg_color = self.settings.get("background_color", ColorConfig.DEFAULT_BACKGROUND_COLOR)
        font_color = self.settings.get("font_color", ColorConfig.DEFAULT_FONT_COLOR)
        opacity = self.settings.get("opacity", AppConstants.DEFAULT_OPACITY)
        
        self.setStyleSheet(f"background-color: {bg_color};")
        self.setWindowOpacity(opacity)
        
        for label in self.stock_labels.values():
            label.setStyleSheet(f"color: {font_color}; font-size: {AppConstants.DEFAULT_FONT_SIZE}px;")
    
    def toggle_cell_highlight(self, row: int, col: int) -> None:
        """切换单元格高亮"""
        symbol_item = self.stock_table.item(row, 0)
        if symbol_item is None:
            return
        
        symbol = symbol_item.text()
        key = (symbol, col)
        
        current_state = self.dimmed_cells.get(key, False)
        self.dimmed_cells[key] = not current_state
        
        item = self.stock_table.item(row, col)
        if item:
            if self.dimmed_cells[key]:
                item.setBackground(QColor(ColorConfig.DIMMED_CELL_COLOR))
            else:
                bg_color = self.settings.get("background_color", ColorConfig.DEFAULT_BACKGROUND_COLOR)
                item.setBackground(QColor(bg_color))
    
    def disconnect_connections(self) -> None:
        """断开所有信号连接"""
        for conn in self._connections:
            try:
                conn.disconnect()
            except:
                pass
        self._connections.clear()
    
    def closeEvent(self, event) -> None:
        """关闭事件"""
        self.disconnect_connections()
        
        # 停止所有定时器
        for timer in self._timers:
            timer.stop()
            timer.deleteLater()
        
        super().closeEvent(event)


def main():
    """主函数"""
    from multiprocessing import freeze_support
    freeze_support()
    
    # 更新股票代码数据
    excel_file = get_resource_path(AppConstants.STOCK_CODES_EXCEL)
    if not os.path.exists(excel_file):
        update_stock_codes_excel()
    
    # 创建应用程序
    app = QApplication(sys.argv)
    window = StockWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
