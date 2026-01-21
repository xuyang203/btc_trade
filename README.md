# BTC Quantitative Trading System (Trend Momentum)

这是一个基于 Python 的比特币全仓 10x 杠杆趋势动量交易系统。包含实时行情监控、策略分析、信号生成以及可视化的数据仪表盘。

## 🚀 核心策略：Trend Momentum (10x 全仓专用)

本系统采用 **顺势动量策略**，专为高杠杆（10x）全仓模式设计，核心逻辑为“不逆势、不猜顶底、只吃主升浪”。

*   **趋势过滤 (Trend Filter)**: 使用 **EMA 200** 作为牛熊分界线。价格之上只做多，价格之下只做空。
*   **入场时机**: 结合 **EMA 13/21 均线通道**支撑/压力，配合 **MACD** 动量确认（零轴上方金叉或零轴下方死叉）。
*   **严格风控**: 
    *   **动态止损**: 基于 ATR 波动率，严格控制止损幅度 < 1.5% (对应 10x 杠杆下的 15% 本金回撤)。
    *   **盈亏比**: 目标 1:2。

## 🛠 功能特性

*   **实时监控**: 通过 WebSocket 实时获取 Binance BTC/USDT 合约 K 线数据。
*   **交互式仪表盘**: 基于 Streamlit 的可视化界面。
    *   实时 K 线图与 EMA 均线带。
    *   MACD 动量副图。
    *   关键水平位与交易信号标记（开多/开空）。
    *   **实时策略回测**: 自动计算历史信号的胜率、累计收益率，并回放每一笔交易的止盈/止损结果。
*   **自动落库**: 使用 SQLite (`market_data.db`) 存储行情数据和交易信号，支持 WAL 模式高并发读写。

## 📦 安装与运行

1.  **安装依赖**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **配置环境**:
    复制 `.env.example` 为 `.env` 并配置你的参数（如 API Key, 代理等）。
    ```bash
    cp .env.example .env
    ```

3.  **启动后台监控服务**:
    ```bash
    python src/main.py
    ```
    *负责实时数据采集、策略计算和信号入库。*

4.  **启动可视化仪表盘**:
    ```bash
    python -m streamlit run src/dashboard.py
    ```
    *浏览器访问 http://localhost:8501 查看图表和信号。*

## 📂 项目结构

*   `src/strategy.py`: 核心策略实现 (EMA+MACD+ATR)。
*   `src/dashboard.py`: Streamlit 仪表盘前端。
*   `src/ws_client.py`: WebSocket 客户端。
*   `src/storage.py`: SQLite 数据存储层。
*   `src/main.py`: 系统主入口。
*   `data/`: 存放数据库文件和历史 CSV。

## ⚠️ 风险提示

本项目仅供学习和研究使用。加密货币交易具有极高风险，尤其是使用高倍杠杆时。请严格控制风险，作者不对任何交易损失负责。
