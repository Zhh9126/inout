# purchase.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Supplier, Contract, SupplierProduct, PurchaseOrder, PurchaseOrderItem, Product, User
from utils import permission_required
import uuid
from datetime import datetime

purchase_bp = Blueprint('purchase', __name__, template_folder='templates', url_prefix='/purchase')

# ---------- 供应商管理 ----------
@purchase_bp.route('/suppliers')
@login_required
def supplier_list():
    return render_template('purchase/supplier_list.html')

# ---------- 合同管理 ----------
@purchase_bp.route('/contracts')
@login_required
def contract_list():
    return render_template('purchase/contract_list.html')

# ---------- 报价管理 ----------
@purchase_bp.route('/quotes')
@login_required
def quote_list():
    return render_template('purchase/quote_list.html')

# ---------- 采购订单列表 ----------
@purchase_bp.route('/orders')
@login_required
def order_list():
    return render_template('purchase/order_list.html')

# ---------- 新建采购订单页面 ----------
@purchase_bp.route('/orders/create')
@login_required
def create_order():
    # 关键修正：将 SQLAlchemy 对象转换为普通字典
    products_data = [
        {
            'id': p.id,
            'code': p.code,
            'name': p.name,
            'spec': p.spec or ''
        } for p in Product.query.all()
    ]
    suppliers_data = [
        {
            'id': s.id,
            'name': s.name
        } for s in Supplier.query.filter_by(status='active').all()
    ]
    return render_template('purchase/create_order.html',
                           products=products_data,
                           suppliers=suppliers_data)

# ---------- 采购订单详情 ----------
@purchase_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = PurchaseOrder.query.get_or_404(order_id)
    return render_template('purchase/order_detail.html', order=order)

# ---------- 供应商权限配置 ----------
@purchase_bp.route('/supplier-permissions')
@login_required
@permission_required('system:permission:edit')
def supplier_permissions():
    suppliers = Supplier.query.filter_by(status='active').all()
    return render_template('purchase/supplier_permissions.html', suppliers=suppliers)