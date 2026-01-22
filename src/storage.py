import os
import pandas as pd
import sqlite3
from datetime import datetime

class DataStorage:
    def __init__(self, data_dir='data', symbol='BTCUSDT', timeframe='1h'):
        self.data_dir = data_dir
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
            
        # 格式化文件名安全字符
        safe_symbol = symbol.replace('/', '').replace(':', '')
        self.csv_path = os.path.join(data_dir, f"{safe_symbol}_{timeframe}.csv")
        self.db_path = os.path.join(data_dir, "market_data.db")
        self.table_name = f"{safe_symbol}_{timeframe}"
        self.signals_table = "trading_signals"
        
        # 启用 WAL 模式以支持并发读写
        self._enable_wal()

    def _enable_wal(self):
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute('PRAGMA journal_mode=WAL;')
            conn.close()
        except Exception as e:
            print(f"无法启用 WAL 模式: {e}")

    def save_to_csv(self, df, mode='a'):
        """
        保存数据到 CSV
        """
        if df.empty:
            return

        header = not os.path.exists(self.csv_path) or mode == 'w'
        df.to_csv(self.csv_path, mode=mode, header=header, index=False)
        # print(f"数据已保存到 CSV: {self.csv_path} ({len(df)} 条)")

    def save_candle_csv(self, candle):
        """
        保存单条 K 线到 CSV (仅在闭合时调用，避免文件膨胀)
        """
        df = pd.DataFrame([candle])
        # 移除 is_closed 字段再保存
        if 'is_closed' in df.columns:
            df = df.drop(columns=['is_closed'])
        self.save_to_csv(df, mode='a')

    def save_to_db(self, df):
        """
        保存数据到 SQLite 数据库 (自动去重，Upsert)
        """
        if df.empty:
            return
            
        # 移除 is_closed 字段
        if 'is_closed' in df.columns:
            df = df.drop(columns=['is_closed'])
            
        conn = sqlite3.connect(self.db_path)
        try:
            # 创建 K 线表
            conn.execute(f'''
                CREATE TABLE IF NOT EXISTS "{self.table_name}" (
                    timestamp TIMESTAMP PRIMARY KEY,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume REAL
                )
            ''')
            
            # 使用 INSERT OR REPLACE 来支持实时更新
            # 注意：这会覆盖具有相同 timestamp 的行
            for _, row in df.iterrows():
                conn.execute(f'''
                    INSERT OR REPLACE INTO "{self.table_name}" (timestamp, open, high, low, close, volume)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    row['timestamp'].to_pydatetime() if isinstance(row['timestamp'], pd.Timestamp) else row['timestamp'],
                    row['open'],
                    row['high'],
                    row['low'],
                    row['close'],
                    row['volume']
                ))
            
            conn.commit()
            
        except Exception as e:
            print(f"数据库保存错误: {e}")
        finally:
            conn.close()

    def save_signal(self, signal_data):
        """
        保存交易信号到数据库
        """
        if not signal_data:
            return

        conn = sqlite3.connect(self.db_path)
        try:
            # 创建信号表
            conn.execute(f'''
                CREATE TABLE IF NOT EXISTS "{self.signals_table}" (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP,
                    symbol TEXT,
                    timeframe TEXT,
                    direction TEXT,
                    entry_price REAL,
                    leverage INTEGER,
                    stop_loss REAL,
                    take_profit REAL
                )
            ''')
            
            # 插入信号
            timestamp = datetime.now()
            conn.execute(f'''
                INSERT INTO "{self.signals_table}" (timestamp, symbol, timeframe, direction, entry_price, leverage, stop_loss, take_profit)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                timestamp,
                self.table_name,
                '1h',
                signal_data['direction'],
                signal_data['entry_price'],
                signal_data['leverage'],
                signal_data['stop_loss'],
                signal_data['take_profit']
            ))
            
            conn.commit()
            print(f"✅ 交易信号已保存到数据库")
            
        except Exception as e:
            print(f"保存信号失败: {e}")
        finally:
            conn.close()

    def get_last_timestamp(self):
        """
        获取数据库中最后一条 K 线的时间戳
        """
        conn = sqlite3.connect(self.db_path)
        try:
            query = f'SELECT MAX(timestamp) as last_ts FROM "{self.table_name}"'
            cursor = conn.cursor()
            cursor.execute(query)
            result = cursor.fetchone()
            if result and result[0]:
                return pd.to_datetime(result[0])
            return None
        except Exception as e:
            return None
        finally:
            conn.close()

    def load_from_db(self, limit=500):
        """
        从数据库读取最新的 K 线数据
        """
        conn = sqlite3.connect(self.db_path)
        try:
            query = f'SELECT * FROM "{self.table_name}" ORDER BY timestamp DESC LIMIT {limit}'
            df = pd.read_sql_query(query, conn)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df.sort_values('timestamp')
        except Exception as e:
            # print(f"读取数据失败: {e}")
            return pd.DataFrame()
        finally:
            conn.close()

    def load_signals(self, limit=50):
        """
        读取最近的交易信号
        """
        conn = sqlite3.connect(self.db_path)
        try:
            # 检查表是否存在
            cursor = conn.cursor()
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{self.signals_table}'")
            if not cursor.fetchone():
                return pd.DataFrame()

            query = f'SELECT * FROM "{self.signals_table}" ORDER BY timestamp DESC LIMIT {limit}'
            df = pd.read_sql_query(query, conn)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df
        except Exception as e:
            print(f"读取信号失败: {e}")
            return pd.DataFrame()
        finally:
            conn.close()
