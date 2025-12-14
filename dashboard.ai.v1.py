import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime

# ================= 配置 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
ROLLING_WINDOW = 156 # 3年
# =======================================

def generate_ai_insight(df, price, ma200, us10y):
    """
    这是一个“本地逻辑 AI”。它不需要联网，根据数据逻辑生成分析。
    """
    # 1. 获取核心数据
    latest_date = df['Date'].iloc[-1].strftime('%Y-%m-%d')
    z_score = df['Z_Score'].iloc[-1]
    net_pos = df['Net_NonCommercial'].iloc[-1]
    ls_ratio = df['LS_Ratio'].iloc[-1]
    oi_change = df['Open_Interest'].iloc[-1] - df['Open_Interest'].iloc[-5] # 最近5周OI变化
    
    current_price = price.iloc[-1]
    current_ma = ma200.iloc[-1]
    
    # 2. 逻辑判断模块 (AI Brain)
    
    # A. 趋势判断
    trend_status = ""
    if current_price > current_ma:
        trend_status = "📈 强劲牛市 (Above 200DMA)"
    else:
        trend_status = "📉 熊市/弱势震荡 (Below 200DMA)"
        
    # B. 拥挤度/情绪判断
    sentiment = ""
    sentiment_color = "black"
    if z_score > 2.0:
        sentiment = "🔥 极度拥挤 (Extreme Greed)"
        sentiment_color = "red"
    elif z_score < -2.0:
        sentiment = "🥶 极度悲观 (Extreme Fear)"
        sentiment_color = "green"
    elif z_score > 0:
        sentiment = "😐 情绪中性偏多 (Neutral Bullish)"
        sentiment_color = "orange"
    else:
        sentiment = "😐 情绪中性偏空 (Neutral Bearish)"
        sentiment_color = "blue"

    # C. 背离检测 (核心 Alpha)
    divergence_alert = ""
    # 逻辑：价格很高(大于均线10%) 但持仓 Z-Score 很低(小于1)
    if (current_price > current_ma * 1.1) and (z_score < 1.0):
        divergence_alert = "⚠️ <b>警报：监测到量价顶背离！</b><br>金价创出新高，但投机资金并未跟随。上涨动力可能来自央行/现货，而非期货投机。"
    elif (current_price < current_ma) and (z_score < -1.5):
        divergence_alert = "✅ <b>机会：监测到超卖底背离！</b><br>资金面已极度悲观，但价格企稳，可能是长线布局良机。"
    else:
        divergence_alert = "✅ <b>市场结构健康：</b><br>资金流向与价格趋势基本一致，未发现显著异常。"

    # D. 燃料判断 (OI)
    fuel_status = ""
    if oi_change > 0:
        fuel_status = "燃料充足 (OI 上升，新钱进场)"
    else:
        fuel_status = "燃料不足 (OI 下降，存量博弈)"

    # 3. 组合生成报告 (HTML格式)
    report = f"""
    <b>🤖 AI 宏观策略简报 ({latest_date})</b><br><br>
    <b>1. 趋势状态：</b> {trend_status}<br>
    <b>2. 资金情绪：</b> <span style='color:{sentiment_color}'>{sentiment}</span> (Z-Score: {z_score:.2f})<br>
    <b>3. 市场燃料：</b> {fuel_status}<br>
    <b>4. 结构分析：</b> 多空比 (L/S Ratio) 为 {ls_ratio:.2f}，{'拥挤' if ls_ratio>5 else '未拥挤'}。<br>
    <br>
    {divergence_alert}
    """
    return report

