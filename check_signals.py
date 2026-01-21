import pandas as pd
from src.storage import DataStorage
from src.strategy import Strategy
from src.config import config

def check_signals():
    storage = DataStorage(symbol=config.SYMBOL, timeframe=config.TIMEFRAME)
    df = storage.load_from_db(limit=1000)
    
    if df.empty:
        print("No data in DB")
        return

    strategy = Strategy()
    signals = strategy.backtest(df)
    
    print(f"Loaded {len(df)} rows.")
    print(f"Strategy parameters: RSI={strategy.rsi_period}, BB={strategy.bb_period}")
    print(f"Signals found: {len(signals)}")
    if not signals.empty:
        print(signals[['timestamp', 'direction', 'entry_price']].tail())

if __name__ == "__main__":
    check_signals()
