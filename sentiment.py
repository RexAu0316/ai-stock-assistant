from news_fetcher import get_alpha_news
import importlib.util

# ---------- FinBERT 集成 ----------
# 尝试导入 FinBERT，如果失败则降级到 TextBlob
finbert_available = importlib.util.find_spec("transformers") is not None
if finbert_available:
    try:
        from finbert_sentiment import finbert_sentiment
        print("✅ FinBERT 已加载，将使用深度学习情感分析")
    except Exception as e:
        finbert_available = False
        print(f"⚠️ FinBERT 导入失败，降级到 TextBlob: {e}")
else:
    from textblob import TextBlob
    print("ℹ️ transformers 未安装，使用 TextBlob 作为情感分析引擎")

def get_sentiment_from_text(text):
    """统一的情感分析接口，优先使用 FinBERT，降级使用 TextBlob"""
    if finbert_available:
        try:
            result = finbert_sentiment(text)
            return result['score']  # FinBERT 返回 -1 到 1 之间的分数
        except Exception as e:
            print(f"FinBERT 分析失败，降级到 TextBlob: {e}")
            # 降级
            blob = TextBlob(text)
            return blob.sentiment.polarity
    else:
        blob = TextBlob(text)
        return blob.sentiment.polarity

def get_news_with_sentiment(ticker):
    """获取新闻并计算情感分数（FinBERT 优先）"""
    news_list = get_alpha_news(ticker)
    
    # 如果没有真实新闻，使用模拟新闻（保持原有逻辑，但用 FinBERT/TextBlob 分析）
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
            score = get_sentiment_from_text(title)
            news_list.append({
                'title': title,
                'overall_sentiment_score': score,
                'summary': '',
                'url': '#'
            })
    
    # 处理结果（无论真实还是模拟新闻）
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