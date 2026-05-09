from flask import Blueprint, render_template
from flask_login import login_required

report_bp = Blueprint('report', __name__, template_folder='templates')

@report_bp.route('/stock')
@login_required
def stock_list():
    return render_template('report/stock_list.html')

@report_bp.route('/product-stats')
@login_required
def product_stats():
    return render_template('report/product_stats.html')

@report_bp.route('/inbound')
@login_required
def inbound_report():
    return render_template('report/inbound_report.html')

@report_bp.route('/outbound')
@login_required
def outbound_report():
    return render_template('report/outbound_report.html')

@report_bp.route('/ledger')
@login_required
def ledger():
    return render_template('report/ledger.html')