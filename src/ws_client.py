import json
import threading
import time
import websocket
import pandas as pd
from datetime import datetime
from src.config import config

class BinanceFuturesWS:
    def __init__(self, symbol=None, timeframe=None, on_candle_update=None, on_reconnect=None):
        self.symbol = (symbol or config.SYMBOL).lower().replace('/', '').split(':')[0] # BTC/USDT:USDT -> btcusdt
        self.timeframe = timeframe or config.TIMEFRAME
        self.on_candle_update = on_candle_update # 改名: on_candle_closed -> on_candle_update
        self.on_reconnect = on_reconnect
        
        # WebSocket URL for Binance Futures
        self.ws_url = f"wss://fstream.binance.com/ws/{self.symbol}@kline_{self.timeframe}"
        
        self.ws = None
        self.wst = None
        self.is_running = False
        self.reconnect_delay = 5
        self.connect_count = 0

    def start(self):
        self.is_running = True
        self.wst = threading.Thread(target=self._run_forever)
        self.wst.daemon = True
        self.wst.start()
        print(f"WebSocket 监控已启动: {self.ws_url}")

    def _run_forever(self):
        while self.is_running:
            try:
                # 配置代理
                proxy_opts = {}
                if config.HTTP_PROXY:
                    try:
                        from urllib.parse import urlparse
                        p = urlparse(config.HTTP_PROXY)
                        proxy_opts['http_proxy_host'] = p.hostname
                        proxy_opts['http_proxy_port'] = p.port
                        proxy_opts['proxy_type'] = "http"
                    except Exception as e:
                        print(f"代理配置解析失败: {e}")

                # print(f"WebSocket 代理参数: {proxy_opts}") # 调试
                websocket.enableTrace(False) # 关闭调试日志
                self.ws = websocket.WebSocketApp(
                    self.ws_url,
                    on_open=self._on_open,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close
                )
                
                self.ws.run_forever(**proxy_opts)
                
            except Exception as e:
                print(f"WebSocket 异常: {e}")
                
            if self.is_running:
                print(f"WebSocket 断开，{self.reconnect_delay}秒后重连...")
                time.sleep(self.reconnect_delay)

    def stop(self):
        self.is_running = False
        if self.ws:
            self.ws.close()

    def _on_open(self, ws):
        print("WebSocket 连接成功!")
        self.connect_count += 1
        # 如果不是第一次连接（即重连），或者是第一次但希望触发同步
        # 这里我们假设 main.py 已经做过初始化同步，所以只有在重连时才触发
        if self.connect_count > 1 and self.on_reconnect:
            print("触发重连后数据同步...")
            # 在新线程中执行，避免阻塞 WS 心跳
            threading.Thread(target=self.on_reconnect, daemon=True).start()

    def _on_message(self, ws, message):
        try:
            data = json.loads(message)
            # 提取 K 线数据
            k = data.get('k')
            if not k:
                return

            # 构建 candle 对象
            candle = {
                'timestamp': pd.to_datetime(k['t'], unit='ms'),
                'open': float(k['o']),
                'high': float(k['h']),
                'low': float(k['l']),
                'close': float(k['c']),
                'volume': float(k['v']),
                'is_closed': k.get('x') # 标记是否闭合
            }
            
            if self.on_candle_update:
                self.on_candle_update(candle)
                    
        except Exception as e:
            print(f"处理消息错误: {e}")

    def _on_error(self, ws, error):
        print(f"WebSocket 错误: {error}")

    def _on_close(self, ws, close_status_code, close_msg):
        print("WebSocket 连接关闭")
