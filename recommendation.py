import data_fetcher
import sentiment
import collaborative_filtering

STOCK_POOL = {
    # 低波动性
    'JNJ': {'name': 'Johnson & Johnson', 'sector': 'Healthcare', 'volatility': 'low'},
    'KO': {'name': 'Coca-Cola', 'sector': 'Consumer Staples', 'volatility': 'low'},
    'PG': {'name': 'Procter & Gamble', 'sector': 'Consumer Staples', 'volatility': 'low'},
    'WMT': {'name': 'Walmart', 'sector': 'Consumer Defensive', 'volatility': 'low'},
    'PEP': {'name': 'PepsiCo', 'sector': 'Consumer Staples', 'volatility': 'low'},
    'MCD': {'name': 'McDonald\'s', 'sector': 'Consumer Cyclical', 'volatility': 'low'},
    'ABT': {'name': 'Abbott Laboratories', 'sector': 'Healthcare', 'volatility': 'low'},
    # 中波动性
    'AAPL': {'name': 'Apple', 'sector': 'Technology', 'volatility': 'medium'},
    'MSFT': {'name': 'Microsoft', 'sector': 'Technology', 'volatility': 'medium'},
    'V': {'name': 'Visa', 'sector': 'Financial', 'volatility': 'medium'},
    'JPM': {'name': 'JPMorgan Chase', 'sector': 'Financial', 'volatility': 'medium'},
    'NFLX': {'name': 'Netflix', 'sector': 'Communication Services', 'volatility': 'medium'},
    'ADBE': {'name': 'Adobe', 'sector': 'Technology', 'volatility': 'medium'},
    'CRM': {'name': 'Salesforce', 'sector': 'Technology', 'volatility': 'medium'},
    'TXN': {'name': 'Texas Instruments', 'sector': 'Technology', 'volatility': 'medium'},
    # 高波动性
    'TSLA': {'name': 'Tesla', 'sector': 'Consumer Cyclical', 'volatility': 'high'},
    'NVDA': {'name': 'NVIDIA', 'sector': 'Technology', 'volatility': 'high'},
    'MRNA': {'name': 'Moderna', 'sector': 'Healthcare', 'volatility': 'high'},
    'SHOP': {'name': 'Shopify', 'sector': 'Technology', 'volatility': 'high'},
    'AMD': {'name': 'Advanced Micro Devices', 'sector': 'Technology', 'volatility': 'high'},
    'UBER': {'name': 'Uber Technologies', 'sector': 'Technology', 'volatility': 'high'},
    'COIN': {'name': 'Coinbase', 'sector': 'Financial', 'volatility': 'high'},
}

def get_stocks_by_risk(risk_tolerance):
    if risk_tolerance == 'conservative':
        return [t for t, a in STOCK_POOL.items() if a['volatility'] == 'low']
    elif risk_tolerance == 'aggressive':
        return [t for t, a in STOCK_POOL.items() if a['volatility'] == 'high']
    else:
        return [t for t, a in STOCK_POOL.items() if a['volatility'] == 'medium']

def get_sentiment_label(score):
    if score >= 0.2:
        return '📈 正面'
    elif score <= -0.2:
        return '📉 负面'
    return '➖ 中性'

def generate_reason(ticker, stock_info, sentiment_score, user):
    risk_map = {'conservative': '保守型', 'moderate': '稳健型', 'aggressive': '进取型'}
    risk_text = risk_map.get(user.risk_tolerance, '稳健型')
    sentiment_text = '积极' if sentiment_score >= 0.2 else ('消极' if sentiment_score <= -0.2 else '中性')
    attrs = STOCK_POOL[ticker]
    reason = f"根据您的{risk_text}风险偏好，推荐关注{attrs['sector']}板块的{attrs['name']}。"
    reason += f"近期新闻情感{sentiment_text}（{round(sentiment_score,2)}），"
    if stock_info['pe_ratio'] != 'N/A':
        reason += f"市盈率为{stock_info['pe_ratio']}。"
    else:
        reason += "适合您的投资组合。"
    return reason

def get_recommendations(user, limit=5):
    risk = user.risk_tolerance if user.risk_tolerance else 'moderate'
    tickers = get_stocks_by_risk(risk)[:limit]
    recs = []
    for ticker in tickers:
        stock_info = data_fetcher.get_stock_info(ticker)
        if not stock_info:
            continue
        news = sentiment.get_news_with_sentiment(ticker)
        avg_sentiment = sum(n['sentiment'] for n in news) / len(news) if news else 0

        confidence = 0.5
        sent_boost = 0.2 if abs(avg_sentiment) > 0.2 else 0
        pe_boost = 0
        pe = stock_info.get('pe_ratio')
        if pe != 'N/A' and isinstance(pe, (int, float)) and 5 < pe < 50:
            pe_boost = 0.1
        confidence += sent_boost + pe_boost
        confidence = min(1.0, max(0.0, confidence))

        confidence_breakdown = {
            'base': 0.5,
            'sentiment': sent_boost,
            'pe': pe_boost
        }

        detailed = {
            'risk_profile': risk,
            'sentiment_score': round(avg_sentiment, 2),
            'sentiment_trend': '上升' if avg_sentiment > 0.1 else ('下降' if avg_sentiment < -0.1 else '平稳'),
            'pe_value': pe if pe != 'N/A' else '暂无',
            'pe_analysis': '合理' if (pe != 'N/A' and 10 < pe < 30) else ('偏高' if pe != 'N/A' and pe > 30 else ('偏低' if pe != 'N/A' and pe < 10 else '未知')),
            'sector': STOCK_POOL[ticker]['sector'],
            'volatility': STOCK_POOL[ticker]['volatility']
        }

        recs.append({
            'ticker': ticker,
            'name': STOCK_POOL[ticker]['name'],
            'sector': STOCK_POOL[ticker]['sector'],
            'current_price': stock_info['current_price'],
            'change': stock_info['change'],
            'change_percent': stock_info['change_percent'],
            'pe_ratio': stock_info['pe_ratio'],
            'avg_sentiment': round(avg_sentiment, 3),
            'sentiment_label': get_sentiment_label(avg_sentiment),
            'confidence': round(confidence, 2),
            'confidence_breakdown': confidence_breakdown,
            'reason': generate_reason(ticker, stock_info, avg_sentiment, user) + f" 置信度{round(confidence*100)}%。",
            'detailed': detailed,
            'note': stock_info.get('note')
        })

    cf_tickers = collaborative_filtering.get_collaborative_recommendations(user, top_n=2)
    for ticker in cf_tickers:
        if ticker not in [r['ticker'] for r in recs] and ticker in STOCK_POOL:
            stock_info = data_fetcher.get_stock_info(ticker)
            if stock_info:
                recs.append({
                    'ticker': ticker,
                    'name': STOCK_POOL[ticker]['name'],
                    'sector': STOCK_POOL[ticker]['sector'],
                    'current_price': stock_info['current_price'],
                    'change': stock_info['change'],
                    'change_percent': stock_info['change_percent'],
                    'pe_ratio': stock_info['pe_ratio'],
                    'avg_sentiment': 0,
                    'sentiment_label': '➖ 中性',
                    'confidence': 0.4,
                    'confidence_breakdown': {'base': 0.4, 'sentiment': 0, 'pe': 0},
                    'reason': '其他与您相似的用户也关注此股票。',
                    'detailed': {},
                    'note': stock_info.get('note')
                })
    return recs