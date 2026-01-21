import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    EXCHANGE_ID = os.getenv('EXCHANGE_ID', 'binance')
    API_KEY = os.getenv('API_KEY')
    SECRET_KEY = os.getenv('SECRET_KEY')
    
    SYMBOL = os.getenv('SYMBOL', 'BTC/USDT:USDT') # 合约交易对通常格式不同，需要注意
    TIMEFRAME = os.getenv('TIMEFRAME', '1h')
    
    LEVERAGE = int(os.getenv('LEVERAGE', 10))
    RISK_REWARD_RATIO = float(os.getenv('RISK_REWARD_RATIO', 2.0))
    STOP_LOSS_PCT = float(os.getenv('STOP_LOSS_PCT', 0.02))
    
    WEBHOOK_URL = os.getenv('WEBHOOK_URL')
    
    # 代理配置 (http://127.0.0.1:7890)
    HTTP_PROXY = os.getenv('HTTP_PROXY')
    HTTPS_PROXY = os.getenv('HTTPS_PROXY')

config = Config()
