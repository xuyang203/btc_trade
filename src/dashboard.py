import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
import sys
import os

# 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.storage import DataStorage
from src.config import config
from src.strategy import Strategy

st.set_page_config(layout="wide", page_title="BTC 交易监控台")

def load_data():
    storage = DataStorage(symbol=config.SYMBOL, timeframe=config.TIMEFRAME)
    # 加载更多数据以展示更多历史信号，例如 500 条
    df = storage.load_from_db(limit=500) 
    
    # 这里的 signals 仅包含实时运行产生的，可能很少
    realtime_signals = storage.load_signals(limit=100)
    
    return df, realtime_signals

def calculate_backtest_signals(df):
    """
    使用策略对历史数据进行回测，找出所有理论上的信号点
    """
    if df.empty:
        return pd.DataFrame()
        
    strategy = Strategy()
    signals_df = strategy.backtest(df)
    return signals_df

def calculate_indicators(df):
    if df.empty:
        return df
        
    strategy = Strategy()
    df = strategy.calculate_indicators(df)
    return df

st.title(f"🚀 {config.SYMBOL} ({config.TIMEFRAME}) 实时监控 & 历史信号回测")

# 侧边栏控制
st.sidebar.header("控制面板")
auto_refresh = st.sidebar.checkbox('启用自动刷新 (每 60 秒)', value=False)
show_history_signals = st.sidebar.checkbox('显示回测历史信号', value=True, help="根据当前策略对历史K线进行计算得出的信号")

if auto_refresh:
    time.sleep(1)
    st.rerun()

df, realtime_signals = load_data()

if df.empty:
    st.warning("暂无 K 线数据，请先运行主程序 src/main.py 或下载历史数据。")
