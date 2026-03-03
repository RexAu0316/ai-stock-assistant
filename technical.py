import pandas as pd
import data_fetcher  # 使用 data_fetcher 获取历史数据

def get_technical_indicators(ticker):
    try:
        # 使用 data_fetcher 获取历史数据（已支持多源和重试）
        dates, closes = data_fetcher.get_historical_data(ticker, period="2mo")
        if not dates or not closes:
            print(f"⚠️ 无法获取 {ticker} 的历史数据")
            return None
        
        # 创建 DataFrame
        hist = pd.DataFrame({
            'Close': closes
        }, index=pd.to_datetime(dates))
        
        # RSI
        delta = hist['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = round(rsi.iloc[-1], 2) if not pd.isna(rsi.iloc[-1]) else None
        
        # MACD
        exp1 = hist['Close'].ewm(span=12, adjust=False).mean()
        exp2 = hist['Close'].ewm(span=26, adjust=False).mean()
        macd_line = exp1 - exp2
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        macd_histogram = macd_line - signal_line
        
        current_macd = round(macd_line.iloc[-1], 2) if not pd.isna(macd_line.iloc[-1]) else None
        current_signal = round(signal_line.iloc[-1], 2) if not pd.isna(signal_line.iloc[-1]) else None
        current_hist = round(macd_histogram.iloc[-1], 2) if not pd.isna(macd_histogram.iloc[-1]) else None
        
        # MA
        ma20 = hist['Close'].rolling(window=20).mean().iloc[-1]
        ma50 = hist['Close'].rolling(window=50).mean().iloc[-1]
        current_ma20 = round(ma20, 2) if not pd.isna(ma20) else None
        current_ma50 = round(ma50, 2) if not pd.isna(ma50) else None
        
        current_price = hist['Close'].iloc[-1]
        
        explanation = generate_technical_explanation(
            current_price, current_rsi, current_macd, current_signal, current_hist,
            current_ma20, current_ma50
        )
        
        return {
            'ticker': ticker.upper(),
            'rsi': current_rsi,
            'macd': {
                'macd': current_macd,
                'signal': current_signal,
                'histogram': current_hist
            },
            'ma20': current_ma20,
            'ma50': current_ma50,
            'explanation': explanation
        }
    except Exception as e:
        print(f"🔴 技术指标计算失败 ({ticker}): {e}")
        return None

def generate_technical_explanation(price, rsi, macd, signal, hist, ma20, ma50):
    lines = []
    if rsi is not None:
        if rsi > 70:
            lines.append(f"📈 RSI 为 {rsi}，处于超买区域，可能即将回调。")
        elif rsi < 30:
            lines.append(f"📉 RSI 为 {rsi}，处于超卖区域，可能即将反弹。")
        else:
            lines.append(f"➖ RSI 为 {rsi}，处于中性区域。")
    else:
        lines.append("❓ RSI 数据不足。")
    
    if macd is not None and signal is not None:
        if macd > signal:
            lines.append(f"📈 MACD 线 ({macd}) 在信号线 ({signal}) 之上，为买入信号。")
        else:
            lines.append(f"📉 MACD 线 ({macd}) 在信号线 ({signal}) 之下，为卖出信号。")
    else:
        lines.append("❓ MACD 数据不足。")
    
    if ma20 is not None and ma50 is not None:
        if ma20 > ma50:
            lines.append(f"📈 20日均线 ({ma20}) 高于50日均线 ({ma50})，呈多头排列。")
        else:
            lines.append(f"📉 20日均线 ({ma20}) 低于50日均线 ({ma50})，呈空头排列。")
    else:
        lines.append("❓ 移动平均线数据不足。")
    
    if ma20 is not None:
        if price > ma20:
            lines.append(f"💰 当前价格 ({price}) 高于20日均线，短期趋势偏强。")
        else:
            lines.append(f"💰 当前价格 ({price}) 低于20日均线，短期趋势偏弱。")
    
    return " ".join(lines)