import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================= 配置 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
# =======================================

def plot_dual_bar():
    print("🚀 1. 读取数据...")
    try:
        df_cot = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {CSV_FILE}")
        return

    df_cot['Date'] = pd.to_datetime(df_cot['Date'])
    start_date = '2015-01-01'
    df_cot = df_cot[df_cot['Date'] >= start_date].copy()
    
    print("📈 2. 下载实时金价 (GC=F)...")
    gold_data = yf.download('GC=F', start=start_date, progress=False)
    
    if gold_data.empty:
        print("❌ 价格下载失败")
        return

    if isinstance(gold_data.columns, pd.MultiIndex):
        gold_price = gold_data.xs('Close', axis=1, level=0).iloc[:, 0]
    else:
        gold_price = gold_data['Close']

    # ==============================================
    # 🔥🔥🔥 双柱状图逻辑 🔥🔥🔥
    # ==============================================
    print("🎨 3. 生成镜像柱状图...")

    # 1. 投机者颜色 (Smart Money): 涨绿/跌红
    spec_colors = ['#00CC96' if val >= 0 else '#EF553B' for val in df_cot['Net_NonCommercial']]
    
    # 2. 商业商颜色 (Commercials): 统一用橙色，或者深红色，这里用橙色保持一致性
    # 稍微调低一点透明度，让它看起来像影子
    comm_color = '#FFA15A' 

    fig = make_subplots(rows=2, cols=1, 
                        shared_xaxes=True, 
                        vertical_spacing=0.05,
                        row_heights=[0.6, 0.4],
                        subplot_titles=("Gold Price (Futures)", "COT Net Positioning (Mirror View)"))

    # --- 上图：金价 ---
    fig.add_trace(go.Scatter(
        x=gold_price.index, 
        y=gold_price,
        name="Gold Price ($)",
        line=dict(color='#FFD700', width=2)
    ), row=1, col=1)

    # --- 下图：投机者 (Bar 1) ---
    fig.add_trace(go.Bar(
        x=df_cot['Date'], 
        y=df_cot['Net_NonCommercial'],
        name="Speculative Net (Smart Money)",
        marker_color=spec_colors, 
        opacity=1.0
    ), row=2, col=1)

    # --- 下图：商业商 (Bar 2 - 改成了柱状图) ---
    fig.add_trace(go.Bar(
        x=df_cot['Date'], 
        y=df_cot['Net_Commercial'],
        name="Commercial Net (Hedgers)",
        marker_color=comm_color, 
        opacity=0.6 # 设置透明度，区别于投机者
    ), row=2, col=1)

    # --- 布局设置 ---
    fig.update_layout(
        title_text="<b>Gold COT Dashboard</b> (Dual Bar Edition)",
        title_x=0.5,
        height=800,
        template="plotly_white",
        hovermode="x unified",
        barmode='overlay', # 关键！让柱子自然覆盖，而不是左右并排
        bargap=0.1,
        
        xaxis=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=6, label="6M", step="month", stepmode="backward"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(count=3, label="3Y", step="year", stepmode="backward"),
                    dict(step="all", label="ALL")
                ])
            ),
            type="date"
        )
    )

    fig.add_hline(y=0, line_color="black", line_width=1, row=2, col=1)

    output_file = "Gold_COT_DualBar.html"
    fig.write_html(output_file)
    
    print(f"✨ 成功！请打开: {output_file}")
    
    import webbrowser
    webbrowser.open(output_file)

if __name__ == "__main__":
    plot_dual_bar()