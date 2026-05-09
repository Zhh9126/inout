# dashboard.py
from flask import Blueprint, render_template
from flask_login import login_required
from models import Product, Stock, InboundOrder, OutboundOrder
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    try:
        product_count = Product.query.count()
        low_stock_count = Stock.query.join(Product).filter(Stock.quantity <= Product.min_stock).count()
        pending_inbound = InboundOrder.query.filter(InboundOrder.status == 1).count()
        pending_outbound = OutboundOrder.query.filter(OutboundOrder.status == 1).count()
    except Exception as e:
        # 数据库未初始化或表为空时的回退值
        product_count = 0
        low_stock_count = 0
        pending_inbound = 0
        pending_outbound = 0

    return render_template('dashboard.html',
                           product_count=product_count,
                           low_stock_count=low_stock_count,
                           pending_inbound=pending_inbound,
                           pending_outbound=pending_outbound)

@dashboard_bp.route('/smart-screen')
@login_required
def smart_screen():
    return render_template('smart_screen.html')