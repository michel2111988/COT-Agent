import streamlit as st
import pandas as pd
import yfinance as yf
import google.generativeai as genai
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================= 配置区域 =================
CSV_FILE = 'Gold_Legacy_1986_2025_cleaned.csv' 
ROLLING_WINDOW = 156 # 3年
# ===========================================

# 页面设置 (宽屏模式)
st.set_page_config(page_title="COT Command Center", layout="wide")

# --- 1. 数据处理函数 ---
@st.cache_data
def load_data():
    try:
        df = pd.read_csv(CSV_FILE)
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
        
        # 计算指标
        df['Mean_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).mean()
        df['Std_3Y'] = df['Net_NonCommercial'].rolling(window=ROLLING_WINDOW).std()
        df['Z_Score'] = (df['Net_NonCommercial'] - df['Mean_3Y']) / df['Std_3Y']
        df['LS_Ratio'] = df['NonComm_Long'] / (df['NonComm_Short'] + 1)
        
        return df
    except Exception as e:
        return None

# --- 2. 获取实时金价 ---
@st.cache_data
def get_gold_price():
    # 下载数据
    data = yf.download('GLD', period='10y', progress=False)
    
    # 处理 Yahoo 的多层索引问题
    if isinstance(data.columns, pd.MultiIndex):
        try:
            price = data.xs('Close', axis=1, level=0).iloc[:, 0]
        except:
            # 备用方案
            price = data['Close']
    else:
        price = data['Close']
        
    return price * 10 # 还原现货价格

# --- 3. 画图函数 (移植自 dashboard_ultimate.py) ---
def create_dashboard(df, gold_price):
    # 截取数据
    start_date = '2015-01-01'
    plot_df = df[df['Date'] >= start_date].copy()
    
    # 获取最新状态
    current_z = plot_df['Z_Score'].iloc[-1]
    current_spec_pos = plot_df['Net_NonCommercial'].iloc[-1]
    
    # 颜色逻辑
    z_color = "gray"
    if current_z > 2.0: z_color = "#EF553B" 
    elif current_z < -2.0: z_color = "#00CC96"

    # 创建子图
    fig = make_subplots(
        rows=4, cols=2, # 4行布局
        specs=[
            [{'type': 'indicator'}, {'type': 'indicator'}], # Row 1: 仪表盘
            [{'colspan': 2, 'type': 'xy'}, None],           # Row 2: 金价
            [{'colspan': 2, 'type': 'xy'}, None],           # Row 3: 投机者
            [{'colspan': 2, 'type': 'xy'}, None]            # Row 4: 商业商
        ],
        row_heights=[0.15, 0.4, 0.25, 0.2], 
        vertical_spacing=0.08,
        shared_xaxes=True,
        subplot_titles=("Sentiment (Z-Score)", "Smart Money (Net Long)", 
                        "<b>Gold Price Action</b>", "<b>Speculative Positioning</b>", "<b>Commercial Positioning</b>")
    )

    # --- Row 1: 仪表盘 ---
    fig.add_trace(go.Indicator(
        mode = "gauge+number", value = current_z,
        title = {'text': f"<span style='font-size:0.8em;color:{z_color}'>Crowdedness</span>"},
        gauge = {'axis': {'range': [-3, 3]}, 'bar': {'color': "black"},
                 'steps': [{'range': [-3, -2], 'color': '#00CC96'}, {'range': [2, 3], 'color': '#EF553B'}],
                 'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 2.0}}
    ), row=1, col=1)

    fig.add_trace(go.Indicator(
        mode = "number+delta", value = current_spec_pos,
        title = {"text": "<span style='font-size:0.8em;color:blue'>Net Contracts</span>"},
        number = {'valueformat': ','},
        delta = {'reference': plot_df['Net_NonCommercial'].iloc[-2], 'valueformat': ','}
    ), row=1, col=2)

    # --- Row 2: 金价 ---
    fig.add_trace(go.Scatter(x=gold_price.index, y=gold_price, name="Gold Price", line=dict(color='#FFD700', width=2)), row=2, col=1)

    # --- Row 3: 投机者 ---
    colors_spec = ['#00CC96' if v >= 0 else '#EF553B' for v in plot_df['Net_NonCommercial']]
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Net_NonCommercial'],
        name="Speculators", marker_color=colors_spec
    ), row=3, col=1)

    # --- Row 4: 商业商 ---
    colors_comm = ['#FFA15A' if v >= 0 else '#AB63FA' for v in plot_df['Net_Commercial']]
    fig.add_trace(go.Bar(
        x=plot_df['Date'], y=plot_df['Net_Commercial'],
        name="Commercials", marker_color=colors_comm
    ), row=4, col=1)

    # 布局设置
    fig.update_layout(
        height=900, 
        template="plotly_white",
        hovermode="x unified",
        showlegend=False,
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis2=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1M", step="month", stepmode="backward"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(count=3, label="3Y", step="year", stepmode="backward"),
                    dict(step="all", label="ALL")
                ])
            ),
            type="date"
        )
    )
    # 关联 X 轴
    fig.update_xaxes(matches='x2', row=3, col=1)
    fig.update_xaxes(matches='x2', row=4, col=1)
    
    return fig

