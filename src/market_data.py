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

    def fetch_ohlcv(self, symbol=None, timeframe=None, limit=100, since=None):
        """
        获取K线数据
        """
        if symbol is None:
            symbol = config.SYMBOL
        if timeframe is None:
            timeframe = config.TIMEFRAME
            
        try:
            # 尝试使用配置的实例获取数据
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit, since=since)
        except Exception as e:
            # 如果是鉴权错误或参数错误，尝试使用匿名实例重试
            # -2008: Invalid Api-Key ID
            # -2014: API-key format invalid
            # -2015: Invalid API-key, IP, or permissions
            err_msg = str(e)
            if "Invalid Api-Key" in err_msg or "Invalid API-key" in err_msg or "Signature for this request is not valid" in err_msg:
                print(f"API Key 鉴权失败 ({err_msg})，尝试使用匿名模式获取公共数据...")
                try:
                    # 创建临时的匿名实例
                    # 显式构造代理配置，确保与全局配置一致
                    proxy_config = {}
                    if config.HTTP_PROXY or config.HTTPS_PROXY:
                        proxy_config = {
                            'http': config.HTTP_PROXY,
                            'https': config.HTTPS_PROXY,
                        }

                    anon_exchange = self.exchange_class({
                        'enableRateLimit': True,
                        'options': {'defaultType': 'future'},
                        'proxies': proxy_config
                    })
                    # 匿名模式下，有些参数可能不被支持或导致问题，确保参数正确
                    # 对于 binance, fetch_ohlcv 支持 limit 和 since
                    ohlcv = anon_exchange.fetch_ohlcv(symbol, timeframe, limit=limit, since=since)
                except Exception as e2:
                    print(f"匿名获取数据也失败: {e2}")
                    return pd.DataFrame()
            else:
                print(f"Error fetching OHLCV: {e}")
                if "ConnectTimeout" in str(e) or "ProxyError" in str(e):
                     print("连接超时或代理错误。请检查网络。")
                return pd.DataFrame()

        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df

    def get_current_price(self, symbol=None):
        if symbol is None:
            symbol = config.SYMBOL
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker['last']
        except Exception:
            return None
