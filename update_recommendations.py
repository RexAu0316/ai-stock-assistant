#!/usr/bin/env python
import os
import sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(__file__))

from app import app
from models import db, RecommendationLog
import data_fetcher

def update_recommendation_performance():
    with app.app_context():
        now = datetime.utcnow()
        logs = RecommendationLog.query.filter(
            (RecommendationLog.price_after_1d == None) | 
            (RecommendationLog.price_after_7d == None)
        ).all()
        
        for log in logs:
            info = data_fetcher.get_stock_info(log.ticker)
            if not info or info.get('note'):
                continue
            current_price = info['current_price']
            days_passed = (now - log.recommended_at).days
            
            if days_passed >= 1 and log.price_after_1d is None:
                log.price_after_1d = current_price
                log.actual_return_1d = (current_price - log.price_at_recommendation) / log.price_at_recommendation
            if days_passed >= 7 and log.price_after_7d is None:
                log.price_after_7d = current_price
                log.actual_return_7d = (current_price - log.price_at_recommendation) / log.price_at_recommendation
        
        db.session.commit()
        print(f"更新了 {len(logs)} 条推荐记录")

if __name__ == '__main__':
    update_recommendation_performance()