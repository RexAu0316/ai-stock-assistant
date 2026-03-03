import os
import requests
from dotenv import load_dotenv

load_dotenv()

ALPHA_KEY = os.getenv('ALPHA_VANTAGE_KEY')

def get_alpha_news(ticker, limit=5):
    """从 Alpha Vantage 获取特定股票的新闻"""
    if not ALPHA_KEY:
        return []
    url = 'https://www.alphavantage.co/query'
    params = {
        'function': 'NEWS_SENTIMENT',
        'tickers': ticker,
        'apikey': ALPHA_KEY,
        'limit': limit
    }
    try:
        resp = requests.get(url, params=params, timeout=5)
        data = resp.json()
        articles = data.get('feed', [])
        results = []
        for art in articles[:limit]:
            results.append({
                'title': art['title'],
                'summary': art.get('summary', ''),
                'url': art['url'],
                'published': art['time_published'],
                'overall_sentiment_score': float(art.get('overall_sentiment_score', 0))
            })
        return results
    except Exception as e:
        return []

def get_market_news(limit=5):
    """获取市场整体新闻（不指定股票）"""
    if not ALPHA_KEY:
        return []
    url = 'https://www.alphavantage.co/query'
    params = {
        'function': 'NEWS_SENTIMENT',
        'topics': 'financial_markets',  # 可选主题
        'apikey': ALPHA_KEY,
        'limit': limit
    }
    try:
        resp = requests.get(url, params=params, timeout=5)
        data = resp.json()
        articles = data.get('feed', [])
        results = []
        for art in articles[:limit]:
            results.append({
                'title': art['title'],
                'summary': art.get('summary', ''),
                'url': art['url'],
                'published': art['time_published'],
                'source': 'Alpha Vantage'
            })
        return results
    except Exception as e:
        return []

def fetch_news_for_ticker(ticker, limit=5):
    """获取指定股票的新闻列表（简化格式，用于查询页面）"""
    news_items = []
    alpha_news = get_alpha_news(ticker, limit)
    if alpha_news:
        for item in alpha_news:
            news_items.append({
                'title': item['title'],
                'summary': item['summary'],
                'url': item['url'],
                'published': item['published'],
                'source': 'Alpha Vantage'
            })
        return news_items
    return []