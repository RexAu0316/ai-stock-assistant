# qa_bot.py
import re
from difflib import get_close_matches

class QABot:
    def __init__(self):
        # 问题库（问题关键词 / 模式 -> 回答）
        self.faq = [
            {
                "patterns": ["什么是股票", "股票是什么", "stock", "equity"],
                "answer": "📘 股票代表一家公司的部分所有权。买入股票意味着你成为该公司的股东，可分享公司利润（分红）和资产增值。"
            },
            {
                "patterns": ["怎么买股票", "如何买股票", "如何开始投资", "新手怎么开始"],
                "answer": "💡 新手建议：1) 学习基础知识（本平台学习中心）；2) 使用模拟交易练习（本平台提供 $10,000 虚拟资金）；3) 从 ETF 或蓝筹股开始；4) 设置止损，避免情绪化交易。"
            },
            {
                "patterns": ["什么是市盈率", "pe", "P/E"],
                "answer": "📊 市盈率 = 股价 ÷ 每股收益。它反映市场对公司未来盈利的预期。通常低 PE 可能被低估，高 PE 可能高估，但需结合行业对比。"
            },
            {
                "patterns": ["什么是RSI", "RSI指标", "相对强弱指数"],
                "answer": "📈 RSI（相对强弱指数）范围 0-100。通常 RSI > 70 表示超买（可能下跌），RSI < 30 表示超卖（可能上涨）。"
            },
            {
                "patterns": ["什么是MACD", "MACD指标"],
                "answer": "📉 MACD 由快线、慢线和柱状图组成。快线上穿慢线为「金叉」（买入信号），下穿为「死叉」（卖出信号）。"
            },
            {
                "patterns": ["模拟交易怎么用", "纸交易", "虚拟交易"],
                "answer": "🎮 在「模拟交易」页面，输入股票代码和数量，点击买入/卖出即可。初始资金 $10,000，实时市场价格，无风险练习。"
            },
            {
                "patterns": ["怎么查看推荐", "AI推荐", "个性化推荐"],
                "answer": "🤖 完成风险问卷后，首页「为您推荐」板块会显示适合您风险偏好的股票，每条推荐附置信度和理由。"
            },
            {
                "patterns": ["什么是回测", "回测是什么", "backtest"],
                "answer": "⏪ 回测是用历史数据测试交易策略的效果。在「回测」页面可以模拟 AI 推荐策略在过去一年的表现，查看总收益、夏普比率等。"
            },
            {
                "patterns": ["市场新闻怎么看", "新闻分析", "情感分析"],
                "answer": "📰 首页「财经要闻」展示最新新闻。每只股票查询时会显示新闻情感分数（正面/负面），由 FinBERT AI 分析得出。"
            },
            {
                "patterns": ["什么是上证指数", "标普500", "指数"],
                "answer": "🌍 常见指数：标普500（美国大盘股）、纳斯达克100（科技股）、上证指数（中国A股）。本平台主要支持美股。"
            },
            {
                "patterns": ["怎么控制风险", "风险管理", "止损"],
                "answer": "⚠️ 风险控制方法：分散投资（不同行业）、设置止损线（如 -5% 卖出）、避免杠杆、长期投资优于短期投机。"
            },
            {
                "patterns": ["AI 推荐靠谱吗", "置信度", "准确率"],
                "answer": "📊 AI 推荐基于历史数据和新闻情感，有置信度评分。在「个人中心」可查看 AI 推荐的历史准确率（1天/7天后上涨比例）。仅供参考，不构成投资建议。"
            },
            {
                "patterns": ["谢谢", "感谢", "thanks"],
                "answer": "😊 不客气！投资路上 AI 助手会一直陪着你。有任何问题随时问我。"
            },
            {
                "patterns": ["你好", "hello", "hi", "在吗"],
                "answer": "👋 你好！我是 AI 投资助手。你可以问我股票知识、平台用法或市场看法。"
            }
        ]
        # 所有关键词扁平化用于快速匹配
        self.all_keywords = []
        for item in self.faq:
            self.all_keywords.extend(item["patterns"])

    def get_answer(self, user_input):
        """返回回答和匹配度（用于调试）"""
        user_input = user_input.lower().strip()
        # 先尝试完全匹配关键词
        for item in self.faq:
            for pattern in item["patterns"]:
                if pattern in user_input:
                    return item["answer"]
        # 模糊匹配（使用 difflib 找到最接近的关键词）
        matches = get_close_matches(user_input, self.all_keywords, n=1, cutoff=0.6)
        if matches:
            matched_pattern = matches[0]
            for item in self.faq:
                if matched_pattern in item["patterns"]:
                    return item["answer"]
        # 无匹配时返回默认回答 + 建议
        return "🤔 我暂时还不会回答这个问题。你可以试试问：\n• 什么是市盈率？\n• 怎么买股票？\n• 模拟交易怎么用？\n• AI 推荐靠谱吗？"

# 全局单例
qa_bot = QABot()