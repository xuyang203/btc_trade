import sys
import os
import time
import pandas as pd
from datetime import datetime, timedelta
import ccxt

# 添加项目根目录到 path 以便导入 src 模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.market_data import MarketDataManager
from src.storage import DataStorage
from src.config import config

def download_history():
    print("🚀 开始批量下载历史数据...")
    
    # 检查代理配置
    if not config.HTTP_PROXY and not config.HTTPS_PROXY:
        print("⚠️ 警告: 未检测到代理配置。如果下载失败，请在 .env 文件中配置 HTTP_PROXY/HTTPS_PROXY。")
    
    md = MarketDataManager()
    storage = DataStorage(symbol=config.SYMBOL, timeframe=config.TIMEFRAME)
    
    # 定义下载范围: 过去 30 天
    days_to_download = 30
    end_time = datetime.now()
    start_time = end_time - timedelta(days=days_to_download)
    
    # 转换为毫秒时间戳
    since = int(start_time.timestamp() * 1000)
    
    total_downloaded = 0
    
    print(f"目标: 下载 {config.SYMBOL} {config.TIMEFRAME} 从 {start_time} 到现在的 K 线")
    
    try:
        while True:
            print(f"正在获取 since: {datetime.fromtimestamp(since/1000)}")
            
            try:
                # 使用 ccxt 的 fetch_ohlcv
                ohlcv = md.exchange.fetch_ohlcv(config.SYMBOL, config.TIMEFRAME, since=since, limit=1000)
            except (ccxt.RequestTimeout, ccxt.NetworkError) as e:
                print(f"❌ 网络连接超时/错误: {e}")
                print("请检查你的网络连接或代理配置 (.env 文件)。")
                return
            except ccxt.ExchangeError as e:
                print(f"❌ 交易所返回错误: {e}")
                return
            
            if not ohlcv:
                print("未获取到更多数据，下载结束。")
                break
                
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # 保存数据
            storage.save_to_csv(df, mode='a' if total_downloaded > 0 else 'w')
            storage.save_to_db(df)
            
            # 更新 since
            last_timestamp = ohlcv[-1][0]
            since = last_timestamp + 1
            
            count = len(df)
            total_downloaded += count
            print(f"已下载 {count} 条，最新时间: {df.iloc[-1]['timestamp']}")
            
            if count < 1000:
                print("已到达最新数据。")
                break
                
            time.sleep(0.5)
            
        print(f"✅ 下载完成! 共 {total_downloaded} 条 K 线。")
        print(f"数据位置: {storage.data_dir}")
        
    except Exception as e:
        print(f"❌ 下载过程中发生未知错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    download_history()
