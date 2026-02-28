import akshare as ak
import datetime
import time
import random
import pandas as pd

current_date = datetime.datetime.now().strftime('%Y%m%d')
# stock_codes = pd.read_excel("EyesOnWealth_stock_codes.xlsx")
# stock_codes['code'] = stock_codes['code'].astype(str)  # 确保代码列为字符串类型
def is_trading_hours():
    """判断当前是否交易时段"""
    now = datetime.datetime.now()
    current_time = now.time()
    return ((datetime.time(9, 30) <= current_time <= datetime.time(11, 30)) or
            (datetime.time(13, 0) <= current_time <= datetime.time(15, 5)))


while True:  # 新增无限循环
    if is_trading_hours():
        try:
            stock_zt_pool_em = ak.stock_zh_a_spot_em().sort_values('涨速', ascending=False).iloc[:25]
            print(f"\n{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} 数据更新：")
            print(stock_zt_pool_em[['代码', '名称', '涨跌幅', '涨速', '换手率', '5分钟涨跌']].to_string())

        except Exception as e:
            print(f"发生错误: {str(e)}，5秒后重试...")  # 缩短错误等待时间
            time.sleep(5)  # 错误时短暂等待
            continue  # 跳过本次循环剩余代码

        # 保持15-20秒的随机间隔
        sleep_time = 300 + random.randint(0, 180)
        time.sleep(sleep_time)
    else:
            # 非交易时段降低到每分钟检查一次
            print("当前是非交易时段，程序暂停...")
            time.sleep(60)