import websocket
import threading
import time
from urllib.parse import urlparse

# 代理配置
PROXY_URL = "http://127.0.0.1:7890"
WS_URL = "wss://fstream.binance.com/ws/btcusdt@kline_1h"

def on_message(ws, message):
    print(f"收到消息: {message[:100]}...")

def on_error(ws, error):
    print(f"错误: {error}")

def on_close(ws, close_status_code, close_msg):
    print("连接关闭")

def on_open(ws):
    print("连接成功!")

def test_ws():
    print(f"正在连接 {WS_URL} via {PROXY_URL}...")
    
    proxy_opts = {}
    if PROXY_URL:
        p = urlparse(PROXY_URL)
        proxy_opts['http_proxy_host'] = p.hostname
        proxy_opts['http_proxy_port'] = p.port
        proxy_opts['proxy_type'] = "http"
        print(f"代理参数: {proxy_opts}")

    websocket.enableTrace(True)
    ws = websocket.WebSocketApp(WS_URL,
                              on_open=on_open,
                              on_message=on_message,
                              on_error=on_error,
                              on_close=on_close)

    ws.run_forever(**proxy_opts)

if __name__ == "__main__":
    test_ws()
