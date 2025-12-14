import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================= 配置 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
ROLLING_WINDOW = 156 # 3年
# =======================================

def plot_master_dashboard():
    print("🚀 1. 读取数据...")
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {CSV_FILE}")
        return

    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')

    # --- 计算衍生指标 ---
    df['Mean_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).mean()
    df['Std_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).std()
    df['Z_Score'] = (df['Net_NonCommercial'] - df['Mean_3Y']) / df['Std_3Y']
    df['LS_Ratio'] = df['NonComm_Long'] / (df['NonComm_Short'] + 1)

    start_date = '2015-01-01'
    plot_df = df[df['Date'] >= start_date].copy()

    print("📈 2. 下载金价 (GLD x10)...")
    gold_data = yf.download('GLD', start=start_date, progress=False)
    
    if isinstance(gold_data.columns, pd.MultiIndex):
        gold_price = gold_data.xs('Close', axis=1, level=0).iloc[:, 0]
    else:
        gold_price = gold_data['Close']
    
    gold_price = gold_price * 10 

    # ==============================================
    # 🔥🔥🔥 五层 大师布局 🔥🔥🔥
    # ==============================================
    print("🎨 3. 生成大师级图表...")

    fig = make_subplots(
        rows=5, cols=1, 
        shared_xaxes=True, 
        vertical_spacing=0.02,
        # 高度分配：价格和净持仓最重要，OI、Ratio、Z-Score 辅助
        row_heights=[0.30, 0.15, 0.25, 0.15, 0.15], 
        subplot_titles=(
            "<b>1. Price Action</b> (Trend)", 
            "<b>2. Open Interest</b> (Fuel/Liquidity)", 
            "<b>3. Net Positions</b> (Smart Money vs Hedgers)", 
            "<b>4. Long/Short Ratio</b> (Crowdedness)",
            "<b>5. Sentiment Z-Score</b> (Extremes)"
        )
    )

    # --- Row 1: 金价 ---
    fig.add_trace(go.Scatter(
        x=gold_price.index, y=gold_price, 
        name="Gold Price", 
        line=dict(color='#FFD700', width=2)
    ), row=1, col=1)

    # --- Row 2: Open Interest (新增!) ---
    # 用灰色面积图，代表“背景/燃料”
    fig.add_trace(go.Scatter(
        x=plot_df['Date'], y=plot_df['Open_Interest'],
        name="Open Interest (Fuel)",
        line=dict(color='gray', width=1),
        fill='tozeroy',
        fillcolor='rgba(128, 128, 128, 0.2)' # 淡淡的灰色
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
        name="L/S Ratio",
        line=dict(color='#AB63FA', width=1.5)
    ), row=4, col=1)
    # 警戒线
    fig.add_hline(y=5, line_dash="dot", line_color="red", row=4, col=1)

    # --- Row 5: Z-Score ---
    z_colors = ['red' if z > 2 else ('green' if z < -2 else 'gray') for z in plot_df['Z_Score']]
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Z_Score'],
        name="Z-Score", marker_color=z_colors
    ), row=5, col=1)
    
    # Z-Score 警戒线
    fig.add_hline(y=2, line_dash="dot", line_color="red", row=5, col=1)
    fig.add_hline(y=-2, line_dash="dot", line_color="green", row=5, col=1)
    fig.add_hline(y=0, line_color="black", line_width=1, row=3, col=1)
    fig.add_hline(y=0, line_color="black", line_width=1, row=5, col=1)

    # --- 布局设置 ---
    fig.update_layout(
        title_text="<b>Gold COT Master Dashboard</b> (5-Factor Model)",
        height=1300, # 很高，像长卷轴一样
        template="plotly_white",
        hovermode="x unified",
        barmode='overlay',
        bargap=0.1,
        
        xaxis=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1M", step="month", stepmode="backward"),
                    dict(count=6, label="6M", step="month", stepmode="backward"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(count=3, label="3Y", step="year", stepmode="backward"),
                    dict(step="all", label="ALL")
                ]),
                font=dict(color="black")
            ),
            type="date"
        )
    )

    output_file = "Gold_Master_Dashboard.html"
    fig.write_html(output_file)
    print(f"✨ 成功！大师版文件: {output_file}")
    
    import webbrowser
    webbrowser.open(output_file)

if __name__ == "__main__":
    plot_master_dashboard()