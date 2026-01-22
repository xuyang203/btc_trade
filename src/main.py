import time
import sys
import os
import pandas as pd
from datetime import datetime

# 确保项目根目录在 path 中
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.market_data import MarketDataManager
from src.strategy import Strategy
from src.notifier import Notifier
from src.config import config
from src.ws_client import BinanceFuturesWS
from src.storage import DataStorage

def main():
    print(f"系统启动中... 正在监控 {config.SYMBOL} ({config.TIMEFRAME})")
    
    # 初始化组件
    market_data = MarketDataManager()
    strategy = Strategy()
    notifier = Notifier()
    storage = DataStorage(symbol=config.SYMBOL, timeframe=config.TIMEFRAME)
    
    # 历史数据缓存 (用于计算均线)
    history_df = pd.DataFrame()
    last_db_update = 0
    
    def init_history():
        nonlocal history_df
        print("正在获取历史数据以初始化策略...")
        
        # 1. 检查本地数据库最新的时间
        last_ts = storage.get_last_timestamp()
        fetch_limit = 500
        
        if last_ts:
            # 计算缺失的数据量
            # 假设 timeframe 是 1h，需要计算当前时间与 last_ts 的小时差
            # 这里简单处理，如果 last_ts 距今超过 500 个周期，就取 500（或者更多，视 API 限制而定）
            # Binance API 单次最多 1000
            
            # 估算差值 (以小时为例)
            time_diff = datetime.now() - last_ts
            hours_diff = time_diff.total_seconds() / 3600
            
            if hours_diff > 1:
                fetch_limit = min(1000, int(hours_diff) + 10) # 多取一点作为缓冲
                fetch_limit = max(500, fetch_limit) # 至少取 500 以满足策略
                print(f"检测到上次运行时间为 {last_ts}，距今约 {int(hours_diff)} 小时，将尝试补全 {fetch_limit} 条数据")
        
        # 2. 从交易所获取数据
        df = market_data.fetch_ohlcv(limit=fetch_limit) 
        
        if not df.empty:
            history_df = df
            print(f"历史数据初始化完成，共 {len(history_df)} 条")
            
            # 3. 保存到本地 (去重)
            print("正在同步初始数据到本地存储...")
            storage.save_to_csv(df, mode='a')
            storage.save_to_db(df)
        else:
            print("⚠️ 警告: 无法从交易所获取历史数据。尝试从本地数据库加载...")
            df = storage.load_from_db(limit=500)
            if not df.empty:
                history_df = df
                print(f"✅ 已从本地加载 {len(history_df)} 条历史数据")
            else:
                print("❌ 无法获取任何数据。策略将等待实时数据积累。")

    # 回调函数：当 WebSocket 收到新的 K 线更新 (tick) 时触发
    def on_candle_update(candle):
        nonlocal history_df, last_db_update
        
        print(f"DEBUG: 收到 K 线更新: {candle['close']}") # 调试用

        
        # 1. 更新内存中的历史数据
        # 检查是否是新的 K 线 (timestamp 是否比最后一条新)
        if history_df.empty:
             new_row = pd.DataFrame([candle])
             history_df = pd.concat([history_df, new_row], ignore_index=True)
        else:
            last_idx = history_df.index[-1]
            last_timestamp = history_df.iloc[-1]['timestamp']
            
            if candle['timestamp'] == last_timestamp:
                # 更新当前 K 线
                # history_df.loc[last_idx] = candle # 这可能会有问题，类型不匹配
                # 显式更新各列
                history_df.at[last_idx, 'open'] = candle['open']
                history_df.at[last_idx, 'high'] = candle['high']
                history_df.at[last_idx, 'low'] = candle['low']
                history_df.at[last_idx, 'close'] = candle['close']
                history_df.at[last_idx, 'volume'] = candle['volume']
            elif candle['timestamp'] > last_timestamp:
                # 新 K 线开始
                print(f"[{candle['timestamp']}] 新 K 线开盘")
                new_row = pd.DataFrame([candle])
                history_df = pd.concat([history_df, new_row], ignore_index=True)
                
                # 保持 DataFrame 长度不过大，但必须满足策略需求 (至少 200)
                if len(history_df) > 500:
                    history_df = history_df.iloc[-500:]
            
        # 2. 实时保存到数据库 (控制频率，例如每 1 秒一次，或者如果是 closed 则立即保存)
        now = time.time()
        is_closed = candle.get('is_closed', False)
        
        if is_closed or (now - last_db_update > 1.0): # 1秒更新一次 DB
            storage.save_to_db(pd.DataFrame([candle]))
            last_db_update = now
            if is_closed:
                # 只有闭合时才追加到 CSV，避免 CSV 膨胀
                storage.save_candle_csv(candle)
        
        # 3. 运行策略 (仅当 K 线闭合时，或根据需要实时运行)
        # 通常策略在 K 线闭合时运行信号最稳，但如果想做实时信号，可以在这里跑
        # 为了避免信号闪烁 (reprinting)，这里我们只在闭合时运行策略
        if is_closed:
            print(f"[{candle['timestamp']}] K 线闭合，执行策略分析...")
            signal = strategy.analyze(history_df)
            
            if signal:
                storage.save_signal(signal)
                notifier.send_alert(signal)

    # 1. 初始化历史数据
    init_history()
    
    # 2. 启动 WebSocket 监听实时数据
    ws_client = BinanceFuturesWS(on_candle_update=on_candle_update)
    
    # 3. 阻塞主线程
    try:
        ws_client.start()
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n正在停止系统...")
        ws_client.stop()
        print("系统已退出")

if __name__ == "__main__":
    main()
