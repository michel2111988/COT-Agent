import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from openai import OpenAI

# ================= 配置 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv'
ROLLING_WINDOW = 156 # 3年
# =======================================

st.set_page_config(page_title="Pro Macro Agent", layout="wide")

# --- 1. 数据加载 (函数名已修正) ---
@st.cache_data
def load_cot_data():
    try:
        df = pd.read_csv(CSV_FILE)
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
        
        # COT 指标
        df['Mean_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).mean()
        df['Std_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).std()
        df['Z_Score'] = (df['Net_NonCommercial'] - df['Mean_3Y']) / df['Std_3Y']
        df['LS_Ratio'] = df['NonComm_Long'] / (df['NonComm_Short'] + 1)
        return df
    except:
        return None

@st.cache_data
def get_macro_data():
    tickers = ['GLD', '^TNX']
    # 这里的 start date 改早一点，方便计算均线
    data = yf.download(tickers, start='2010-01-01', progress=False)['Close']
    
    df_macro = pd.DataFrame()
    df_macro['Gold_Price'] = data['GLD'] * 10
    df_macro['US10Y'] = data['^TNX']
    df_macro['MA200'] = df_macro['Gold_Price'].rolling(window=200).mean()
    
    return df_macro

# --- 2. 构建上下文 (给 AI 看的数据) ---
def build_context(df_cot, df_macro):
    cot_latest = df_cot.iloc[-1]
    cot_prev = df_cot.iloc[-2]
    
    price = df_macro['Gold_Price'].iloc[-1]
    ma200 = df_macro['MA200'].iloc[-1]
    yield_10y = df_macro['US10Y'].iloc[-1]
    
    # 计算变化
    net_change = cot_latest['Net_NonCommercial'] - cot_prev['Net_NonCommercial']
    oi_change = cot_latest['Open_Interest'] - cot_prev['Open_Interest']
    
    return f"""
    【市场快照】
    - 黄金价格: ${price:.0f} (200日均线: ${ma200:.0f})
    - 10年美债收益率: {yield_10y:.2f}%
    
    【资金面 (COT)】
    - 投机净持仓: {int(cot_latest['Net_NonCommercial']):,} (周变化: {int(net_change):+})
    - 拥挤度 (Z-Score): {cot_latest['Z_Score']:.2f} (阈值 >2.0 拥挤)
    - 多空比 (L/S Ratio): {cot_latest['LS_Ratio']:.2f}
    - 总持仓 (OI): {int(cot_latest['Open_Interest']):,} (周变化: {int(oi_change):+})
    """

# --- 3. 自动生成简报函数 ---
def generate_briefing(api_key, context):
    if not api_key:
        return "⚠️ 请在左侧输入 API Key 以解锁 AI 简报。"
    
    client = OpenAI(api_key=api_key)
    
    system_prompt = """
    你是一个华尔街顶级宏观策略师。请根据提供的数据，写一份【简短、犀利】的晨间简报。
    
    分析逻辑核心：
    1. **寻找背离**：如果金价新高但净持仓(Net Pos)或总持仓(OI)下降，这是危险信号。
    2. **利率关系**：如果美债收益率(Yield)高企但金价不跌，说明有央行/避险强买盘。
    3. **拥挤度**：如果 Z-Score < 2.0 且 L/S Ratio < 5.0，说明市场并不拥挤，还有上涨空间。
    
    输出格式（Markdown）：
    ### 📢 市场状态：[用一个词定义，如：非典型牛市 / 缩量上涨 / 极度贪婪]
    
    **1. 核心洞察：** [一句话点破当前最矛盾或最关键的现象]
    **2. 资金面诊断：** [分析 COT 资金流向和拥挤度]
    **3. 交易指引：** [给出多空建议，例如：多头持有但需设防 / 等待回调买入]
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"最新数据：\n{context}"}
            ],
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ AI 生成失败: {e}"

# --- 4. 画图函数 ---
def plot_chart(df_cot, df_macro):
    start_date = '2015-01-01'
    # 确保时间对齐
    plot_cot = df_cot[df_cot['Date'] >= start_date].copy()
    plot_macro = df_macro[df_macro.index >= start_date]

    fig = make_subplots(
        rows=5, cols=1, shared_xaxes=True, vertical_spacing=0.03,
        row_heights=[0.35, 0.15, 0.20, 0.15, 0.15], 
        specs=[[{"secondary_y": True}], [{}], [{}], [{}], [{}]],
        subplot_titles=("<b>1. Macro: Price vs Yields</b>", "<b>2. Fuel: Open Interest</b>", "<b>3. Position: Smart Money</b>", "<b>4. Structure: Ratio</b>", "<b>5. Sentiment: Z-Score</b>")
    )

    # Row 1
    fig.add_trace(go.Scatter(x=plot_macro.index, y=plot_macro['Gold_Price'], name="Gold", line=dict(color='#FFD700', width=2)), 1, 1, secondary_y=False)
    fig.add_trace(go.Scatter(x=plot_macro.index, y=plot_macro['MA200'], name="200MA", line=dict(color='black', width=1)), 1, 1, secondary_y=False)
    fig.add_trace(go.Scatter(x=plot_macro.index, y=plot_macro['US10Y'], name="10Y Yield", line=dict(color='#AB63FA', width=1, dash='dot'), opacity=0.7), 1, 1, secondary_y=True)
    
    # Row 2
    fig.add_trace(go.Scatter(x=plot_cot['Date'], y=plot_cot['Open_Interest'], name="OI", line=dict(color='gray', width=1), fill='tozeroy', fillcolor='rgba(128,128,128,0.2)'), 2, 1)
    
    # Row 3
    fig.add_trace(go.Bar(x=plot_cot['Date'], y=plot_cot['Net_NonCommercial'], name="Specs", marker_color=['#00CC96' if v>=0 else '#EF553B' for v in plot_cot['Net_NonCommercial']]), 3, 1)
    fig.add_trace(go.Bar(x=plot_cot['Date'], y=plot_cot['Net_Commercial'], name="Comms", marker_color='#FFA15A', opacity=0.6), 3, 1)
    
    # Row 4
    fig.add_trace(go.Scatter(x=plot_cot['Date'], y=plot_cot['LS_Ratio'], name="Ratio", line=dict(color='blue', width=1)), 4, 1)
    fig.add_hline(y=5, line_dash="dot", line_color="red", row=4, col=1)
    
    # Row 5
    fig.add_trace(go.Bar(x=plot_cot['Date'], y=plot_cot['Z_Score'], name="Z-Score", marker_color=['red' if z>2 else ('green' if z<-2 else 'gray') for z in plot_cot['Z_Score']]), 5, 1)
    fig.add_hline(y=2, line_dash="dot", line_color="red", row=5, col=1)
    fig.add_hline(y=-2, line_dash="dot", line_color="green", row=5, col=1)

    fig.update_layout(
        height=1200, 
        template="plotly_white", 
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1M", step="month", stepmode="backward"),
                    dict(count=6, label="6M", step="month", stepmode="backward"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(count=5, label="5Y", step="year", stepmode="backward"),
                    dict(step="all", label="ALL")
                ])
            ),
            type="date"
        )
    )
    return fig

# ================= 页面主逻辑 =================

with st.sidebar:
    st.title("⚙️ 核心设置")
    api_key = st.text_input("OpenAI API Key", type="password")
    
    # 修复点：这里调用 load_cot_data()，必须和定义一致
    df_cot = load_cot_data()

st.title("🧠 COT Macro Agent")

if df_cot is not None:
    with st.spinner('Loading Macro Data...'):
        df_macro = get_macro_data()
    
    # --- 0. 自动生成 AI 简报 ---
    if "daily_briefing" not in st.session_state:
        st.session_state.daily_briefing = None

    if api_key and st.session_state.daily_briefing is None:
        with st.spinner('🤖 AI 正在分析最新宏观数据...'):
            context = build_context(df_cot, df_macro)
            st.session_state.daily_briefing = generate_briefing(api_key, context)

    if st.session_state.daily_briefing:
        st.info(st.session_state.daily_briefing, icon="📢")
    elif not api_key:
        st.warning("👈 请在左侧输入 API Key，我将为你生成【自动宏观简报】。")

    # --- 1. 核心指标 ---
    latest = df_cot.iloc[-1]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gold Price", f"${df_macro['Gold_Price'].iloc[-1]:.0f}")
    c2.metric("10Y Yield", f"{df_macro['US10Y'].iloc[-1]:.2f}%")
    c3.metric("Net Position", f"{int(latest['Net_NonCommercial']):,}", delta=f"{int(latest['Net_NonCommercial']-df_cot.iloc[-2]['Net_NonCommercial']):,}")
    c4.metric("Z-Score", f"{latest['Z_Score']:.2f}", delta_color="inverse")

    # --- 2. 图表 ---
    st.plotly_chart(plot_chart(df_cot, df_macro), use_container_width=True)

    # --- 3. 对话框 ---
    st.divider()
    st.subheader("💬 深度问答")
    
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])

    if prompt := st.chat_input("对简报有疑问？问我..."):
        if not api_key:
            st.error("Need API Key")
            st.stop()
        
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.chat_message("user").write(prompt)
        
        context = build_context(df_cot, df_macro)
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": f"你是宏观分析师。基于数据回答：{context}"},
                {"role": "user", "content": prompt}
            ]
        )
        ans = response.choices[0].message.content
        st.session_state.messages.append({"role": "assistant", "content": ans})
        st.chat_message("assistant").write(ans)