# --- 4. 构建 AI 上下文 ---
def build_market_context(df, price):
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    current_price = price.iloc[-1]
    
    try:
        price_change = (current_price - price.iloc[-5]) / price.iloc[-5] * 100
    except:
        price_change = 0.0
    
    context = f"""
    【市场快照 {latest['Date'].date()}】
    - 现货金价: ${current_price:.2f} (周涨跌: {price_change:.2f}%)
    - 投机净持仓: {int(latest['Net_NonCommercial']):,} (变动: {int(latest['Net_NonCommercial'] - prev['Net_NonCommercial']):,})
    - 商业净持仓: {int(latest['Net_Commercial']):,}
    - Z-Score: {latest['Z_Score']:.2f} (情绪指标)
    - 多空比: {latest['LS_Ratio']:.2f}
    """
    return context

# ================= 主界面布局 =================

# 侧边栏
with st.sidebar:
    st.header("⚙️ 设置")
    api_key = st.text_input("Gemini API Key", type="password")
    
    st.divider()
    st.markdown("### 数据状态")
    df = load_data()
    if df is not None:
        st.success(f"✅ 数据源正常: {len(df)} 周")
    else:
        st.error("❌ 找不到 CSV 文件，请先运行 merge 脚本")

# 主区域
st.title("📊 Gold COT Command Center")

if df is not None:
    gold_price = get_gold_price()
    
    # 1. 显示大图
    fig = create_dashboard(df, gold_price)
    st.plotly_chart(fig, use_container_width=True)

    # 2. AI 分析区域
    st.divider()
    st.subheader("🤖 AI 宏观分析师")
    
    # 聊天界面
    if "messages" not in st.session_state:
        st.session_state.messages = []
        st.session_state.messages.append({"role": "assistant", "content": "你好！我是基于 CFTC 数据的宏观分析师。看完了上面的图表，你有什么疑问吗？"})

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("例如：现在的背离情况严重吗？"):
        if not api_key:
            st.error("请先在左侧侧边栏输入 Gemini API Key")
            st.stop()
            
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 调用 AI
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-flash')
                
                context = build_market_context(df, gold_price)
                full_prompt = f"""
                你是一个专业的宏观交易员。请根据以下实时数据回答用户问题。
                
                数据：
                {context}
                
                用户问题："{prompt}"
                
                要求：简练、专业、基于数据。如果发现背离（价格涨但持仓跌），请重点提示风险。
                """
                
                response = model.generate_content(full_prompt)
                answer = response.text
                
                message_placeholder.markdown(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})
                
            except Exception as e:
                st.error(f"AI 响应失败: {e}")