import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================= 配置 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
ROLLING_WINDOW = 156 # 3年 Z-Score
# =======================================

def plot_macro_dashboard():
    print("🚀 1. 读取 COT 数据...")
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {CSV_FILE}")
        return

    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')

    # --- 计算 COT 衍生指标 ---
    df['Mean_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).mean()
    df['Std_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).std()
    df['Z_Score'] = (df['Net_NonCommercial'] - df['Mean_3Y']) / df['Std_3Y']
    df['LS_Ratio'] = df['NonComm_Long'] / (df['NonComm_Short'] + 1)

    start_date = '2015-01-01'
    plot_df = df[df['Date'] >= start_date].copy()

    print("📈 2. 下载宏观数据 (GLD + 10Y Yield)...")
    # 同时下载 黄金ETF 和 10年期美债收益率
    tickers = ['GLD', '^TNX'] 
    try:
        market_data = yf.download(tickers, start=start_date, progress=False)['Close']
        
        # 提取数据
        gold_price = market_data['GLD'] * 10 # 还原现货价格
        us10y = market_data['^TNX']          # 美债收益率
        
        # 计算 200日均线 (牛熊分界线)
        gold_ma200 = gold_price.rolling(window=200).mean()
        
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return

    # ==============================================
    # 🔥🔥🔥 宏观仪表盘 布局 🔥🔥🔥
    # ==============================================
    print("🎨 3. 生成宏观增强图表...")

    fig = make_subplots(
        rows=5, cols=1, 
        shared_xaxes=True, 
        vertical_spacing=0.02,
        row_heights=[0.35, 0.15, 0.20, 0.15, 0.15], 
        # 关键：给第一行开启“双Y轴” (secondary_y=True)
        specs=[[{"secondary_y": True}], [{}], [{}], [{}], [{}]],
        subplot_titles=(
            "<b>1. Macro View: Gold vs Yields & Trend</b>", 
            "<b>2. Market Fuel (Open Interest)</b>", 
            "<b>3. Smart Money Positioning</b>", 
            "<b>4. Crowdedness (L/S Ratio)</b>",
            "<b>5. Extremes (Z-Score)</b>"
        )
    )

    # --- Row 1: 宏观主战场 ---
    
    # A. 金价 (左轴)
    fig.add_trace(go.Scatter(
        x=gold_price.index, y=gold_price, 
        name="Gold Price", 
        line=dict(color='#FFD700', width=2)
    ), row=1, col=1, secondary_y=False)

    # B. 200日均线 (左轴) - 牛熊线
    fig.add_trace(go.Scatter(
        x=gold_ma200.index, y=gold_ma200, 
        name="200 DMA (Bull/Bear)", 
        line=dict(color='black', width=1.5)
    ), row=1, col=1, secondary_y=False)

    # C. 10年期美债收益率 (右轴!) - 宏观引力
    fig.add_trace(go.Scatter(
        x=us10y.index, y=us10y, 
        name="US 10Y Yield (Right Axis)", 
        line=dict(color='#AB63FA', width=1.5, dash='dot'), # 紫色虚线
        opacity=0.7
    ), row=1, col=1, secondary_y=True)

    # --- Row 2: Open Interest (燃料) ---
    fig.add_trace(go.Scatter(
        x=plot_df['Date'], y=plot_df['Open_Interest'],
        name="Open Interest",
        line=dict(color='gray', width=1),
        fill='tozeroy', fillcolor='rgba(128, 128, 128, 0.2)'
    ), row=2, col=1)

    # --- Row 3: 净持仓 (镜像柱状图) ---
    colors_spec = ['#00CC96' if v >= 0 else '#EF553B' for v in plot_df['Net_NonCommercial']]
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Net_NonCommercial'],
        name="Speculators", marker_color=colors_spec
    ), row=3, col=1)
    
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Net_Commercial'],
        name="Commercials", marker_color='#FFA15A', opacity=0.6
    ), row=3, col=1)

    # --- Row 4: L/S Ratio ---
    fig.add_trace(go.Scatter(
        x=plot_df['Date'], y=plot_df['LS_Ratio'],
        name="L/S Ratio", line=dict(color='blue', width=1)
    ), row=4, col=1)
    fig.add_hline(y=5, line_dash="dot", line_color="red", row=4, col=1)

    # --- Row 5: Z-Score ---
    z_colors = ['red' if z > 2 else ('green' if z < -2 else 'gray') for z in plot_df['Z_Score']]
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Z_Score'],
        name="Z-Score", marker_color=z_colors
    ), row=5, col=1)
    fig.add_hline(y=2, line_dash="dot", line_color="red", row=5, col=1)
    fig.add_hline(y=-2, line_dash="dot", line_color="green", row=5, col=1)

    # --- 布局设置 ---
    fig.update_layout(
        title_text="<b>Gold Macro-Enhanced Dashboard</b> (Price, Yields, COT)",
        height=1300,
        template="plotly_white",
        hovermode="x unified",
        barmode='overlay',
        bargap=0.1,
        
        # 配置双Y轴标题
        yaxis=dict(title="Gold Price ($)"),
        yaxis2=dict(title="US 10Y Yield (%)", overlaying="y", side="right", showgrid=False), # 右轴不显示网格，防乱
        
        xaxis=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(count=3, label="3Y", step="year", stepmode="backward"),
                    dict(step="all", label="ALL")
                ]),
                font=dict(color="black")
            ),
            type="date"
        )
    )

    output_file = "Gold_Macro_Dashboard.html"
    fig.write_html(output_file)
    print(f"✨ 宏观增强版已生成: {output_file}")
    
    import webbrowser
    webbrowser.open(output_file)

if __name__ == "__main__":
    plot_macro_dashboard()