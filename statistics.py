# statistics.py
from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from models import db, ReplacementOrder
from sqlalchemy import func

stat_bp = Blueprint('statistics', __name__, url_prefix='/statistics', template_folder='templates')

@stat_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('statistics/dashboard.html')

@stat_bp.route('/api/stats')
@login_required
def api_stats():
    status_stats = db.session.query(
        ReplacementOrder.status, func.count(ReplacementOrder.id)
    ).group_by(ReplacementOrder.status).all()
    
    month_stats = db.session.query(
        func.strftime('%Y-%m', ReplacementOrder.created_at).label('month'),
        func.count(ReplacementOrder.id)
    ).group_by('month').order_by('month').all()
    
    total_cost = db.session.query(func.sum(ReplacementOrder.purchase_price * ReplacementOrder.quantity)).scalar() or 0
    
    return jsonify({
        'status': [{'status': s, 'count': c} for s, c in status_stats],
        'monthly': [{'month': m, 'count': c} for m, c in month_stats],
        'total_cost': total_cost
    })