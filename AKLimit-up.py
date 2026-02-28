import akshare as ak
import datetime
import time
import pandas as pd

current_date = datetime.datetime.now().strftime('%Y%m%d')
# stock_codes = pd.read_excel("EyesOnWealth_stock_codes.xlsx")
# stock_codes['code'] = stock_今天codes['code'].astype(str)  # 确保代码列为字符串类型
def is_trading_hours():
    """判断当前是否交易时段"""
    now = datetime.datetime.now()
    current_time = now.time()
    return ((datetime.time(9, 25) <= current_time <= datetime.time(11, 30)) or
            (datetime.time(13, 0) <= current_time <= datetime.time(15, 5)))

while True:  # 新增无限循环
    if is_trading_hours():
        try:
            stock_zt_pool_em = ak.stock_zt_pool_em(date=current_date).sort_values('最后封板时间', ascending=False).iloc[:25].rename(
                columns={'最新价': '价格', '所属行业': '行业', '最后封板时间': '封板时间', '炸板次数': '炸板数'}
            ).assign(
                实际换手=lambda df: (df['成交额'] / df['流通市值'] * 100).round(1),
                换手=lambda df: (df['成交额'] / df['总市值'] * 100).round(1),
                封板资金=lambda df: (df['封板资金'] / 1e8).apply(lambda x: f"{x:.2f}亿"),
                流通市值=lambda df: (df['流通市值'] / 1e8).apply(lambda x: f"{x:.1f}亿")
            ).assign(
                换手率=lambda df: df.apply(
                    lambda row: f"{row['实际换手']:.2f}(-)%" if abs(
                        row['实际换手'] - row['换手']) <= 1 else f"{row['实际换手']:.2f}({row['换手']:.2f})%",
                    axis=1
                )
            ).assign(换手=lambda df: df['换手'].apply(lambda x: f"{x}%")
            )[['名称','价格','行业','换手','封板资金', '流通市值','封板时间','炸板数','连板数','换手率','代码']]
            print(f"\n{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} 数据更新：")
            print(stock_zt_pool_em.to_string())
        except Exception as e:
            print(f"发生错误: {str(e)}")
        time.sleep(5)
    else:
            # 非交易时段降低到每分钟检查一次
            print("当前是非交易时段，程序暂停...")
            time.sleep(60)