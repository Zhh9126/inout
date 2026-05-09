from flask import Blueprint, render_template
from flask_login import login_required

warehouse_bp = Blueprint('warehouse', __name__, template_folder='templates')

@warehouse_bp.route('/gateways')
@login_required
def gateway_list():
    return render_template('warehouse/gateway_list.html')

@warehouse_bp.route('/tags')
@login_required
def tag_list():
    return render_template('warehouse/tag_list.html')

@warehouse_bp.route('/warehouses')
@login_required
def warehouse_list():
    return render_template('warehouse/warehouse_list.html')

@warehouse_bp.route('/locations')
@login_required
def location_list():
    return render_template('warehouse/location_list.html')