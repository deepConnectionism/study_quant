import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import pingouin as pg
import requests
from datetime import datetime, timedelta

# 1. 配置 Linux 环境下的 matplotlib 经典英文无衬线字体，彻底避免 SimHei 缺失报错
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial', 'Helvetica', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False  # 正常显示负号
sns.set_theme(style="whitegrid")

def get_market_data(code, name, days=365):
    """
    通过公开的高稳定财经网关获取历史 K 线数据，内置浏览器 Header 伪装
    """
    prefix = 'sh' if code.startswith('60') or code.startswith('000300') else 'sz'
    full_code = f"{prefix}{code}"
    
    # 网易财经 CSV 数据网关
    url = f"https://quotes.money.163.com/service/chddata.html?code={1 if prefix=='sh' else 0}{code}&start=20250501&end=20260526&fields=TCLOSE"
    
    # 核心：伪装成标准 Chrome 浏览器，绕过反爬机制与服务器无响应断开（RemoteDisconnected）
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    print(f"Fetching historical data for {name} ({full_code})...")
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            raise ValueError(f"HTTP Error: {response.status_code}")
            
        # 解析 CSV 文本流
        lines = response.text.split('\r\n')
        parsed_data = []
        for line in lines[1:]:  # 略过首行表头
            fields = line.split(',')
            if len(fields) >= 4:
                parsed_data.append({'Date': fields[0], name: float(fields[3])})
                
        df = pd.DataFrame(parsed_data)
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.set_index('Date').sort_index()
        return df
    except Exception as e:
        # 冗余备用方案：东财数据网关
        print(f"Primary source failed for {name}, switching to backup engine...")
        secid = f"1.{code}" if prefix=='sh' else f"0.{code}"
        if code == "000300": secid = "1.000300"
        url = f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f53&klt=101&fqt=1&end=20260526&lmt={days}"
        res = requests.get(url, headers=headers, timeout=10).json()
        klines = res['data']['klines']
        parsed_data = []
        for kl in klines:
            fields = kl.split(',')
            parsed_data.append({'Date': fields[0], name: float(fields[1])})
        df = pd.DataFrame(parsed_data)
        df['Date'] = pd.to_datetime(df['Date'])
        return df.set_index('Date').sort_index()

# =====================================================================
# 主运行核心逻辑
# =====================================================================
if __name__ == "__main__":
    try:
        # 获取 顺丰(002352)、青啤(600600) 和 沪深300(000300)
        df_sf = get_market_data("002352", "SF")
        df_ts = get_market_data("600600", "TS")
        df_hs300 = get_market_data("000300", "HS300")

        # 数据矩阵按共同交易日行对齐（Inner Join）
        data = pd.concat([df_sf, df_ts, df_hs300], axis=1, join='inner').dropna()
        print(f"\n[Success] Data alignment complete! Total valid trading days: {len(data)}")

    except Exception as e:
        print(f"\n[Error] Pipeline failed: {e}")
        exit()

    # 2. 计算对数收益率 (Log Returns) 消除绝对价格干扰
    returns = np.log(data / data.shift(1)).dropna()

    # 3. 统计学指标计算
    # A. 原始皮尔逊相关系数（受大盘 Beta 噪声影响）
    pearson_corr = returns['SF'].corr(returns['TS'])

    # B. 偏相关系数（扣除沪深300指数波动后，两者的纯粹业务走势相关性）
    partial_res = pg.partial_corr(data=returns, x='SF', y='TS', covar='HS300')
    partial_corr = partial_res['r'].values[0]

    # 控制台格式化输出终端报表
    print("\n" + "="*55)
    print(f" Quantitative Analysis Result ({data.index.min().strftime('%Y-%m-%d')} to {data.index.max().strftime('%Y-%m-%d')})")
    print("-"*55)
    print(f" 1. Pearson Correlation (With Market Beta):    {pearson_corr:+.4f}")
    print(f" 2. Partial Correlation (Pure Business Trend): {partial_corr:+.4f}")
    print("="*55)

    # 4. 计算 60 个交易日（约一个季度）的动态滚动相关系数
    rolling_window = 60
    returns['Rolling_Corr'] = returns['SF'].rolling(window=rolling_window).corr(returns['TS'])

    # 5. 可视化渲染 (Matplotlib Multi-Subplots)
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # 子图一：基期归一化走势对比 (以第一天价格为100基准)
    normalized_data = (data / data.iloc[0]) * 100
    axes[0].plot(normalized_data.index, normalized_data['SF'], label='SF Holding (002352.SZ)', color='#A6192E', linewidth=2)
    axes[0].plot(normalized_data.index, normalized_data['TS'], label='Tsingtao Brewery (600600.SS)', color='#006A4E', linewidth=2)
    axes[0].plot(normalized_data.index, normalized_data['HS300'], label='CSI 300 Index (Market Benchmark)', color='gray', linestyle='--', alpha=0.6)
    
    axes[0].set_title('SF vs TS Price Comparison (Normalized to 100 Base)', fontsize=13, fontweight='bold')
    axes[0].set_ylabel('Normalized Scale')
    axes[0].set_xlabel('Date')
    axes[0].legend(loc='upper left')

    # 子图二：动态滚动相关系数曲线
    axes[1].plot(returns.index, returns['Rolling_Corr'], color='#4A90E2', linewidth=2, label=f'{rolling_window}-Day Rolling Correlation')
    axes[1].axhline(y=pearson_corr, color='r', linestyle=':', label=f'Annual Mean Pearson ({pearson_corr:.2f})')
    axes[1].axhline(y=0, color='black', linestyle='-', alpha=0.3)  # 零轴平衡线
    
    axes[1].set_title(f'SF vs TS {rolling_window}-Day Rolling Correlation Dynamic Evolution', fontsize=13, fontweight='bold')
    axes[1].set_ylabel(r'Correlation Coefficient ($\rho$)')
    axes[1].set_xlabel('Date')
    axes[1].set_ylim(-1.1, 1.1)
    axes[1].legend(loc='lower left')

    plt.tight_layout()
    plt.show()
