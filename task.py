# task.py
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, InboundOrder, InboundItem, OutboundOrder, OutboundItem
from models import MoveOrder, InventoryOrder, InventoryItem, Stock, StockLedger, Location, Product, User, Tag
import uuid
from datetime import datetime

task_bp = Blueprint('task', __name__, template_folder='templates')

# ---------- 入库管理 ----------
@task_bp.route('/inbound')
@login_required
def inbound_list():
    orders = InboundOrder.query.order_by(InboundOrder.created_at.desc()).all()
    users = User.query.all()
    products = Product.query.all()
    locations = Location.query.all()
    return render_template('task/inbound_list.html',
                           orders=orders, users=users,
                           products=products, locations=locations)

@task_bp.route('/inbound/create', methods=['POST'])
@login_required
def inbound_create():
    order_no = 'IN' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper()
    inbound_type = int(request.form.get('inbound_type', 1))
    operator_id = int(request.form.get('operator_id'))
    remark = request.form.get('remark', '')
    product_id = int(request.form.get('product_id'))
    location_id = int(request.form.get('location_id'))
    quantity = float(request.form.get('quantity', 0))

    order = InboundOrder(
        order_no=order_no,
        inbound_type=inbound_type,
        operator_id=operator_id,
        creator_id=current_user.id,
        status=1,
        remark=remark
    )
    db.session.add(order)
    db.session.flush()

    item = InboundItem(
        order_id=order.id,
        product_id=product_id,
        location_id=location_id,
        quantity=quantity
    )
    db.session.add(item)
    db.session.commit()
    flash('入库单创建成功，等待审核', 'success')
    return redirect(url_for('task.inbound_list'))

@task_bp.route('/inbound/audit/<int:order_id>', methods=['POST'])
@login_required
def inbound_audit(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = InboundOrder.query.get_or_404(order_id)
    status = request.form.get('status', type=int)
    if status == 2:
        order.status = 2
        order.auditor_id = current_user.id
        db.session.commit()
        flash('审核通过', 'success')
    elif status == 3:
        order.status = 3
        db.session.commit()
        flash('审核拒绝', 'warning')
    return redirect(url_for('task.inbound_list'))

@task_bp.route('/inbound/light-on/<int:item_id>', methods=['POST'])
@login_required
def inbound_light_on(item_id):
    item = InboundItem.query.get_or_404(item_id)
    if item.order.status != 2:
        return jsonify({'code': 1, 'msg': '订单状态不是审核通过'})
    tag = item.location.tag
    if tag:
        item.order.status = 5
        db.session.commit()
        return jsonify({'code': 0, 'msg': f'已向标签 {tag.tag_id} 发送开灯指令'})
    return jsonify({'code': 1, 'msg': '库位未绑定标签'})

@task_bp.route('/inbound/confirm/<int:item_id>', methods=['POST'])
@login_required
def inbound_confirm(item_id):
    item = InboundItem.query.get_or_404(item_id)
    actual_qty = request.form.get('actual_qty', type=float, default=item.quantity)
    item.actual_quantity = actual_qty
    item.status = 1

    stock = Stock.query.filter_by(product_id=item.product_id, location_id=item.location_id).first()
    if not stock:
        stock = Stock(product_id=item.product_id, location_id=item.location_id, quantity=0)
        db.session.add(stock)
    before_qty = stock.quantity
    stock.quantity += actual_qty
    stock.updated_at = datetime.utcnow()

    ledger = StockLedger(
        product_id=item.product_id,
        location_id=item.location_id,
        change_type='inbound',
        ref_no=item.order.order_no,
        before_qty=before_qty,
        change_qty=actual_qty,
        after_qty=stock.quantity,
        operator_id=current_user.id
    )
    db.session.add(ledger)

    order = item.order
    if all(i.status == 1 for i in order.items):
        order.status = 4
        order.completed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'code': 0, 'msg': '确认成功'})