def plot_ai_dashboard():
    print("🚀 1. 读取数据...")
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {CSV_FILE}")
        return

    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')

    # 计算指标
    df['Mean_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).mean()
    df['Std_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).std()
    df['Z_Score'] = (df['Net_NonCommercial'] - df['Mean_3Y']) / df['Std_3Y']
    df['LS_Ratio'] = df['NonComm_Long'] / (df['NonComm_Short'] + 1)

    start_date = '2015-01-01'
    plot_df = df[df['Date'] >= start_date].copy()

    print("📈 2. 下载宏观数据...")
    tickers = ['GLD', '^TNX'] 
    try:
        market_data = yf.download(tickers, start=start_date, progress=False)['Close']
        gold_price = market_data['GLD'] * 10
        us10y = market_data['^TNX']
        gold_ma200 = gold_price.rolling(window=200).mean()
    except:
        print("数据下载错误")
        return

    # ==============================================
    # 🧠 调用 AI 生成分析报告
    # ==============================================
    print("🤖 3. AI 正在分析市场结构...")
    ai_report = generate_ai_insight(plot_df, gold_price, gold_ma200, us10y)

    # ==============================================
    # 🎨 4. 生成图表
    # ==============================================
    fig = make_subplots(
        rows=5, cols=1, 
        shared_xaxes=True, 
        vertical_spacing=0.03,
        row_heights=[0.35, 0.15, 0.20, 0.15, 0.15], 
        specs=[[{"secondary_y": True}], [{}], [{}], [{}], [{}]],
        subplot_titles=("", "<b>Market Fuel (Open Interest)</b>", "<b>Smart Money Positioning</b>", "<b>Crowdedness (L/S Ratio)</b>", "<b>Extremes (Z-Score)</b>")
    )

    # --- Row 1: 金价 + 均线 + 利率 ---
    fig.add_trace(go.Scatter(x=gold_price.index, y=gold_price, name="Gold Price", line=dict(color='#FFD700', width=2)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=gold_ma200.index, y=gold_ma200, name="200 DMA", line=dict(color='black', width=1)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=us10y.index, y=us10y, name="US 10Y Yield", line=dict(color='#AB63FA', width=1, dash='dot'), opacity=0.7), row=1, col=1, secondary_y=True)

    # --- Row 2: OI ---
    fig.add_trace(go.Scatter(x=plot_df['Date'], y=plot_df['Open_Interest'], name="Open Interest", line=dict(color='gray', width=1), fill='tozeroy', fillcolor='rgba(128,128,128,0.2)'), row=2, col=1)

    # --- Row 3: Net Pos ---
    colors_spec = ['#00CC96' if v >= 0 else '#EF553B' for v in plot_df['Net_NonCommercial']]
    fig.add_trace(go.Bar(x=plot_df['Date'], y=plot_df['Net_NonCommercial'], name="Speculators", marker_color=colors_spec), row=3, col=1)
    fig.add_trace(go.Bar(x=plot_df['Date'], y=plot_df['Net_Commercial'], name="Commercials", marker_color='#FFA15A', opacity=0.6), row=3, col=1)

    # --- Row 4: Ratio ---
    fig.add_trace(go.Scatter(x=plot_df['Date'], y=plot_df['LS_Ratio'], name="L/S Ratio", line=dict(color='blue', width=1)), row=4, col=1)
    fig.add_hline(y=5, line_dash="dot", line_color="red", row=4, col=1)

    # --- Row 5: Z-Score ---
    z_colors = ['red' if z > 2 else ('green' if z < -2 else 'gray') for z in plot_df['Z_Score']]
    fig.add_trace(go.Bar(x=plot_df['Date'], y=plot_df['Z_Score'], name="Z-Score", marker_color=z_colors), row=5, col=1)
    fig.add_hline(y=2, line_dash="dot", line_color="red", row=5, col=1)
    fig.add_hline(y=-2, line_dash="dot", line_color="green", row=5, col=1)

    # --- 布局设置：把 AI 报告放进去 ---
    fig.update_layout(
        height=1400,
        template="plotly_white",
        hovermode="x unified",
        barmode='overlay',
        bargap=0.1,
        yaxis2=dict(title="US 10Y Yield (%)", overlaying="y", side="right", showgrid=False),
        
        # 🔥 在图表最上方添加 AI 分析框 🔥
        annotations=[
            dict(
                x=0.0, y=1.08, # 位置：顶部
                xref='paper', yref='paper',
                text=ai_report, # 插入生成的文本
                showarrow=False,
                align='left',
                bgcolor='#F5F5F5', # 浅灰色背景
                bordercolor='black',
                borderwidth=1,
                font=dict(size=14, family="Courier New") # 打字机字体，显得更有科技感
            )
        ],
        margin=dict(t=200) # 顶部留白，给文字腾地方
    )

    output_file = "Gold_AI_Dashboard.html"
    fig.write_html(output_file)
    print(f"✨ AI 分析版已生成: {output_file}")
    
    import webbrowser
    webbrowser.open(output_file)

if __name__ == "__main__":
    plot_ai_dashboard()