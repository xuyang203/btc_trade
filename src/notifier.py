import requests
import json
from src.config import config
from datetime import datetime

class Notifier:
    def send_alert(self, signal_data):
        """
        发送交易提示
        """
        if not signal_data:
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        message = (
            f"🚀 **交易机会提示** 🚀\n"
            f"时间: {timestamp}\n"
            f"-------------------------\n"
            f"方向: {signal_data['direction']}\n"
            f"开仓价: {signal_data['entry_price']}\n"
            f"杠杆: {signal_data['leverage']}x\n"
            f"止损: {signal_data['stop_loss']}\n"
            f"止盈: {signal_data['take_profit']}\n"
            f"数量建议: {signal_data['quantity_msg']}\n"
            f"-------------------------"
        )
        
        # 1. 控制台打印
        print(message)
        
        # 2. 发送 Webhook (如果配置)
        if config.WEBHOOK_URL:
            self._send_webhook(message)

    def _send_webhook(self, message):
        try:
            # 这是一个通用的 JSON payload，适配多数聊天机器人（如钉钉、飞书需要特定格式，这里做简单处理）
            # 假设是简单的 Slack/Discord 风格或自定义接收端
            payload = {"text": message, "content": message} 
            response = requests.post(config.WEBHOOK_URL, json=payload, timeout=5)
            if response.status_code != 200:
                print(f"Webhook发送失败: {response.status_code} {response.text}")
        except Exception as e:
            print(f"Webhook发送异常: {e}")
