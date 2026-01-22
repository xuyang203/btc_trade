import streamlit as st
from pyngrok import ngrok
import time

# 设置你的 authtoken (可选，如果不设置，会有限制)
# ngrok.set_auth_token("YOUR_AUTHTOKEN")

def start_ngrok():
    # 关闭所有现有的隧道
    # ngrok.kill()
    
    # 建立隧道，指向 Streamlit 的默认端口 8501
    # 之前错误地指向了 80 端口，导致 ERR_NGROK_8012
    # Streamlit 默认运行在 8501 端口，而不是 80
    try:
        public_url = ngrok.connect(8501).public_url
        print(f" * Ngrok Tunnel URL: {public_url}")
        return public_url
    except Exception as e:
        print(f"Error starting ngrok: {e}")
        return None

if __name__ == "__main__":
    url = start_ngrok()
    if url:
        print(f"\n🚀 你的网站已上线! 公网访问地址: {url}\n")
        # 保持运行
        while True:
            time.sleep(1)
