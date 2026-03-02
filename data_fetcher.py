import os
import time
import yfinance as yf
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

load_dotenv()

# 各数据源的 API Key
ALPHA_KEY = os.getenv('ALPHA_VANTAGE_KEY')
FINNHUB_KEY = os.getenv('FINNHUB_API_KEY')
TIINGO_KEY = os.getenv('TIINGO_API_KEY')
TWELVEDATA_KEY = os.getenv('TWELVEDATA_API_KEY')
USE_MOCK_DATA = os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'

# 配置 requests 会话，支持重试
session = requests.Session()
retries = Retry(total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
session.mount('https://', HTTPAdapter(max_retries=retries))

# 简单的内存缓存（股票数据，有效期60秒）
_cache = {}
CACHE_TTL = 60

def _get_cached(ticker):
    if ticker in _cache:
        data, timestamp = _cache[ticker]
        if time.time() - timestamp < CACHE_TTL:
            return data
    return None

def _set_cache(ticker, data):
    _cache[ticker] = (data, time.time())

# ---------- Alpha Vantage ----------
def get_stock_info_alpha(ticker):
    if not ALPHA_KEY:
        return None
    url = 'https://www.alphavantage.co/query'
    params = {'function': 'GLOBAL_QUOTE', 'symbol': ticker, 'apikey': ALPHA_KEY}
    try:
        resp = session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        quote = data.get('Global Quote', {})
        if not quote:
            return None
        price = quote.get('05. price')
        if price is None:
            return None
        price = float(price)
        change = float(quote.get('09. change', 0))
        change_percent = float(quote.get('10. change percent', '0%').replace('%', ''))
        return {
            'ticker': ticker.upper(),
            'current_price': round(price, 2),
            'change': round(change, 2),
            'change_percent': round(change_percent, 2),
            'pe_ratio': 'N/A',
            'source': 'Alpha Vantage',
            'note': None
        }
    except Exception as e:
        return None

# ---------- Finnhub ----------
def get_stock_info_finnhub(ticker):
    if not FINNHUB_KEY:
        return None
    url = f'https://finnhub.io/api/v1/quote'
    params = {'symbol': ticker, 'token': FINNHUB_KEY}
    try:
        resp = session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if 'c' not in data or data['c'] == 0:
            return None
        price = data['c']
        change = data['d']
        change_percent = data['dp']
        # Finnhub 的 quote 接口不提供市盈率，可通过另一个接口获取，但暂不实现
        return {
            'ticker': ticker.upper(),
            'current_price': round(price, 2),
            'change': round(change, 2),
            'change_percent': round(change_percent, 2),
            'pe_ratio': 'N/A',
            'source': 'Finnhub',
            'note': None
        }
    except Exception as e:
        return None

# ---------- Tiingo ----------
def get_stock_info_tiingo(ticker):
    if not TIINGO_KEY:
        return None
    url = f'https://api.tiingo.com/iex/{ticker}'
    headers = {'Authorization': f'Token {TIINGO_KEY}'}
    try:
        resp = session.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if not data:
            return None
        # Tiingo 返回数组，取第一个元素
        item = data[0] if isinstance(data, list) else data
        price = item.get('last')
        prev_close = item.get('prevClose')
        if price is None or prev_close is None:
            return None
        change = price - prev_close
        change_percent = (change / prev_close) * 100
        # 市盈率需要从另一个接口获取，暂不实现
        return {
            'ticker': ticker.upper(),
            'current_price': round(price, 2),
            'change': round(change, 2),
            'change_percent': round(change_percent, 2),
            'pe_ratio': 'N/A',
            'source': 'Tiingo',
            'note': None
        }
    except Exception as e:
        return None

# ---------- Twelve Data ----------
def get_stock_info_twelve(ticker):
    if not TWELVEDATA_KEY:
        return None
    url = 'https://api.twelvedata.com/quote'
    params = {'symbol': ticker, 'apikey': TWELVEDATA_KEY}
    try:
        resp = session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get('status') != 'ok' or 'close' not in data:
            return None
        price = float(data['close'])
        change = float(data.get('change', 0))
        change_percent = float(data.get('percent_change', 0))
        pe = data.get('pe')
        if pe is not None:
            try:
                pe = round(float(pe), 2)
            except:
                pe = 'N/A'
        else:
            pe = 'N/A'
        return {
            'ticker': ticker.upper(),
            'current_price': round(price, 2),
            'change': round(change, 2),
            'change_percent': round(change_percent, 2),
            'pe_ratio': pe,
            'source': 'Twelve Data',
            'note': None
        }
    except Exception as e:
        return None

# ---------- yFinance ----------
def get_stock_info_yfinance(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1d", timeout=10)
        if hist.empty:
            return None
        current_price = hist['Close'].iloc[-1]
        open_price = hist['Open'].iloc[-1]
        change = current_price - open_price
        change_percent = (change / open_price) * 100 if open_price else 0
        info = stock.info
        pe_ratio = info.get('trailingPE', 'N/A')
        if pe_ratio and pe_ratio != 'N/A' and isinstance(pe_ratio, (int, float)):
            pe_ratio = round(pe_ratio, 2)
        else:
            pe_ratio = 'N/A'
        return {
            'ticker': ticker.upper(),
            'current_price': round(current_price, 2),
            'change': round(change, 2),
            'change_percent': round(change_percent, 2),
            'pe_ratio': pe_ratio,
            'source': 'Yahoo Finance',
            'note': None
        }
    except Exception as e:
        return None

# ---------- 模拟数据 ----------
def get_stock_info_mock(ticker):
    mock_data = {
        'AAPL': {'price': 175.50, 'change': 1.25, 'change_percent': 0.72, 'pe': 28.5},
        'MSFT': {'price': 380.20, 'change': -0.80, 'change_percent': -0.21, 'pe': 35.2},
        'GOOGL': {'price': 140.30, 'change': 0.90, 'change_percent': 0.65, 'pe': 26.8},
        'TSLA': {'price': 220.10, 'change': -2.50, 'change_percent': -1.12, 'pe': 70.5},
        'JNJ': {'price': 160.40, 'change': 0.30, 'change_percent': 0.19, 'pe': 15.3},
        'KO': {'price': 65.20, 'change': 0.10, 'change_percent': 0.15, 'pe': 24.1},
        'PG': {'price': 155.80, 'change': -0.20, 'change_percent': -0.13, 'pe': 26.0},
        'WMT': {'price': 168.90, 'change': 0.45, 'change_percent': 0.27, 'pe': 30.2},
        'NVDA': {'price': 890.00, 'change': 12.00, 'change_percent': 1.37, 'pe': 75.0},
        'SHOP': {'price': 75.60, 'change': -1.10, 'change_percent': -1.43, 'pe': None},
    }
    default = {'price': 150.00, 'change': 0.50, 'change_percent': 0.33, 'pe': 25.5}
    data = mock_data.get(ticker.upper(), default)
    return {
        'ticker': ticker.upper(),
        'current_price': data['price'],
        'change': data['change'],
        'change_percent': round(data['change_percent'], 2),
        'pe_ratio': data['pe'] if data['pe'] else 'N/A',
        'source': 'Mock',
        'note': '模拟数据（开发模式）'
    }

# ---------- 主函数 ----------
def get_stock_info(ticker):
    ticker = ticker.upper().strip()
    if USE_MOCK_DATA:
        return get_stock_info_mock(ticker)
    
    cached = _get_cached(ticker)
    if cached:
        return cached
    
    # 按顺序尝试各个数据源
    sources = [
        get_stock_info_alpha,
        get_stock_info_finnhub,
        get_stock_info_tiingo,
        get_stock_info_twelve,
        get_stock_info_yfinance
    ]
    
    info = None
    for source_func in sources:
        info = source_func(ticker)
        if info:
            print(f"✅ {info['source']} 获取成功 for {ticker}")
            break
    
    if not info:
        print(f"⚠️ 所有数据源失败，使用模拟数据 for {ticker}")
        info = get_stock_info_mock(ticker)
        info['note'] = '模拟数据（所有数据源不可用）'
    
    _set_cache(ticker, info)
    return info

def get_historical_data(ticker, period="1mo"):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        dates = hist.index.strftime('%Y-%m-%d').tolist()
        closes = hist['Close'].round(2).tolist()
        return dates, closes
    except Exception as e:
        return [], []