"""
自定义UI组件模块
"""
from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QDialog, QVBoxLayout, 
    QHBoxLayout, QCheckBox, QPushButton, QWidget, QAbstractItemView
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor, QPainter, QPen
from typing import List, Tuple, Optional, Callable
from weakref import WeakMethod


class DraggableTableWidget(QTableWidget):
    """可拖拽排序的表格组件"""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._setup_drag_drop()
        self.dropIndicatorRow = None
        self._callback_ref = None
    
    def _setup_drag_drop(self) -> None:
        """配置拖拽功能"""
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDragDropOverwriteMode(False)
    
    def dragMoveEvent(self, event) -> None:
        """拖拽移动事件处理"""
        super().dragMoveEvent(event)
        pos = event.pos()
        index = self.indexAt(pos)
        
        if index.isValid():
            visual_rect = self.visualRect(index)
            # 当鼠标在行中间下方时，落点在下一行
            self.dropIndicatorRow = (index.row() + 1 
                                   if pos.y() > visual_rect.center().y() 
                                   else index.row())
        else:
            # 允许拖放到最后一行之后
            self.dropIndicatorRow = self.rowCount()
        
        self.viewport().update()
    
    def dropEvent(self, event) -> None:
        """拖拽放下事件处理"""
        if event.source() == self:
            from_row = self.currentRow()
            pos = event.pos()
            
            # 计算目标行
            to_row = self._calculate_target_row(pos)
            
            # 插入新行
            self.insertRow(to_row)
            
            # 调整起始行（向上移动时需要+1）
            if to_row <= from_row:
                from_row += 1
            
            # 移动数据和控件
            self._move_row_data(from_row, to_row)
            
            # 删除原行
            if from_row < self.rowCount():
                self.removeRow(from_row)
            
            # 触发回调
            self._trigger_callback()
            
            # 清除指示器
            self.dropIndicatorRow = None
            self.viewport().update()
    
    def _calculate_target_row(self, pos) -> int:
        """计算目标行位置"""
        index = self.indexAt(pos)
        if index.isValid():
            visual_rect = self.visualRect(index)
            return (index.row() + 1 
                   if pos.y() > visual_rect.center().y() 
                   else index.row())
        else:
            return self.rowCount()
    
    def _move_row_data(self, from_row: int, to_row: int) -> None:
        """移动行数据和控件"""
        self.blockSignals(True)
        
        # 移动表格项
        items = [self.takeItem(from_row, col) for col in range(self.columnCount())]
        widgets = [self.cellWidget(from_row, col) for col in range(self.columnCount())]
        
        for col in range(self.columnCount()):
            self.setItem(to_row, col, items[col])
            if widgets[col]:
                self.setCellWidget(to_row, col, widgets[col])
        
        self.blockSignals(False)
    
    def _trigger_callback(self) -> None:
        """触发回调函数"""
        if self._callback_ref:
            callback = self._callback_ref()
            if callback:
                callback()
    
    def register_order_callback(self, callback: Callable) -> None:
        """注册行顺序变化回调"""
        self._callback_ref = WeakMethod(callback)
    
    def paintEvent(self, event) -> None:
        """绘制事件 - 绘制拖拽指示器"""
        super().paintEvent(event)
        
        if self.dropIndicatorRow is not None and self.dropIndicatorRow <= self.rowCount():
            current_row = self.currentRow()
            if current_row != self.dropIndicatorRow and current_row + 1 != self.dropIndicatorRow:
                self._draw_drop_indicator()
    
    def _draw_drop_indicator(self) -> None:
        """绘制红色虚线拖拽指示器"""
        from config import ColorConfig
        
        painter = QPainter(self.viewport())
        pen = QPen(Qt.red, 2, Qt.DashLine)
        painter.setPen(pen)
        
        # 计算Y坐标
        y = self._calculate_indicator_y()
        
        painter.drawLine(0, y, self.viewport().width(), y)
    
    def _calculate_indicator_y(self) -> int:
        """计算指示器的Y坐标"""
        if self.rowCount() == 0:
            return 0
        elif self.dropIndicatorRow == self.rowCount():
            last_row = self.rowCount() - 1
            return self.rowViewportPosition(last_row) + self.rowHeight(last_row)
        else:
            return self.rowViewportPosition(min(self.dropIndicatorRow, self.rowCount() - 1))


class ColumnConfigDialog(QDialog):
    """自定义显示列配置对话框"""
    
    COLUMNS: List[Tuple[int, str]] = [
        (0, "代码"),
        (1, "名称"),
        (2, "价格"),
        (3, "涨跌幅"),
        (4, "委托金额"),
        (5, "状态"),
        (6, "最高"),
        (7, "最低")
    ]
    
    def __init__(self, current_config: Optional[List[int]], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("自定义显示列")
        self.resize(300, 250)
        self.checkboxes = {}
        self.current_config = self._get_default_config(current_config)
        self._setup_ui()
    
    def _get_default_config(self, current_config: Optional[List[int]]) -> List[int]:
        """获取默认配置"""
        if current_config is not None:
            return current_config
        return [col[0] for col in self.COLUMNS]
    
    def _setup_ui(self) -> None:
        """设置界面"""
        layout = QVBoxLayout(self)
        
        # 添加复选框
        for index, name in self.COLUMNS:
            cb = QCheckBox(name)
            cb.setChecked(index in self.current_config)
            self.checkboxes[index] = cb
            layout.addWidget(cb)
        
        # 添加按钮
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("保存")
        cancel_btn = QPushButton("取消")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
    
    def get_config(self) -> List[int]:
        """获取用户选择的列配置"""
        return [index for index, cb in self.checkboxes.items() if cb.isChecked()]
