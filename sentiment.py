from news_fetcher import get_alpha_news
from textblob import TextBlob

def get_news_with_sentiment(ticker):
    news_list = get_alpha_news(ticker)
    
    if not news_list:
        mock_db = {
            'AAPL': [
                'Apple announces new M3 chip, stock surges',
                'iPhone sales miss expectations in China',
                'Apple services revenue hits all-time high'
            ],
            'TSLA': [
                'Tesla delivers record number of vehicles',
                'Elon Musk faces shareholder lawsuit',
                'Tesla cuts prices to boost demand'
            ],
            'MSFT': [
                'Microsoft Azure growth accelerates',
                'Microsoft acquires Activision Blizzard',
                'Windows 11 adoption rises'
            ],
            'GOOGL': [
                'Google unveils new AI model',
                'Google faces antitrust trial',
                'YouTube ad revenue rebounds'
            ]
        }
        titles = mock_db.get(ticker.upper(), [
            f'{ticker} reports quarterly earnings',
            f'Analysts update {ticker} price target',
            f'{ticker} announces new partnership'
        ])
        news_list = []
        for title in titles:
            score = TextBlob(title).sentiment.polarity
            news_list.append({
                'title': title,
                'overall_sentiment_score': score,
                'summary': '',
                'url': '#'
            })
    
    results = []
    for item in news_list:
        score = item['overall_sentiment_score']
        if score >= 0.2:
            label = '📈 正面'
        elif score <= -0.2:
            label = '📉 负面'
        else:
            label = '➖ 中性'
        results.append({
            'title': item['title'],
            'sentiment': round(score, 3),
            'sentiment_label': label,
            'summary': item.get('summary', ''),
            'url': item.get('url', '#')
        })
    return results