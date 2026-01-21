from src.market_data import MarketDataManager
from src.strategy import Strategy
from src.notifier import Notifier

def test():
    print("开始测试...")
    
    md = MarketDataManager()
    print("正在获取数据...")
    df = md.fetch_ohlcv(limit=50)
    print(f"获取到 {len(df)} 条K线数据")
    print(df.tail())
    
    strategy = Strategy()
    print("正在分析策略...")
    # 为了测试效果，我们强制传入最后几行进行分析，看看有没有信号
    # 真实策略是看倒数第二根和倒数第三根（相对于现在）
    signal = strategy.analyze(df)
    
    if signal:
        print("检测到信号:")
        print(signal)
        notifier = Notifier()
        notifier.send_alert(signal)
    else:
        print("当前无信号 (这是正常的，策略条件未触发)")
        
        # 模拟一个信号来测试通知功能
        print("\n[模拟测试] 强制发送一个测试信号...")
        fake_signal = {
            'action': 'OPEN',
            'direction': 'LONG',
            'entry_price': 50000.00,
            'leverage': 10,
            'stop_loss': 49000.00,
            'take_profit': 52000.00,
            'quantity_msg': "建议 5%"
        }
        Notifier().send_alert(fake_signal)

if __name__ == "__main__":
    test()