else:
    df = calculate_indicators(df)
    
    # 决定显示哪些信号
    display_signals = pd.DataFrame()
    
    if show_history_signals:
        # 计算回测信号
        backtest_signals = calculate_backtest_signals(df)
        display_signals = backtest_signals
        st.sidebar.info(f"已计算回测信号: {len(backtest_signals)} 个")
    else:
        # 仅显示实时信号
        display_signals = realtime_signals
        st.sidebar.info(f"实时捕获信号: {len(realtime_signals)} 个")

    # 创建图表
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.03, subplot_titles=('Price & EMA Trend', 'MACD Momentum'),
                        row_width=[0.2, 0.7])

    # K线图
    fig.add_trace(go.Candlestick(
        x=df['timestamp'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        name='OHLC'
    ), row=1, col=1)

    # 绘制 EMA 均线带
    if 'ema_fast' in df.columns:
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['ema_fast'], line=dict(color='orange', width=1), name='EMA 13'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['ema_slow'], line=dict(color='blue', width=1), name='EMA 21'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['ema_trend'], line=dict(color='purple', width=2), name='EMA 200 (Trend)'), row=1, col=1)

    # 交易量
    # fig.add_trace(go.Bar(x=df['timestamp'], y=df['volume'], name='Volume'), row=2, col=1)
    
    # 改为显示 MACD
    if 'macd' in df.columns:
        # MACD Line
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['macd'], line=dict(color='black', width=1), name='MACD'), row=2, col=1)
        # Signal Line
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['macd_signal'], line=dict(color='orange', width=1), name='Signal'), row=2, col=1)
        # Histogram
        colors = ['green' if val >= 0 else 'red' for val in df['macd_hist']]
        fig.add_trace(go.Bar(x=df['timestamp'], y=df['macd_hist'], marker_color=colors, name='Histogram'), row=2, col=1)

    # 标记信号
    if not display_signals.empty:
        for _, signal in display_signals.iterrows():
            color = 'green' if signal['direction'] == 'LONG' else 'red'
            # 使用中文 "买" / "卖" 替代三角形
            # Plotly 的 marker.symbol 不支持自定义文字，我们需要使用 mode='text'
            
            # 构建 tooltip 文本
            hover_text = (
                f"时间: {signal['timestamp']}<br>"
                f"方向: {signal['direction']}<br>"
                f"价格: {signal['entry_price']}<br>"
                f"止盈: {signal['take_profit']}<br>"
                f"止损: {signal['stop_loss']}"
            )
            
            # 绘制标记 (文字)
            fig.add_trace(go.Scatter(
                x=[signal['timestamp']],
                y=[signal['entry_price']],
                mode='text+markers', # 同时显示点和文字，或者只显示文字
                text=["开多" if signal['direction'] == 'LONG' else "开空"],
                textposition="top center" if signal['direction'] == 'LONG' else "bottom center",
                textfont=dict(
                    family="Arial, sans-serif",
                    size=16,
                    color=color
                ),
                marker=dict(
                    size=8, 
                    color=color, 
                    symbol='circle' # 保留一个小圆点指示具体位置
                ),
                name=f"{signal['direction']}",
                hovertext=hover_text,
                hoverinfo='text',
                showlegend=False
            ), row=1, col=1)

    fig.update_layout(
        height=800, 
        xaxis_rangeslider_visible=True,  # 开启时间进度拉动条
        xaxis_rangeslider_thickness=0.05, # 设置拉动条高度
        hovermode='x unified',           # 统一显示该时间点所有数据(包含OHLC)
        dragmode='pan'                   # 默认鼠标模式为平移
    )
    
    # 允许滚轮缩放
    st.plotly_chart(fig, use_container_width=True, config={
        'scrollZoom': True, 
        'displayModeBar': True,
        'modeBarButtonsable': True
    })

    # 显示信号列表
    st.subheader("信号列表详情")
    if not display_signals.empty:
        # 复制一份以避免警告
        display_df = display_signals.copy()
        
        # 强制使用 10 倍杠杆计算，或者使用信号里的 leverage (如果策略里已经是 10)
        # 既然用户强调 10 倍，我们这里显示得明确一点
        def get_trade_result(row):
            # 获取该信号时间点之后的 K 线数据
            signal_time = row['timestamp']
            
            # 获取信号之后的子数据集
            future_df = df[df['timestamp'] > signal_time]
            
            leverage = row.get('leverage', 10)
            entry = row['entry_price']
            tp = row['take_profit']
            sl = row['stop_loss']
            direction = row['direction']
            
            pnl_pct = 0.0
            status = "持仓中"
            
            if future_df.empty:
                return 0.0, "持仓中 (新开仓)"
            
            # 遍历后续 K 线判断止盈止损
            finished = False
            for _, kline in future_df.iterrows():
                hit_sl = False
                hit_tp = False
                
                if direction == 'LONG':
                    if kline['low'] <= sl: hit_sl = True
                    if kline['high'] >= tp: hit_tp = True
                else: # SHORT
                    if kline['high'] >= sl: hit_sl = True
                    if kline['low'] <= tp: hit_tp = True
                
                if hit_sl:
                    if direction == 'LONG': pnl = (sl - entry) / entry
                    else: pnl = (entry - sl) / entry
                    pnl_pct = pnl * 100 * leverage
                    status = f"止损: {pnl_pct:.2f}%"
                    finished = True
                    break
                    
                if hit_tp:
                    if direction == 'LONG': pnl = (tp - entry) / entry
                    else: pnl = (entry - tp) / entry
                    pnl_pct = pnl * 100 * leverage
                    status = f"止盈: {pnl_pct:.2f}%"
                    finished = True
                    break
            
            if not finished:
                # 如果遍历完所有 K 线都没触发，说明还在持仓
                current_price = df.iloc[-1]['close']
                price_diff = current_price - entry
                if direction == 'SHORT':
                    price_diff = -price_diff
                
                pnl_pct = (price_diff / entry) * 100 * leverage
                status = f"持仓: {pnl_pct:.2f}%"
                
            return pnl_pct, status

        # 应用计算逻辑
        results = display_df.apply(get_trade_result, axis=1, result_type='expand')
        display_df['pnl_value'] = results[0]
        display_df['实际/预估收益 (10x)'] = results[1]

        # 计算统计数据
        total_return = display_df['pnl_value'].sum()
        win_count = len(display_df[display_df['pnl_value'] > 0])
        total_count = len(display_df)
        win_rate = (win_count / total_count * 100) if total_count > 0 else 0
        
        # 在侧边栏展示统计
        st.sidebar.markdown("---")
        st.sidebar.header("📊 策略回测表现")
        st.sidebar.metric("累计总收益", f"{total_return:.2f}%", delta_color="normal")
        st.sidebar.metric("胜率", f"{win_rate:.1f}%")
        st.sidebar.metric("总交易次数", f"{total_count}")
        st.sidebar.markdown("*(注: 累计收益为单利累加，未考虑复利)*")

        # 格式化显示列表
        cols_to_show = ['timestamp', 'direction', 'entry_price', 'take_profit', 'stop_loss', '实际/预估收益 (10x)']
        
        # 根据收益给行着色有点麻烦，Streamlit dataframe 简单展示即可
        st.dataframe(display_df[cols_to_show].sort_values('timestamp', ascending=False))
    else:
        st.info("当前范围内无信号")
        
    # 显示最新数据状态
    st.sidebar.markdown("---")
    st.sidebar.header("数据状态")
    st.sidebar.text(f"最新时间:\n{df.iloc[-1]['timestamp']}")
    st.sidebar.text(f"最新价格: {df.iloc[-1]['close']}")