# ---------- 出库管理 ----------
@task_bp.route('/outbound')
@login_required
def outbound_list():
    orders = OutboundOrder.query.order_by(OutboundOrder.created_at.desc()).all()
    users = User.query.all()
    products = Product.query.all()
    locations = Location.query.all()
    return render_template('task/outbound_list.html',
                           orders=orders, users=users,
                           products=products, locations=locations)

@task_bp.route('/outbound/create', methods=['POST'])
@login_required
def outbound_create():
    order_no = 'OUT' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper()
    outbound_type = int(request.form.get('outbound_type', 1))
    operator_id = int(request.form.get('operator_id'))
    remark = request.form.get('remark', '')
    product_id = int(request.form.get('product_id'))
    location_id = int(request.form.get('location_id'))
    quantity = float(request.form.get('quantity', 0))

    stock = Stock.query.filter_by(product_id=product_id, location_id=location_id).first()
    if not stock or stock.quantity < quantity:
        flash('库存不足，无法出库', 'danger')
        return redirect(url_for('task.outbound_list'))

    order = OutboundOrder(
        order_no=order_no,
        outbound_type=outbound_type,
        operator_id=operator_id,
        creator_id=current_user.id,
        status=1,
        remark=remark
    )
    db.session.add(order)
    db.session.flush()

    item = OutboundItem(
        order_id=order.id,
        product_id=product_id,
        location_id=location_id,
        quantity=quantity
    )
    db.session.add(item)
    db.session.commit()
    flash('出库单创建成功，等待审核', 'success')
    return redirect(url_for('task.outbound_list'))

@task_bp.route('/outbound/audit/<int:order_id>', methods=['POST'])
@login_required
def outbound_audit(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = OutboundOrder.query.get_or_404(order_id)
    status = request.form.get('status', type=int)
    if status == 2:
        order.status = 2
        order.auditor_id = current_user.id
        db.session.commit()
        flash('审核通过', 'success')
    elif status == 3:
        order.status = 3
        db.session.commit()
        flash('审核拒绝', 'warning')
    return redirect(url_for('task.outbound_list'))

@task_bp.route('/outbound/light-on/<int:item_id>', methods=['POST'])
@login_required
def outbound_light_on(item_id):
    item = OutboundItem.query.get_or_404(item_id)
    if item.order.status != 2:
        return jsonify({'code': 1, 'msg': '订单状态不是审核通过'})
    tag = item.location.tag
    if tag:
        item.order.status = 5
        db.session.commit()
        return jsonify({'code': 0, 'msg': f'已向标签 {tag.tag_id} 发送开灯指令'})
    return jsonify({'code': 1, 'msg': '库位未绑定标签'})

@task_bp.route('/outbound/confirm/<int:item_id>', methods=['POST'])
@login_required
def outbound_confirm(item_id):
    item = OutboundItem.query.get_or_404(item_id)
    actual_qty = request.form.get('actual_qty', type=float, default=item.quantity)
    item.actual_quantity = actual_qty
    item.status = 1

    stock = Stock.query.filter_by(product_id=item.product_id, location_id=item.location_id).first()
    if not stock or stock.quantity < actual_qty:
        return jsonify({'code': 1, 'msg': '库存不足'}), 400

    before_qty = stock.quantity
    stock.quantity -= actual_qty
    stock.updated_at = datetime.utcnow()

    ledger = StockLedger(
        product_id=item.product_id,
        location_id=item.location_id,
        change_type='outbound',
        ref_no=item.order.order_no,
        before_qty=before_qty,
        change_qty=-actual_qty,
        after_qty=stock.quantity,
        operator_id=current_user.id
    )
    db.session.add(ledger)

    order = item.order
    if all(i.status == 1 for i in order.items):
        order.status = 4
        order.completed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'code': 0, 'msg': '出库确认成功'})

# ---------- 移库管理 ----------
@task_bp.route('/move')
@login_required
def move_list():
    orders = MoveOrder.query.order_by(MoveOrder.created_at.desc()).all()
    users = User.query.all()
    products = Product.query.all()
    locations = Location.query.all()
    return render_template('task/move_list.html',
                           orders=orders, users=users,
                           products=products, locations=locations)

