"""
工作线程模块 - 处理异步任务
"""
from PyQt5.QtCore import QObject, pyqtSignal, QRunnable
from PyQt5.QtWidgets import QApplication
from typing import Any, Dict, Optional

from stock_api import get_stock_info


class WorkerSignals(QObject):
    """工作线程信号"""
    result = pyqtSignal(str, object)
    error = pyqtSignal(str, str)


class StockFetchWorker(QRunnable):
    """股票数据获取工作线程"""
    
    def __init__(self, symbol: str):
        """
        初始化工作线程
        
        Args:
            symbol: 股票代码
        """
        super().__init__()
        self.symbol = symbol
        self.signals = WorkerSignals()
        # 确保信号在主线程
        app = QApplication.instance()
        if app:
            self.signals.moveToThread(app.thread())
    
    def run(self) -> None:
        """执行任务"""
        try:
            # 调用同步的get_stock_info函数获取数据
            info = get_stock_info(self.symbol)
            
            if info is None:
                error_msg = f"获取 {self.symbol} 数据错误"
                self.signals.error.emit(self.symbol, error_msg)
            else:
                self.signals.result.emit(self.symbol, info)
                
        except RuntimeError:
            # 安全忽略已销毁对象的信号发送
            pass
        except Exception as e:
            error_msg = f"获取 {self.symbol} 数据异常: {str(e)}"
            self.signals.error.emit(self.symbol, error_msg)
