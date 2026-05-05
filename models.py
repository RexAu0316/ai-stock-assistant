from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    
    # 风险画像字段
    experience = db.Column(db.String(20))      # beginner, intermediate, advanced
    investment_goal = db.Column(db.String(50)) # income, growth, speculation
    risk_tolerance = db.Column(db.String(20))  # conservative, moderate, aggressive
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Portfolio(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    cash_balance = db.Column(db.Float, default=10000.00)
    user = db.relationship('User', backref=db.backref('portfolio', uselist=False))

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ticker = db.Column(db.String(10), nullable=False)
    shares = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('transactions', lazy='dynamic'))

class Watchlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ticker = db.Column(db.String(10), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('watchlist', lazy='dynamic'))

class RecommendationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ticker = db.Column(db.String(10), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    recommended_at = db.Column(db.DateTime, default=datetime.utcnow)
    price_at_recommendation = db.Column(db.Float, nullable=False)
    price_after_1d = db.Column(db.Float, nullable=True)
    price_after_7d = db.Column(db.Float, nullable=True)
    actual_return_1d = db.Column(db.Float, nullable=True)
    actual_return_7d = db.Column(db.Float, nullable=True)
    user = db.relationship('User', backref=db.backref('recommendation_logs', lazy='dynamic'))