@task_bp.route('/move/create', methods=['POST'])
@login_required
def move_create():
    order_no = 'MV' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper()
    product_id = int(request.form.get('product_id'))
    from_location_id = int(request.form.get('from_location_id'))
    to_location_id = int(request.form.get('to_location_id'))
    quantity = float(request.form.get('quantity', 0))
    operator_id = int(request.form.get('operator_id'))

    stock = Stock.query.filter_by(product_id=product_id, location_id=from_location_id).first()
    if not stock or stock.quantity < quantity:
        flash('移出库位库存不足', 'danger')
        return redirect(url_for('task.move_list'))

    order = MoveOrder(
        order_no=order_no,
        product_id=product_id,
        from_location_id=from_location_id,
        to_location_id=to_location_id,
        quantity=quantity,
        operator_id=operator_id,
        creator_id=current_user.id,
        status=1
    )
    db.session.add(order)
    db.session.commit()
    flash('移库单创建成功，等待审核', 'success')
    return redirect(url_for('task.move_list'))

@task_bp.route('/move/audit/<int:order_id>', methods=['POST'])
@login_required
def move_audit(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = MoveOrder.query.get_or_404(order_id)
    status = request.form.get('status', type=int)
    if status == 2:
        order.status = 2
        order.auditor_id = current_user.id
        db.session.commit()
        flash('审核通过', 'success')
    elif status == 3:
        order.status = 3
        db.session.commit()
        flash('审核拒绝', 'warning')
    return redirect(url_for('task.move_list'))

@task_bp.route('/move/light-on/<int:order_id>', methods=['POST'])
@login_required
def move_light_on(order_id):
    order = MoveOrder.query.get_or_404(order_id)
    if order.status != 2:
        return jsonify({'code': 1, 'msg': '订单状态不是审核通过'})
    tag_from = order.from_location.tag
    tag_to = order.to_location.tag
    if tag_from and tag_to:
        order.status = 5
        db.session.commit()
        return jsonify({'code': 0, 'msg': f'已向标签 {tag_from.tag_id}(红) 和 {tag_to.tag_id}(绿) 发送开灯指令'})
    return jsonify({'code': 1, 'msg': '库位未绑定标签'})

@task_bp.route('/move/confirm/<int:order_id>', methods=['POST'])
@login_required
def move_confirm(order_id):
    order = MoveOrder.query.get_or_404(order_id)
    stock_from = Stock.query.filter_by(product_id=order.product_id, location_id=order.from_location_id).first()
    if not stock_from or stock_from.quantity < order.quantity:
        flash('移出库位库存不足', 'danger')
        return redirect(url_for('task.move_list'))
    before_from = stock_from.quantity
    stock_from.quantity -= order.quantity
    stock_from.updated_at = datetime.utcnow()

    stock_to = Stock.query.filter_by(product_id=order.product_id, location_id=order.to_location_id).first()
    if not stock_to:
        stock_to = Stock(product_id=order.product_id, location_id=order.to_location_id, quantity=0)
        db.session.add(stock_to)
    before_to = stock_to.quantity
    stock_to.quantity += order.quantity
    stock_to.updated_at = datetime.utcnow()

    ledger1 = StockLedger(
        product_id=order.product_id,
        location_id=order.from_location_id,
        change_type='move_out',
        ref_no=order.order_no,
        before_qty=before_from,
        change_qty=-order.quantity,
        after_qty=stock_from.quantity,
        operator_id=current_user.id
    )
    ledger2 = StockLedger(
        product_id=order.product_id,
        location_id=order.to_location_id,
        change_type='move_in',
        ref_no=order.order_no,
        before_qty=before_to,
        change_qty=order.quantity,
        after_qty=stock_to.quantity,
        operator_id=current_user.id
    )
    db.session.add_all([ledger1, ledger2])

    order.status = 4
    order.completed_at = datetime.utcnow()
    db.session.commit()
    flash('移库完成', 'success')
    return redirect(url_for('task.move_list'))

# ---------- 盘点管理 ----------
@task_bp.route('/inventory')
@login_required
def inventory_list():
    orders = InventoryOrder.query.order_by(InventoryOrder.created_at.desc()).all()
    locations = Location.query.all()
    return render_template('task/inventory_list.html', orders=orders, locations=locations)

@task_bp.route('/inventory/create', methods=['POST'])
@login_required
def inventory_create():
    order_no = 'INV' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper()
    location_ids = request.form.getlist('location_ids')
    if not location_ids:
        flash('请选择至少一个库位', 'warning')
        return redirect(url_for('task.inventory_list'))

    order = InventoryOrder(
        order_no=order_no,
        creator_id=current_user.id,
        status=1
    )
    db.session.add(order)
    db.session.flush()

    for loc_id in location_ids:
        loc = Location.query.get(int(loc_id))
        if loc:
            stock = Stock.query.filter_by(location_id=loc.id).first()
            product_id = stock.product_id if stock else None
            book_qty = stock.quantity if stock else 0
            item = InventoryItem(
                order_id=order.id,
                location_id=loc.id,
                product_id=product_id,
                book_quantity=book_qty
            )
            db.session.add(item)
    db.session.commit()
    flash('盘点单创建成功，等待审核', 'success')
    return redirect(url_for('task.inventory_list'))

@task_bp.route('/inventory/audit/<int:order_id>', methods=['POST'])
@login_required
def inventory_audit(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = InventoryOrder.query.get_or_404(order_id)
    status = request.form.get('status', type=int)
    if status == 2:
        order.status = 2
        order.auditor_id = current_user.id
        db.session.commit()
        flash('审核通过', 'success')
    elif status == 3:
        order.status = 3
        db.session.commit()
        flash('审核拒绝', 'warning')
    return redirect(url_for('task.inventory_list'))

@task_bp.route('/inventory/light-on/<int:order_id>', methods=['POST'])
@login_required
def inventory_light_on(order_id):
    order = InventoryOrder.query.get_or_404(order_id)
    if order.status != 2:
        return jsonify({'code': 1, 'msg': '订单状态不是审核通过'})
    order.status = 3
    db.session.commit()
    return jsonify({'code': 0, 'msg': '已发送开灯指令'})

@task_bp.route('/inventory/detail/<int:order_id>')
@login_required
def inventory_detail(order_id):
    order = InventoryOrder.query.get_or_404(order_id)
    return render_template('task/inventory_detail.html', order=order)

@task_bp.route('/inventory/update_item/<int:item_id>', methods=['POST'])
@login_required
def inventory_update_item(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    actual_qty = request.form.get('actual_qty', type=float)
    if actual_qty is None:
        return jsonify({'code': 1, 'msg': '请输入数量'})
    item.actual_quantity = actual_qty
    item.diff_quantity = actual_qty - item.book_quantity
    item.status = 1
    db.session.commit()
    return jsonify({'code': 0, 'msg': '已更新盘点数量'})

@task_bp.route('/inventory/submit/<int:order_id>', methods=['POST'])
@login_required
def inventory_submit(order_id):
    order = InventoryOrder.query.get_or_404(order_id)
    for item in order.items:
        if item.status == 0:
            flash('还有库位未盘点', 'warning')
            return redirect(url_for('task.inventory_detail', order_id=order.id))
    for item in order.items:
        if item.diff_quantity != 0:
            stock = Stock.query.filter_by(location_id=item.location_id, product_id=item.product_id).first()
            if not stock:
                stock = Stock(location_id=item.location_id, product_id=item.product_id, quantity=0)
                db.session.add(stock)
            before_qty = stock.quantity
            stock.quantity = item.actual_quantity
            stock.updated_at = datetime.utcnow()
            ledger = StockLedger(
                product_id=item.product_id,
                location_id=item.location_id,
                change_type='inventory',
                ref_no=order.order_no,
                before_qty=before_qty,
                change_qty=item.diff_quantity,
                after_qty=stock.quantity,
                operator_id=current_user.id
            )
            db.session.add(ledger)
        loc = item.location
        loc.is_frozen = False
    order.status = 4
    order.completed_at = datetime.utcnow()
    db.session.commit()
    flash('盘点完成', 'success')
    return redirect(url_for('task.inventory_list'))