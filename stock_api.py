"""
股票数据API模块 - 处理股票数据获取
"""
import tushare as ts
from typing import Dict, Optional, Any


def get_stock_info(symbol: str) -> Optional[Dict[str, Any]]:
    """
    获取股票的实时信息
    
    Args:
        symbol: 股票代码
        
    Returns:
        股票信息字典，失败返回None
    """
    try:
        # 获取实时行情
        df = ts.get_realtime_quotes(symbol)
        if df is None or df.empty:
            print(f"获取股票 {symbol} 数据失败: 数据为空")
            return None
        
        # 提取数据
        raw_data = df.iloc[0]
        name = raw_data["name"]
        
        # 安全转换价格数据 - 处理空字符串
        try:
            price = float(raw_data["price"]) if raw_data["price"] and str(raw_data["price"]).strip() else 0.0
            pre_close = float(raw_data["pre_close"]) if raw_data["pre_close"] and str(raw_data["pre_close"]).strip() else 0.0
            high_price = float(raw_data["high"]) if raw_data["high"] and str(raw_data["high"]).strip() else 0.0
            low_price = float(raw_data["low"]) if raw_data["low"] and str(raw_data["low"]).strip() else 0.0
        except (ValueError, AttributeError):
            price = pre_close = high_price = low_price = 0.0
        
        # 计算涨跌幅
        change = ((price - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        high = ((high_price - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        low = ((low_price - pre_close) / pre_close) * 100 if pre_close != 0 else 0
        
        # 计算委托金额 - 处理空字符串情况
        try:
            b1_p = float(raw_data["b1_p"]) if raw_data["b1_p"] and raw_data["b1_p"].strip() else 0.0
            a1_p = float(raw_data["a1_p"]) if raw_data["a1_p"] and raw_data["a1_p"].strip() else 0.0
            b1_v = float(raw_data["b1_v"]) if raw_data["b1_v"] and raw_data["b1_v"].strip() else 0.0
            a1_v = float(raw_data["a1_v"]) if raw_data["a1_v"] and raw_data["a1_v"].strip() else 0.0
        except (ValueError, AttributeError):
            b1_p = a1_p = b1_v = a1_v = 0.0
        
        if b1_p > 0:
            amount = b1_v * 100 * b1_p
        elif a1_p > 0:
            amount = a1_v * 100 * a1_p
        else:
            amount = 0
        
        # 判断状态
        status = _determine_stock_status(change, raw_data)
        
        # 查询时间
        query_time = raw_data["date"] + ' ' + raw_data["time"]
        
        return {
            "symbol": symbol,
            "name": name,
            "price": price,
            "change": change,
            "amount": amount,
            "status": status,
            "high": high,
            "low": low,
            "query_time": query_time
        }
        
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


def _determine_stock_status(change: float, raw_data: Any) -> str:
    """
    判断股票状态
    
    Args:
        change: 涨跌幅
        raw_data: 原始数据
        
    Returns:
        状态字符串
    """
    if change >= 9 and not raw_data.get("a1_v", "0").strip():
        return "涨停"
    elif change <= -9 and not raw_data.get("b1_v", "0").strip():
        return "跌停"
    else:
        return "正常"


def format_stock_data(info: Dict[str, Any]) -> Dict[str, str]:
    """
    格式化股票数据用于显示
    
    Args:
        info: 股票信息字典
        
    Returns:
        格式化后的数据字典
    """
    try:
        change = f"{info.get('change', 0.0):.2f}%"
        high = f"{info.get('high', 0.0):.2f}%"
        low = f"{info.get('low', 0.0):.2f}%"
        
        status = info.get('status', '未知状态')
        symbol = info.get('symbol', '')
        
        # 根据状态格式化委托金额
        amount = _format_amount(info.get('amount', 0.0), status, symbol)
        
        return {
            'change': change,
            'high': high,
            'low': low,
            'amount': amount,
            'status': status
        }
        
    except Exception as e:
        print(f"格式化数据失败: {e}")
        return {
            'change': "0.00%",
            'high': "0.00%",
            'low': "0.00%",
            'amount': "0.00",
            'status': "未知状态"
        }


def _format_amount(amount: float, status: str, symbol: str) -> str:
    """
    格式化委托金额
    
    Args:
        amount: 金额
        status: 股票状态
        symbol: 股票代码
        
    Returns:
        格式化后的金额字符串
    """
    if status == '正常' and symbol != 'sh':
        return f"{amount / 10000:.2f}万"
    elif status in ['涨停', '跌停']:
        return f"{amount / 100000000:.2f}亿"
    else:
        return "0.00"
