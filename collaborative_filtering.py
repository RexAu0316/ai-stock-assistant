"""
协同过滤推荐模块
基于用户-股票交互矩阵（交易+自选），使用 KNN 寻找相似用户，推荐他们喜欢的股票。
"""
import numpy as np
from sklearn.neighbors import NearestNeighbors
from models import Transaction, Watchlist

_model = None
_user_item_matrix = None
_user_ids = None
_ticker_list = None

def build_user_item_matrix():
    from flask import current_app
    # 注意：必须在应用上下文中调用此函数
    with current_app.app_context():
        users_with_activity = set()
        for tx in Transaction.query.all():
            users_with_activity.add(tx.user_id)
        for wl in Watchlist.query.all():
            users_with_activity.add(wl.user_id)
        user_ids = sorted(users_with_activity)
        if len(user_ids) < 2:
            return None, None, None

        tickers = set()
        for tx in Transaction.query.all():
            tickers.add(tx.ticker)
        for wl in Watchlist.query.all():
            tickers.add(wl.ticker)
        tickers = sorted(tickers)

        matrix = np.zeros((len(user_ids), len(tickers)))
        for i, uid in enumerate(user_ids):
            txs = Transaction.query.filter_by(user_id=uid).all()
            for tx in txs:
                if tx.shares > 0:
                    j = tickers.index(tx.ticker)
                    matrix[i, j] += 1
            wls = Watchlist.query.filter_by(user_id=uid).all()
            for wl in wls:
                j = tickers.index(wl.ticker)
                matrix[i, j] += 1
        return matrix, user_ids, tickers

def get_collaborative_recommendations(user, top_n=3):
    global _model, _user_item_matrix, _user_ids, _ticker_list
    if _user_item_matrix is None:
        _user_item_matrix, _user_ids, _ticker_list = build_user_item_matrix()
    if _user_item_matrix is None or len(_user_ids) < 2:
        return []

    if _model is None or _model.n_samples_fit_ != len(_user_ids):
        _model = NearestNeighbors(n_neighbors=min(5, len(_user_ids)), metric='cosine')
        _model.fit(_user_item_matrix)

    if user.id not in _user_ids:
        return []
    user_idx = _user_ids.index(user.id)
    distances, indices = _model.kneighbors(_user_item_matrix[user_idx].reshape(1, -1))
    neighbor_idxs = [i for i in indices[0] if i != user_idx][:3]
    if not neighbor_idxs:
        return []

    neighbor_vectors = _user_item_matrix[neighbor_idxs]
    summed = np.sum(neighbor_vectors, axis=0)
    user_vector = _user_item_matrix[user_idx]
    for j, val in enumerate(user_vector):
        if val > 0:
            summed[j] = 0
    top_indices = np.argsort(summed)[::-1][:top_n]
    recommendations = [_ticker_list[i] for i in top_indices if summed[i] > 0]
    return recommendations