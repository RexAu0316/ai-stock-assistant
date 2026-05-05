import os
import yfinance as yf
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from models import db, User, Portfolio, Transaction, Watchlist, RecommendationLog
import data_fetcher
import sentiment
import recommendation
import technical
from news_fetcher import fetch_news_for_ticker, get_market_news
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import atexit
import numpy as np
from market_summary import generate_market_summary

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ---------- 页面路由 ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/trade')
@login_required
def trade_page():
    return render_template('trade.html')

@app.route('/watchlist')
@login_required
def watchlist_page():
    return render_template('watchlist.html')

@app.route('/learn')
@login_required
def learn_page():
    return render_template('learn.html')

@app.route('/compare')
@login_required
def compare_page():
    return render_template('compare.html')

@app.route('/quiz')
@login_required
def quiz_page():
    return render_template('quiz.html')

@app.route('/backtest')
@login_required
def backtest_page():
    return render_template('backtest.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('profile'))
        flash('用户名或密码错误')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
            return redirect(url_for('register'))
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password)
        )
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('questionnaire'))
    return render_template('register.html')

@app.route('/api/market-summary')
def market_summary_api():
    summary = generate_market_summary()
    return jsonify({'summary': summary})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/questionnaire')
@login_required
def questionnaire():
    return render_template('questionnaire.html')

