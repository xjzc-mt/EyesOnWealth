"""
股票列表管理模块 - 负责股票代码的保存和加载
"""
import json
import os
from typing import List, Dict, Optional
from config import AppConstants


class StockManager:
    """股票列表管理器"""
    
    def __init__(self, stock_file: str = None):
        """
        初始化股票管理器
        
        Args:
            stock_file: 股票列表文件路径
        """
        self.stock_file = stock_file or AppConstants.STOCK_FILE
        self.stocks: Dict[str, int] = {}  # symbol -> row mapping
    
    def add_stock(self, symbol: str, row: int) -> None:
        """
        添加股票
        
        Args:
            symbol: 股票代码
            row: 行号
        """
        self.stocks[symbol] = row
        self.save()
    
    def remove_stock(self, symbol: str) -> bool:
        """
        移除股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            是否成功移除
        """
        if symbol in self.stocks:
            del self.stocks[symbol]
            self.save()
            return True
        return False
    
    def update_row(self, symbol: str, row: int) -> None:
        """
        更新股票行号
        
        Args:
            symbol: 股票代码
            row: 新行号
        """
        if symbol in self.stocks:
            self.stocks[symbol] = row
    
    def reorder(self, new_order: List[str]) -> None:
        """
        重新排序股票列表
        
        Args:
            new_order: 新的股票顺序列表
        """
        new_stocks = {}
        for index, symbol in enumerate(new_order):
            new_stocks[symbol] = index
        self.stocks = new_stocks
        self.save()
    
    def get_stock_row(self, symbol: str) -> Optional[int]:
        """
        获取股票行号
        
        Args:
            symbol: 股票代码
            
        Returns:
            行号，不存在返回None
        """
        return self.stocks.get(symbol)
    
    def get_all_stocks(self) -> List[str]:
        """
        获取所有股票代码（按行号排序）
        
        Returns:
            股票代码列表
        """
        # 按行号排序
        sorted_stocks = sorted(self.stocks.items(), key=lambda x: x[1])
        return [symbol for symbol, _ in sorted_stocks]
    
    def contains(self, symbol: str) -> bool:
        """
        检查是否包含指定股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            是否包含
        """
        return symbol in self.stocks
    
    def count(self) -> int:
        """
        获取股票数量
        
        Returns:
            股票数量
        """
        return len(self.stocks)
    
    def clear(self) -> None:
        """清空股票列表"""
        self.stocks.clear()
        self.save()
    
    def save(self) -> bool:
        """
        保存股票列表到文件
        
        Returns:
            保存是否成功
        """
        try:
            # 使用集合去重后存储
            unique_stocks = list({k: 1 for k in self.stocks.keys()})
            with open(self.stock_file, "w", encoding='utf-8') as f:
                json.dump(unique_stocks, f, separators=(',', ':'))
            return True
        except Exception as e:
            print(f"保存股票列表失败: {e}")
            return False
    
    def load(self) -> bool:
        """
        从文件加载股票列表
        
        Returns:
            加载是否成功
        """
        if os.path.exists(self.stock_file):
            try:
                with open(self.stock_file, "r", encoding='utf-8') as f:
                    saved_stocks = json.load(f)
                    # 重新建立映射
                    self.stocks = {symbol: index for index, symbol in enumerate(saved_stocks)}
                return True
            except Exception as e:
                print(f"加载股票列表失败: {e}")
                self.stocks = {}
                return False
        return False
    
    def sync_with_table(self, table_widget) -> None:
        """
        根据表格同步股票列表
        
        Args:
            table_widget: 表格控件
        """
        new_stocks = {}
        for row in range(table_widget.rowCount()):
            item = table_widget.item(row, 0)
            if item:
                symbol = item.text()
                new_stocks[symbol] = row
        self.stocks = new_stocks
        self.save()
