"""
工具函数模块 - 提供通用的辅助函数
"""
import os
import sys
from datetime import datetime
from typing import Optional
import pandas as pd
import akshare as ak

from config import AppConstants


def get_resource_path(relative_path: str) -> str:
    """
    获取持久化存储路径
    
    Args:
        relative_path: 相对路径
        
    Returns:
        绝对路径
    """
    if getattr(sys, 'frozen', False):  # 打包后模式
        base_path = os.path.join(os.path.dirname(sys.executable), AppConstants.DATA_DIR)
    else:  # 开发模式
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    # 确保目录存在
    os.makedirs(base_path, exist_ok=True)
    return os.path.join(base_path, relative_path)


def get_excel_file_path() -> str:
    """获取股票代码Excel文件路径"""
    return get_resource_path(AppConstants.STOCK_CODES_EXCEL)


def update_stock_codes_excel() -> bool:
    """
    更新股票代码Excel文件
    
    Returns:
        更新是否成功
    """
    excel_file = get_excel_file_path()
    
    try:
        # 检查文件是否可写
        if os.path.exists(excel_file) and not os.access(excel_file, os.W_OK):
            print("警告：股票代码文件不可写，尝试重新生成...")
            os.remove(excel_file)
        
        # 检查是否需要更新
        need_update = True
        if os.path.exists(excel_file):
            mtime = os.path.getmtime(excel_file)
            file_date = datetime.fromtimestamp(mtime).date()
            today = datetime.today().date()
            if file_date == today:
                print("今天的股票代码数据已更新，不再更新。")
                need_update = False
        
        # 执行更新
        if need_update:
            print("数据库股票代码数据同步中...")
            df = ak.stock_info_a_code_name()
            df.to_excel(excel_file, index=False)
            print("股票代码数据更新成功！")
        
        return True
        
    except Exception as e:
        print(f"更新股票代码数据失败：{e}")
        if isinstance(e, PermissionError):
            print(f"请检查文件权限：{excel_file}")
        return False


def convert_name_to_code(name: str) -> Optional[str]:
    """
    从Excel文件中查找证券名称对应的股票代码
    
    Args:
        name: 证券名称（支持模糊匹配）
        
    Returns:
        股票代码，未找到返回None
    """
    excel_file = get_excel_file_path()
    
    # 如果文件不存在，则先尝试更新
    if not os.path.exists(excel_file):
        update_stock_codes_excel()
    
    try:
        df = pd.read_excel(excel_file, dtype={'code': str})
        # 使用contains模糊匹配证券名称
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


def format_time_delta(seconds: int) -> str:
    """
    格式化时间差
    
    Args:
        seconds: 秒数
        
    Returns:
        格式化的时间字符串
    """
    if seconds < 60:
        return f"{seconds}秒"
    else:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{minutes}分{remaining_seconds}秒"


def calculate_thread_count(stock_count: int) -> int:
    """
    根据股票数量动态计算线程数
    
    Args:
        stock_count: 股票数量
        
    Returns:
        线程数
    """
    cpu_count = max(os.cpu_count() or AppConstants.BASE_THREAD_COUNT, AppConstants.BASE_THREAD_COUNT)
    base_threads = cpu_count
    # 动态计算规则：每5只股票增加2个线程，最大不超过MAX_THREAD_COUNT
    dynamic_threads = min(base_threads + (stock_count // AppConstants.THREADS_PER_STOCKS) * 2, 
                         AppConstants.MAX_THREAD_COUNT)
    return dynamic_threads