@app.route('/save_profile', methods=['POST'])
@login_required
def save_profile():
    current_user.experience = request.form.get('experience')
    current_user.investment_goal = request.form.get('goal')
    current_user.risk_tolerance = request.form.get('risk')
    db.session.commit()
    flash('风险画像已保存')
    return redirect(url_for('profile'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=current_user)

# ---------- API 路由 ----------
@app.route('/api/stock/<ticker>')
def stock_api(ticker):
    info = data_fetcher.get_stock_info(ticker)
    if info is None:
        return jsonify({
            'ticker': ticker.upper(),
            'current_price': 150.00,
            'change': 0.00,
            'change_percent': 0.00,
            'pe_ratio': 'N/A',
            'note': '使用模拟数据（网络或API不可用）'
        })
    return jsonify(info)

@app.route('/api/sentiment/<ticker>')
def sentiment_api(ticker):
    news = sentiment.get_news_with_sentiment(ticker)
    avg_score = sum(item['sentiment'] for item in news) / len(news) if news else 0
    return jsonify({
        'ticker': ticker.upper(),
        'news': news,
        'average_sentiment': round(avg_score, 3)
    })

@app.route('/api/technical/<ticker>')
def technical_api(ticker):
    indicators = technical.get_technical_indicators(ticker)
    if indicators is None:
        return jsonify({'error': '无法获取技术指标'}), 400
    return jsonify(indicators)

@app.route('/api/news/<ticker>')
def news_api(ticker):
    news = fetch_news_for_ticker(ticker, limit=5)
    return jsonify({
        'ticker': ticker.upper(),
        'news': news
    })

@app.route('/api/market-news')
def market_news_api():
    news = get_market_news(limit=5)
    return jsonify({'news': news})

@app.route('/api/recommendations')
@login_required
def recommendations_api():
    recs = recommendation.get_recommendations(current_user, limit=5)
    try:
        log_recommendations(current_user, recs)
    except Exception as e:
        print(f"记录推荐日志失败: {e}")
    return jsonify(recs)

@app.route('/api/portfolio')
@login_required
def get_portfolio():
    portfolio = current_user.portfolio
    if not portfolio:
        portfolio = Portfolio(user_id=current_user.id)
        db.session.add(portfolio)
        db.session.commit()
    
    transactions = Transaction.query.filter_by(user_id=current_user.id).all()
    holdings = {}
    for t in transactions:
        holdings[t.ticker] = holdings.get(t.ticker, 0) + t.shares
    
    total_value = portfolio.cash_balance
    holdings_detail = []
    for ticker, shares in holdings.items():
        if shares == 0:
            continue
        stock_info = data_fetcher.get_stock_info(ticker)
        current_price = stock_info['current_price']
        value = shares * current_price
        total_value += value
        
        trans_for_ticker = Transaction.query.filter_by(user_id=current_user.id, ticker=ticker).all()
        total_cost = sum(t.shares * t.price for t in trans_for_ticker if t.shares > 0)
        total_shares_bought = sum(t.shares for t in trans_for_ticker if t.shares > 0)
        avg_price = total_cost / total_shares_bought if total_shares_bought > 0 else 0
        
        holdings_detail.append({
            'ticker': ticker,
            'shares': shares,
            'avg_price': round(avg_price, 2),
            'current_price': current_price,
            'value': round(value, 2),
            'profit_loss': round(value - (shares * avg_price), 2)
        })
    
    return jsonify({
        'cash': round(portfolio.cash_balance, 2),
        'holdings': holdings_detail,
        'total_value': round(total_value, 2)
    })

@app.route('/api/transactions')
@login_required
def get_transactions():
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
                     .order_by(Transaction.timestamp.desc()).limit(50).all()
    result = []
    for t in transactions:
        result.append({
            'ticker': t.ticker,
            'shares': abs(t.shares),
            'price': t.price,
            'timestamp': t.timestamp.strftime('%Y-%m-%d %H:%M'),
            'type': '买入' if t.shares > 0 else '卖出'
        })
    return jsonify(result)

@app.route('/api/trade', methods=['POST'])
@login_required
def trade():
    data = request.get_json()
    ticker = data.get('ticker', '').upper()
    shares = int(data.get('shares', 0))
    action = data.get('action')
    
    if not ticker or shares <= 0:
        return jsonify({'error': '无效的参数'}), 400
    
    stock_info = data_fetcher.get_stock_info(ticker)
    if not stock_info or stock_info.get('note'):
        return jsonify({'error': '无法获取股票价格'}), 400
    price = stock_info['current_price']
    
    portfolio = current_user.portfolio
    if not portfolio:
        portfolio = Portfolio(user_id=current_user.id)
        db.session.add(portfolio)
        db.session.commit()
    
    cost = shares * price
    if action == 'buy':
        if portfolio.cash_balance < cost:
            return jsonify({'error': '现金不足'}), 400
        portfolio.cash_balance -= cost
        transaction = Transaction(user_id=current_user.id, ticker=ticker, shares=shares, price=price)
    elif action == 'sell':
        transactions = Transaction.query.filter_by(user_id=current_user.id, ticker=ticker).all()
        held = sum(t.shares for t in transactions)
        if held < shares:
            return jsonify({'error': '持有数量不足'}), 400
        portfolio.cash_balance += cost
        transaction = Transaction(user_id=current_user.id, ticker=ticker, shares=-shares, price=price)
    else:
        return jsonify({'error': '未知操作'}), 400
    
    db.session.add(transaction)
    db.session.commit()
    return jsonify({'message': f'{action} {shares} 股 {ticker} 成功', 'cash': round(portfolio.cash_balance, 2)})

    
@app.route('/api/add_funds', methods=['POST'])
@login_required
def add_funds():
    """用户增加虚拟现金"""
    data = request.get_json()
    amount = data.get('amount', 0)
    try:
        amount = float(amount)
    except:
        return jsonify({'error': '金额必须是数字'}), 400
    if amount <= 0:
        return jsonify({'error': '增加金额必须大于 0'}), 400
    if amount > 10000:
        return jsonify({'error': '单次增加金额不能超过 $10,000'}), 400
    portfolio = current_user.portfolio
    if not portfolio:
        portfolio = Portfolio(user_id=current_user.id, cash_balance=10000.00)
        db.session.add(portfolio)
    portfolio.cash_balance += amount
    db.session.commit()
    return jsonify({
        'success': True,
        'new_cash': round(portfolio.cash_balance, 2),
        'message': f'成功增加 ${amount:.2f}，当前现金余额 ${portfolio.cash_balance:.2f}'
    })
# ---------- 自选股 API ----------
@app.route('/api/watchlist', methods=['GET'])
@login_required
def get_watchlist():
    items = Watchlist.query.filter_by(user_id=current_user.id).all()
    tickers = [item.ticker for item in items]
    data = []
    for ticker in tickers:
        info = data_fetcher.get_stock_info(ticker)
        if info:
            data.append({
                'ticker': ticker,
                'current_price': info['current_price'],
                'change': info['change'],
                'change_percent': info['change_percent'],
                'note': info.get('note')
            })
    return jsonify(data)

@app.route('/api/watchlist/add', methods=['POST'])
@login_required
def add_watchlist():
    ticker = request.json.get('ticker', '').upper()
    if not ticker:
        return jsonify({'error': '股票代码不能为空'}), 400
    existing = Watchlist.query.filter_by(user_id=current_user.id, ticker=ticker).first()
    if existing:
        return jsonify({'error': '已在自选股中'}), 400
    item = Watchlist(user_id=current_user.id, ticker=ticker)
    db.session.add(item)
    db.session.commit()
    return jsonify({'message': f'{ticker} 已加入自选股'})

@app.route('/api/watchlist/remove', methods=['POST'])
@login_required
def remove_watchlist():
    ticker = request.json.get('ticker', '').upper()
    item = Watchlist.query.filter_by(user_id=current_user.id, ticker=ticker).first()
    if not item:
        return jsonify({'error': '不在自选股中'}), 400
    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': f'{ticker} 已从自选股移除'})

# ---------- 比较分析 API ----------
@app.route('/api/compare', methods=['POST'])
def compare_stocks():
    data = request.get_json()
    tickers = data.get('tickers', [])
    if not tickers:
        return jsonify({'error': '请提供股票代码'}), 400
    
    results = []
    for ticker in tickers:
        ticker = ticker.strip().upper()
        stock_info = data_fetcher.get_stock_info(ticker)
        if not stock_info:
            continue
        sentiment_news = sentiment.get_news_with_sentiment(ticker)
        avg_sentiment = sum(n['sentiment'] for n in sentiment_news) / len(sentiment_news) if sentiment_news else 0
        technical_indicators = technical.get_technical_indicators(ticker)
        
        results.append({
            'ticker': ticker,
            'name': recommendation.STOCK_POOL.get(ticker, {}).get('name', ticker),
            'price': stock_info['current_price'],
            'change': stock_info['change'],
            'change_percent': stock_info['change_percent'],
            'pe_ratio': stock_info['pe_ratio'],
            'sentiment': round(avg_sentiment, 3),
            'rsi': technical_indicators.get('rsi') if technical_indicators else None,
            'macd': technical_indicators.get('macd', {}).get('macd') if technical_indicators else None,
            'ma20': technical_indicators.get('ma20') if technical_indicators else None,
            'note': stock_info.get('note')
        })
    
    return jsonify(results)

# ---------- AI 表现追踪 API ----------
def log_recommendations(user, recommendations):
    for rec in recommendations:
        existing = RecommendationLog.query.filter_by(
            user_id=user.id, 
            ticker=rec['ticker']
        ).filter(RecommendationLog.recommended_at >= datetime.utcnow() - timedelta(hours=24)).first()
        if existing:
            continue
        log = RecommendationLog(
            user_id=user.id,
            ticker=rec['ticker'],
            confidence=rec['confidence'],
            price_at_recommendation=rec['current_price']
        )
        db.session.add(log)
    db.session.commit()

@app.route('/api/ai/stats')
@login_required
def ai_stats():
    logs = RecommendationLog.query.filter_by(user_id=current_user.id).all()
    total = len(logs)
    if total == 0:
        return jsonify({
            'total_recommendations': 0,
            'accuracy_1d': 0,
            'accuracy_7d': 0,
            'avg_confidence': 0
        })
    
    correct_1d = sum(1 for log in logs if log.actual_return_1d is not None and log.actual_return_1d > 0)
    correct_7d = sum(1 for log in logs if log.actual_return_7d is not None and log.actual_return_7d > 0)
    total_1d = sum(1 for log in logs if log.actual_return_1d is not None)
    total_7d = sum(1 for log in logs if log.actual_return_7d is not None)
    
    avg_conf = sum(log.confidence for log in logs) / total
    
    return jsonify({
        'total_recommendations': total,
        'accuracy_1d': correct_1d / total_1d if total_1d > 0 else 0,
        'accuracy_7d': correct_7d / total_7d if total_7d > 0 else 0,
        'avg_confidence': avg_conf
    })

@app.route('/api/historical/<ticker>')
def historical_api(ticker):
    interval = request.args.get('interval', '1d')
    period = request.args.get('period', '1mo')
    dates, closes = data_fetcher.get_historical_data(ticker, period=period, interval=interval)
    return jsonify({
        'ticker': ticker.upper(),
        'dates': dates,
        'closes': closes,
        'interval': interval
    })

# ---------- 测验 API ----------
@app.route('/api/quiz/score', methods=['POST'])
@login_required
def quiz_score_api():
    data = request.get_json()
    print(f"用户 {current_user.username} 测验得分: {data.get('score')}/{data.get('total')}")
    return jsonify({'status': 'ok'})

# ---------- 增强回测 API ----------
@app.route('/api/backtest')
@login_required
def backtest_api():
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    hold_days = int(request.args.get('hold_days', 1))
    benchmark = request.args.get('benchmark', 'SPY')
    
    if not start_str or not end_str:
        return jsonify({'error': '请提供起止日期'}), 400
    if hold_days < 1 or hold_days > 30:
        return jsonify({'error': '持有天数必须在1~30之间'}), 400
    
    start = datetime.strptime(start_str, '%Y-%m-%d')
    end = datetime.strptime(end_str, '%Y-%m-%d')
    
    # 生成交易日列表
    date_list = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            date_list.append(current)
        current += timedelta(days=1)
    
    # 策略净值
    equity = 10000
    equity_curve = [equity]
    dates_log = []
    trades = []
    risk = current_user.risk_tolerance if current_user.risk_tolerance else 'moderate'
    
    # 预加载所有股票池的历史数据（加速）
    all_tickers = list(recommendation.STOCK_POOL.keys())
    historical_data_cache = {}
    for tkr in all_tickers:
        hist_dates, hist_closes = data_fetcher.get_historical_data(tkr, period="2y", interval="1d")
        historical_data_cache[tkr] = (hist_dates, hist_closes)
    
    for i, trade_date in enumerate(date_list[:-hold_days]):
        # 获取当日推荐的股票（根据风险）
        tickers = []
        for t, attr in recommendation.STOCK_POOL.items():
            if (risk == 'conservative' and attr['volatility'] == 'low') or \
               (risk == 'aggressive' and attr['volatility'] == 'high') or \
               (risk == 'moderate' and attr['volatility'] == 'medium'):
                tickers.append(t)
        tickers = tickers[:3]
        if not tickers:
            continue
        
        # 获取买入价（当日收盘）
        buy_prices = []
        for t in tickers:
            dates, closes = historical_data_cache[t]
            idx = None
            for j, d in enumerate(dates):
                if d == trade_date.strftime('%Y-%m-%d'):
                    idx = j
                    break
            if idx is not None and idx < len(closes):
                buy_prices.append(closes[idx])
        if not buy_prices:
            continue
        avg_buy = np.mean(buy_prices)
        
        # 持有 hold_days 天后卖出
        sell_date = trade_date + timedelta(days=hold_days)
        # 找到最接近的交易日（如果 sell_date 不是交易日，向后找）
        while sell_date.weekday() >= 5 and sell_date <= end:
            sell_date += timedelta(days=1)
        if sell_date > end:
            continue
        sell_prices = []
        for t in tickers:
            dates, closes = historical_data_cache[t]
            idx = None
            for j, d in enumerate(dates):
                if d == sell_date.strftime('%Y-%m-%d'):
                    idx = j
                    break
            if idx is not None and idx < len(closes):
                sell_prices.append(closes[idx])
        if not sell_prices:
            continue
        avg_sell = np.mean(sell_prices)
        
        daily_return = (avg_sell - avg_buy) / avg_buy
        equity *= (1 + daily_return)
        equity_curve.append(equity)
        dates_log.append(trade_date.strftime('%Y-%m-%d'))
        trades.append({
            'date': trade_date.strftime('%Y-%m-%d'),
            'tickers': tickers,
            'buy_price_avg': round(avg_buy, 2),
            'sell_price_avg': round(avg_sell, 2),
            'return_pct': daily_return * 100
        })
    
    # 计算策略指标
    returns = [equity_curve[i+1]/equity_curve[i]-1 for i in range(len(equity_curve)-1)]
    total_return = equity_curve[-1] / equity_curve[0] - 1
    days = (end - start).days
    annual_return = (1 + total_return) ** (365 / days) - 1 if days > 0 else 0
    sharpe = np.mean(returns) / (np.std(returns) + 1e-6) * np.sqrt(252) if returns else 0
    peak = np.maximum.accumulate(equity_curve)
    drawdown = (peak - equity_curve) / peak
    max_drawdown = np.max(drawdown)
    win_rate = sum(1 for r in returns if r > 0) / len(returns) if returns else 0
    
    # 获取基准（SPY）数据
    benchmark_return = 0
    try:
        spy_data = yf.download(benchmark, start=start_str, end=end_str)
        if not spy_data.empty:
            spy_start = spy_data['Close'].iloc[0]
            spy_end = spy_data['Close'].iloc[-1]
            benchmark_return = (spy_end - spy_start) / spy_start
    except:
        benchmark_return = None
    
    return jsonify({
        'total_return': total_return,
        'annual_return': annual_return,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_drawdown,
        'win_rate': win_rate,
        'benchmark_return': benchmark_return,
        'equity_curve': equity_curve,
        'dates': dates_log,
        'trades': trades
    })

from qa_bot import qa_bot

@app.route('/api/chat', methods=['POST'])
@login_required
def chat_api():
    data = request.get_json()
    user_message = data.get('message', '')
    if not user_message:
        return jsonify({'error': '消息为空'}), 400
    answer = qa_bot.get_answer(user_message)
    return jsonify({'reply': answer})

# ---------- 定时任务 ----------
def scheduled_update():
    with app.app_context():
        from update_recommendations import update_recommendation_performance
        update_recommendation_performance()

scheduler = BackgroundScheduler()
scheduler.add_job(func=scheduled_update, trigger="cron", hour=2, minute=0)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

# ---------- 启动 ----------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)