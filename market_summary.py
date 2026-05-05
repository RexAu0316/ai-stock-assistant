# market_summary.py
from news_fetcher import get_market_news
import data_fetcher
import sentiment

# 跟踪的重点股票（覆盖不同板块）
KEY_TICKERS = ['SPY', 'AAPL', 'MSFT', 'TSLA', 'JNJ', 'NVDA']

def generate_market_summary():
    """生成一段简洁的中文市场摘要"""
    # 1. 获取市场新闻并计算整体情感
    news_list = get_market_news(limit=10)  # 获取10条新闻
    sentiment_scores = []
    for news in news_list:
        # 使用您现有的 sentiment 模块分析每条新闻标题
        score = sentiment.get_sentiment_from_text(news['title'])
        sentiment_scores.append(score)
    if sentiment_scores:
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
        if avg_sentiment > 0.2:
            sentiment_text = "积极"
            sentiment_desc = "市场情绪偏向乐观，正面消息较多。"
        elif avg_sentiment < -0.2:
            sentiment_text = "谨慎"
            sentiment_desc = "市场情绪偏向谨慎，负面新闻占比较高。"
        else:
            sentiment_text = "中性"
            sentiment_desc = "市场情绪平稳，无明显偏向。"
    else:
        sentiment_text = "未知"
        sentiment_desc = "未能获取足够新闻数据。"

    # 2. 获取重点股票表现
    ticker_performance = []
    overall_change = 0
    count = 0
    for ticker in KEY_TICKERS:
        info = data_fetcher.get_stock_info(ticker)
        if info and 'change_percent' in info:
            change_pct = info['change_percent']
            ticker_performance.append((ticker, change_pct))
            overall_change += change_pct
            count += 1
    if count > 0:
        avg_change = overall_change / count
        if avg_change > 0.5:
            market_trend = f"主要股票普遍上涨，平均涨幅 {avg_change:.1f}%。"
        elif avg_change < -0.5:
            market_trend = f"主要股票普遍下跌，平均跌幅 {abs(avg_change):.1f}%。"
        else:
            market_trend = "主要股票涨跌互现，市场震荡。"
    else:
        market_trend = "无法获取主要股票数据。"

    # 3. 找出表现最强和最弱的股票
    if ticker_performance:
        ticker_performance.sort(key=lambda x: x[1], reverse=True)
        best = ticker_performance[0]
        worst = ticker_performance[-1]
        top_info = f"涨幅领先：{best[0]} {best[1]:+.1f}%；"
        bottom_info = f"表现较弱：{worst[0]} {worst[1]:+.1f}%。"
    else:
        top_info = bottom_info = ""

    # 4. 附加一句话建议（基于情感和趋势）
    if avg_sentiment > 0.2 and avg_change > 0:
        advice = "建议可关注成长性较好的科技股和消费板块。"
    elif avg_sentiment < -0.2 and avg_change < 0:
        advice = "建议保持谨慎，适当减少仓位或关注防御性板块（如医疗、必需消费）。"
    else:
        advice = "建议结合个股技术指标和自身风险偏好操作。"

    summary = f"""📊 **今日市场摘要**（{__import__('datetime').datetime.now().strftime('%Y-%m-%d')}）
💭 整体情感：{sentiment_text}。{sentiment_desc}
📈 市场走势：{market_trend} {top_info} {bottom_info}
💡 小贴士：{advice}
⚠️ 以上内容由 AI 生成，仅供参考，不构成投资建议。"""
    return summary