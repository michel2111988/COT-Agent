import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

# ================= 配置区域 =================
# 确保文件名和你文件夹里的一致
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
# ===========================================

def plot_validation_chart():
    print("🚀 1. 正在读取本地 COT 数据...")
    try:
        df_cot = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {CSV_FILE}")
        return

    df_cot['Date'] = pd.to_datetime(df_cot['Date'])
    
    # 截取 2015 年至今的数据
    start_date = '2015-01-01'
    df_cot = df_cot[df_cot['Date'] >= start_date].copy()
    
    print(f"📈 2. 正在从 Yahoo Finance 下载 GC=F (黄金期货)...")
    
    try:
        # 强制下载 GC=F
        gold_data = yf.download('GC=F', start=start_date, progress=False)
        
        # --- 数据清洗与提取 (处理 yfinance 的多层索引坑) ---
        if not gold_data.empty:
            if isinstance(gold_data.columns, pd.MultiIndex):
                # 如果返回的是多层索引，尝试提取 Close
                try:
                    gold_price = gold_data['Close']['GC=F']
                except KeyError:
                    # 备用方案：取第一列 Close
                    gold_price = gold_data.xs('Close', axis=1, level=0).iloc[:, 0]
            else:
                gold_price = gold_data['Close']
            
            # 打印最新价格给 PM 检查
            latest_price = gold_price.iloc[-1]
            latest_date = gold_price.index[-1].date()
            print(f"✅ 下载成功！")
            print(f"💰 最新金价 ({latest_date}): ${latest_price:.2f}")
            
            # 如果下载到的价格太低 (比如变成了 ETF 价格)，发出警告
            if latest_price < 500:
                print("⚠️ 警告：下载的价格似乎不对 (小于500)，请检查代码是否被重定向到了 GLD。")
            
        else:
            print("❌ 错误：下载成功但数据为空 (可能是 Yahoo 接口暂时不稳定)。")
            return

    except Exception as e:
        print(f"❌ 下载出错: {e}")
        return
    
    # --- 开始画图 ---
    print("🎨 3. 正在生成图表...")
    
    # 设置画布：上图占 2/3，下图占 1/3
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True, gridspec_kw={'height_ratios': [2, 1]})
    plt.subplots_adjust(hspace=0.05) 

    # === 上图：黄金价格 (GC=F) ===
    ax1.plot(gold_price.index, gold_price, color='#FFD700', linewidth=2, label='Gold Futures (GC=F)')
    ax1.set_ylabel('Price ($)', fontsize=12, fontweight='bold')
    ax1.set_title(f'Gold Price vs. COT Positioning ({start_date} - Now)', fontsize=16, fontweight='bold')
    ax1.legend(loc='upper left', fontsize=12)
    ax1.grid(True, alpha=0.3)

    # === 下图：COT 双轨净持仓 ===
    # 1. 投机者 (蓝色实线 + 填充)
    ax2.plot(df_cot['Date'], df_cot['Net_NonCommercial'], color='blue', linewidth=1.5, label='Speculative Net (Smart Money)')
    
    # 绿色代表看多，红色代表看空
    ax2.fill_between(df_cot['Date'], df_cot['Net_NonCommercial'], 0, 
                     where=(df_cot['Net_NonCommercial'] >= 0), color='green', alpha=0.3)
    ax2.fill_between(df_cot['Date'], df_cot['Net_NonCommercial'], 0, 
                     where=(df_cot['Net_NonCommercial'] < 0), color='red', alpha=0.3)

    # 2. 商业商 (橙色虚线 - 对手盘)
    ax2.plot(df_cot['Date'], df_cot['Net_Commercial'], color='orange', linewidth=1.5, linestyle='--', label='Commercial Net (Hedgers)')

    # 0轴线
    ax2.axhline(0, color='black', linewidth=0.8, linestyle='-')
    
    ax2.set_ylabel('Net Positions', fontsize=12, fontweight='bold')
    ax2.legend(loc='upper left', fontsize=10)
    ax2.grid(True, alpha=0.3)

    print("✨ 图表已弹出！请检查价格是否正确。")
    plt.show()

if __name__ == "__main__":
    plot_validation_chart()