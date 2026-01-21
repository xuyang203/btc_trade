import requests
import os
import time
from src.config import config

def check_connection():
    print("正在检查网络连接...")
    
    # 1. 检查代理配置
    print(f"当前配置代理: HTTP={config.HTTP_PROXY}, HTTPS={config.HTTPS_PROXY}")
    
    proxies = {}
    if config.HTTP_PROXY:
        proxies['http'] = config.HTTP_PROXY
    if config.HTTPS_PROXY:
        proxies['https'] = config.HTTPS_PROXY
        
    # 2. 检查 Binance REST API (合约)
    url = "https://fapi.binance.com/fapi/v1/time"
    print(f"正在尝试连接 Binance 合约接口: {url}")
    
    try:
        start = time.time()
        response = requests.get(url, proxies=proxies, timeout=5)
        elapsed = (time.time() - start) * 1000
        
        if response.status_code == 200:
            print(f"✅ 连接成功! 耗时: {elapsed:.2f}ms")
            print(f"服务器时间: {response.json()}")
            return True
        else:
            print(f"❌ 连接失败: 状态码 {response.status_code}")
            print(response.text)
            return False
            
    except requests.exceptions.ProxyError:
        print("❌ 代理连接错误。请检查你的代理地址和端口是否正确。")
        print("提示: 如果使用 Clash/v2ray，通常是 http://127.0.0.1:7890")
    except requests.exceptions.ConnectTimeout:
        print("❌ 连接超时。你的网络可能无法访问 Binance，请配置代理。")
    except requests.exceptions.ConnectionError as e:
        print(f"❌ 连接错误: {e}")
    except Exception as e:
        print(f"❌ 发生未知错误: {e}")
        
    return False

if __name__ == "__main__":
    check_connection()
