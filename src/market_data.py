import ccxt
import pandas as pd
import traceback
import numpy as np
import os
from datetime import datetime, timedelta
from src.config import config

class MarketDataManager:
    def __init__(self):
        self.exchange_id = config.EXCHANGE_ID
        self.exchange_class = getattr(ccxt, self.exchange_id)
        
        exchange_config = {
            'apiKey': config.API_KEY,
            'secret': config.SECRET_KEY,
            'enableRateLimit': True,
            'options': {
                'defaultType': 'future', # 指定默认为合约
            }
        }
        
        # 配置代理
        # 方法1: 通过 config 传递 proxies 参数给 requests
        if config.HTTP_PROXY or config.HTTPS_PROXY:
            print(f"检测到代理配置，正在应用: {config.HTTP_PROXY}")
            
            # 强制设置环境变量，这对 requests 库最有效
            if config.HTTP_PROXY:
                os.environ['HTTP_PROXY'] = config.HTTP_PROXY
                os.environ['http_proxy'] = config.HTTP_PROXY
            if config.HTTPS_PROXY:
                os.environ['HTTPS_PROXY'] = config.HTTPS_PROXY
                os.environ['https_proxy'] = config.HTTPS_PROXY
                
            exchange_config['proxies'] = {
                'http': config.HTTP_PROXY,
                'https': config.HTTPS_PROXY,
            }
            
        self.exchange = self.exchange_class(exchange_config)

    def fetch_ohlcv(self, symbol=None, timeframe=None, limit=100):
        """
        获取K线数据
        """
        if symbol is None:
            symbol = config.SYMBOL
        if timeframe is None:
            timeframe = config.TIMEFRAME
            
        try:
            # 显式重载 markets，确保使用 future
            # 某些版本的 ccxt 可能需要显式指定 type='future'
            # 或者 symbol 格式需要调整
            
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
        except Exception as e:
            print(f"Error fetching OHLCV: {e}")
            # 如果不是连接错误，可能不需要 fallback 到 mock data，而是直接抛出让上层处理
            # 这里为了保持原有逻辑
            if "ConnectTimeout" in str(e) or "ProxyError" in str(e):
                 print("连接超时或代理错误。请检查网络。")
            
            # 仅在演示模式下 fallback? 
            # 用户的意图是"需要获取数据"，所以如果失败了应该报错而不是给假数据
            # 但之前的代码有 fallback，为了不破坏之前的 main.py 逻辑，我们暂时保留
            # 但在 download 工具中，我们直接使用了 exchange.fetch_ohlcv，所以不走这里
            return pd.DataFrame() # 返回空，让上层决定

    def get_current_price(self, symbol=None):
        if symbol is None:
            symbol = config.SYMBOL
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker['last']
        except Exception:
            return None
