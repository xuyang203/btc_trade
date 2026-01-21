import pandas as pd
import numpy as np
from src.config import config

class Strategy:
    def __init__(self):
        # 参数配置
        self.ema_fast = 13
        self.ema_slow = 21
        self.ema_trend = 200
        
        # MACD 参数
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        
        # 风控参数 (针对10x全仓)
        self.max_sl_pct = 0.015  # 最大止损幅度 1.5% (对应10倍杠杆15%本金)
        self.risk_reward = 2.0   # 盈亏比 1:2

    def calculate_indicators(self, df):
        """
        计算技术指标 (EMA, MACD, ATR)
        """
        if df.empty:
            return df
            
        df = df.copy()
        
        # 1. EMA 均线
        df['ema_fast'] = df['close'].ewm(span=self.ema_fast, adjust=False).mean()
        df['ema_slow'] = df['close'].ewm(span=self.ema_slow, adjust=False).mean()
        df['ema_trend'] = df['close'].ewm(span=self.ema_trend, adjust=False).mean()
        
        # 2. MACD
        ema12 = df['close'].ewm(span=self.macd_fast, adjust=False).mean()
        ema26 = df['close'].ewm(span=self.macd_slow, adjust=False).mean()
        df['macd'] = ema12 - ema26
        df['macd_signal'] = df['macd'].ewm(span=self.macd_signal, adjust=False).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        
        # 3. ATR (用于动态止损)
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        df['atr'] = true_range.rolling(window=14).mean()
        
        return df

    def backtest(self, df):
        """
        回测逻辑: EMA 顺势 + MACD 动量确认
        """
        if df.empty or len(df) < 200:
            return pd.DataFrame()

        df = self.calculate_indicators(df)
        signals = []
        
        # 从第 200 行开始 (等待 EMA200 生成)
        for i in range(200, len(df)):
            curr = df.iloc[i]
            prev = df.iloc[i-1]
            
            signal = None
            stop_loss_price = 0
            
            # --- 做多逻辑 ---
            # 1. 趋势向上: 价格 > EMA200 且 EMA13 > EMA21
            # 2. 回调支撑: 价格回调并未跌破 EMA_SLOW 太多 (收盘价仍在 EMA21 附近或之上)
            # 3. 动量确认: MACD 柱状图由负转正 (金叉) 或者 柱状图在零轴上方增长
            # 为了过滤震荡，我们严格要求: MACD 金叉 (curr_hist > 0 and prev_hist < 0)
            
            is_uptrend = (curr['close'] > curr['ema_trend']) and (curr['ema_fast'] > curr['ema_slow'])
            macd_golden_cross = (curr['macd_hist'] > 0) and (prev['macd_hist'] <= 0)
            
            if is_uptrend and macd_golden_cross:
                # 止损设在最近的 swing low，或者简单的 ATR 止损
                # 这里为了适应全仓高倍，我们用 ATR * 1.5 作为动态止损
                stop_loss_price = curr['close'] - (curr['atr'] * 1.5)
                
                # 检查止损幅度是否过大
                if (curr['close'] - stop_loss_price) / curr['close'] <= self.max_sl_pct:
                    signal = 'LONG'

            # --- 做空逻辑 ---
            # 1. 趋势向下: 价格 < EMA200 且 EMA13 < EMA21
            # 2. 动量确认: MACD 死叉
            
            is_downtrend = (curr['close'] < curr['ema_trend']) and (curr['ema_fast'] < curr['ema_slow'])
            macd_death_cross = (curr['macd_hist'] < 0) and (prev['macd_hist'] >= 0)
            
            if is_downtrend and macd_death_cross:
                stop_loss_price = curr['close'] + (curr['atr'] * 1.5)
                
                if (stop_loss_price - curr['close']) / curr['close'] <= self.max_sl_pct:
                    signal = 'SHORT'
            
            if signal:
                details = self._create_signal_details(signal, curr, stop_loss_price)
                details['timestamp'] = curr['timestamp']
                signals.append(details)

        if not signals:
            return pd.DataFrame()
            
        return pd.DataFrame(signals).sort_values('timestamp')

    def analyze(self, df):
        """实时分析"""
        if df.empty or len(df) < 200:
            return None
            
        signals_df = self.backtest(df)
        if not signals_df.empty:
            last_signal = signals_df.iloc[-1]
            if last_signal['timestamp'] == df.iloc[-1]['timestamp']:
                return last_signal.to_dict()
        return None

    def _create_signal_details(self, direction, row, stop_loss_price):
        entry_price = row['close']
        sl_dist = abs(entry_price - stop_loss_price)
        
        if direction == 'LONG':
            take_profit = entry_price + (sl_dist * self.risk_reward)
        else:
            take_profit = entry_price - (sl_dist * self.risk_reward)
        
        return {
            'action': 'OPEN',
            'direction': direction,
            'entry_price': round(entry_price, 2),
            'leverage': config.LEVERAGE,
            'stop_loss': round(stop_loss_price, 2),
            'take_profit': round(take_profit, 2),
            'quantity_msg': "全仓 (10x)" 
        }
