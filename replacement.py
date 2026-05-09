# replacement.py
import os
import json
import uuid
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, ReplacementOrder, ReplacementLog, InquiryRecord, ReturnApplication, Attachment, Task
from models import User, Product, Supplier, PurchaseOrder, PurchaseOrderItem, Role

replacement_bp = Blueprint('replacement', __name__, url_prefix='/replacement', template_folder='templates')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_task(order, assignee_role, title, task_type, target_url):
    """创建待办任务"""
    role = Role.query.filter_by(name=assignee_role).first()
    if not role:
        return
    user = User.query.filter_by(role_id=role.id, is_active=True).first()
    if not user:
        return
    task = Task(
        title=title,
        task_type=task_type,
        target_url=target_url,
        target_id=order.id,
        assignee_id=user.id,
        assignee_role=assignee_role
    )
    db.session.add(task)

# ---------- 页面视图 ----------
@replacement_bp.route('/orders')
@login_required
def order_list():
    return render_template('replacement/order_list.html')

@replacement_bp.route('/orders/create')
@login_required
def create_order():
    products = Product.query.all()
    return render_template('replacement/create_order.html', products=products)

@replacement_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    users = User.query.all()
    suppliers = Supplier.query.filter_by(status='active').all()
    products = Product.query.all()
    inquiries = InquiryRecord.query.filter_by(order_id=order_id).all()
    return_app = ReturnApplication.query.filter_by(order_id=order_id).first()
    return render_template('replacement/order_detail.html',
                           order=order, users=users, suppliers=suppliers,
                           products=products, inquiries=inquiries, return_app=return_app)

# ---------- API 接口 ----------
@replacement_bp.route('/api/orders', methods=['GET'])
@login_required
def api_get_orders():
    status = request.args.get('status')
    query = ReplacementOrder.query
    if status:
        query = query.filter(ReplacementOrder.status == status)
    orders = query.order_by(ReplacementOrder.created_at.desc()).all()
    return jsonify([{
        'id': o.id,
        'order_no': o.order_no,
        'project_name': o.project_name,
        'product_name': o.product_name,
        'quantity': o.quantity,
        'status': o.status,
        'created_at': o.created_at.strftime('%Y-%m-%d %H:%M'),
        'project_leader': o.project_leader.realname if o.project_leader else ''
    } for o in orders])

@replacement_bp.route('/api/order', methods=['POST'])
@login_required
def api_create_order():
    data = request.json
    order = ReplacementOrder(
        order_no='RPL' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper(),
        project_name=data['project_name'],
        project_leader_id=current_user.id,
        product_id=data['product_id'],
        product_name=data['product_name'],
        spec=data.get('spec'),
        quantity=data['quantity'],
        reason=data['reason'],
        customer_sign_file=data.get('customer_sign_file'),
        status='pending_level2'
    )
    db.session.add(order)
    db.session.flush()
    log = ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='项目负责人',
        action='提交申请',
        content=f'发起备件更换申请，项目：{order.project_name}'
    )
    db.session.add(log)
    db.session.commit()
    create_task(order, '二级备件管理员', f'核查申请：{order.order_no}', 'level2_check', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0, 'order_id': order.id})

@replacement_bp.route('/api/order/<int:order_id>/level2-check', methods=['POST'])
@login_required
def api_level2_check(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'approve':
        order.status = 'pending_dept'
        order.level2_checker_id = current_user.id
        order.level2_check_time = datetime.utcnow()
        order.level2_opinion = opinion
        log_action = '核查通过'
        create_task(order, '部门负责人', f'部门审核：{order.order_no}', 'dept_audit', f'/replacement/orders/{order.id}')
    else:
        order.status = 'draft'
        log_action = '核查退回'
        create_task(order, '项目负责人', f'申请退回修改：{order.order_no}', 'draft', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='二级备件管理员',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/dept-approve', methods=['POST'])
@login_required
def api_dept_approve(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'approve':
        order.status = 'pending_level1'
        order.dept_approver_id = current_user.id
        order.dept_approve_time = datetime.utcnow()
        order.dept_opinion = opinion
        log_action = '部门审核通过'
        create_task(order, '一级备件管理员', f'复核终审：{order.order_no}', 'level1_review', f'/replacement/orders/{order.id}')
    else:
        order.status = 'pending_level2'
        log_action = '部门审核退回'
        create_task(order, '二级备件管理员', f'部门退回修改：{order.order_no}', 'level2_check', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='部门负责人',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/level1-review', methods=['POST'])
@login_required
def api_level1_review(order_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403, 'msg': '无审核权限'}), 403
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'approve':
        order.status = 'pending_inquiry'
        order.level1_reviewer_id = current_user.id
        order.level1_review_time = datetime.utcnow()
        order.level1_opinion = opinion
        log_action = '一级复核通过，进入询价阶段'
        create_task(order, '一级备件管理员', f'询价管理：{order.order_no}', 'inquiry', f'/replacement/orders/{order.id}')
    else:
        order.status = 'pending_dept'
        log_action = '一级复核退回'
        create_task(order, '部门负责人', f'一级退回修改：{order.order_no}', 'dept_audit', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/inquiry', methods=['POST'])
@login_required
def api_add_inquiry(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    inquiry = InquiryRecord(
        order_id=order.id,
        supplier_id=data['supplier_id'],
        price=data['price'],
        sla_days=data.get('sla_days'),
        quote_file=data.get('quote_file'),
        remark=data.get('remark')
    )
    db.session.add(inquiry)
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action='录入询价',
        content=f"供应商ID:{data['supplier_id']}，报价:{data['price']}"
    ))
    db.session.commit()
    return jsonify({'code': 0, 'inquiry_id': inquiry.id})

@replacement_bp.route('/api/order/<int:order_id>/select-supplier', methods=['POST'])
@login_required
def api_select_supplier(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.supplier_id = data['supplier_id']
    order.purchase_price = data['price']
    order.sla_info = data.get('sla_info')
    order.status = 'pending_purchase'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action='选定供应商',
        content=f"供应商ID:{data['supplier_id']}，价格:{data['price']}"
    ))
    db.session.commit()
    create_task(order, '一级备件管理员', f'下达采购订单：{order.order_no}', 'create_po', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/create-purchase', methods=['POST'])
@login_required
def api_create_purchase(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    po = PurchaseOrder(
        order_no='PO' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper(),
        supplier_id=order.supplier_id,
        purchaser_id=current_user.id,
        expected_date=datetime.strptime(data['expected_date'], '%Y-%m-%d').date() if data.get('expected_date') else None,
        total_amount=order.purchase_price * order.quantity,
        status=3,
        remark=data.get('remark')
    )
    db.session.add(po)
    db.session.flush()
    item = PurchaseOrderItem(
        order_id=po.id,
        product_id=order.product_id,
        quantity=order.quantity,
        unit_price=order.purchase_price,
        amount=order.purchase_price * order.quantity
    )
    db.session.add(item)
    order.purchase_order_id = po.id
    order.status = 'pending_delivery'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action='下达采购订单',
        content=f"生成采购订单:{po.order_no}"
    ))
    db.session.commit()
    create_task(order, '供应商', f'备货配送：{order.order_no}', 'delivery', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0, 'po_id': po.id})

@replacement_bp.route('/api/order/<int:order_id>/delivery', methods=['POST'])
@login_required
def api_update_delivery(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.delivery_no = data.get('delivery_no')
    order.delivery_company = data.get('delivery_company')
    order.expected_arrival = datetime.strptime(data['expected_arrival'], '%Y-%m-%dT%H:%M') if data.get('expected_arrival') else None
    order.status = 'pending_accept'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='供应商',
        action='发货配送',
        content=f"物流单号:{data.get('delivery_no')}"
    ))
    db.session.commit()
    create_task(order, '项目负责人', f'现场验收：{order.order_no}', 'accept', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/accept', methods=['POST'])
@login_required
def api_accept(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'pass':
        order.accept_result = 'pass'
        order.status = 'pending_install'
        log_action = '验收合格'
        create_task(order, '项目负责人', f'安装备件：{order.order_no}', 'install', f'/replacement/orders/{order.id}')
    else:
        order.accept_result = 'fail'
        order.status = 'pending_return'
        log_action = '验收不合格'
        create_task(order, '一级备件管理员', f'退换货处理：{order.order_no}', 'return_goods', f'/replacement/orders/{order.id}')
    order.accept_opinion = opinion
    order.actual_arrival = datetime.utcnow()
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='项目负责人',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/install', methods=['POST'])
@login_required
def api_install(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.install_info = data.get('install_info')
    order.accept_files = json.dumps(data.get('files', []))
    order.status = 'pending_return_decision'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='项目负责人',
        action='完成安装',
        content='备件已安装，佐证材料已提交'
    ))
    db.session.commit()
    create_task(order, '项目负责人', f'旧件类型判定：{order.order_no}', 'return_decision', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/return-decision', methods=['POST'])
@login_required
def api_return_decision(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    old_type = data.get('old_part_type')
    order.old_part_type = old_type
    if old_type == 'non_returnable':
        app = ReturnApplication(
            order_id=order.id,
            return_type='non_returnable',
            reason=data.get('reason'),
            status='pending_level1'
        )
        db.session.add(app)
        db.session.flush()
        order.return_apply_id = app.id
        order.status = 'pending_return_audit'
        create_task(order, '一级备件管理员', f'不返还审核：{order.order_no}', 'return_audit', f'/replacement/orders/{order.id}')
    else:
        app = ReturnApplication(
            order_id=order.id,
            return_type='returnable',
            old_part_sn=data.get('old_part_sn'),
            reason=data.get('reason'),
            status='pending_level2'
        )
        db.session.add(app)
        db.session.flush()
        order.return_apply_id = app.id
        order.status = 'pending_return_submit'
        create_task(order, '二级备件管理员', f'提交返还申请：{order.order_no}', 'return_submit', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='项目负责人',
        action='备件类型判定',
        content=f"判定为:{old_type}"
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/return/<int:app_id>/submit', methods=['POST'])
@login_required
def api_submit_return(app_id):
    app = ReturnApplication.query.get_or_404(app_id)
    order = app.order
    app.level2_submit_id = current_user.id
    app.level2_submit_time = datetime.utcnow()
    app.status = 'pending_level1'
    order.status = 'pending_return_audit'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='二级备件管理员',
        action='提交返还申请',
        content='返还申请已提交'
    ))
    db.session.commit()
    create_task(order, '一级备件管理员', f'返还申请审核：{order.order_no}', 'return_audit', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/return/<int:app_id>/audit', methods=['POST'])
@login_required
def api_audit_return(app_id):
    if not current_user.has_permission('audit'):
        return jsonify({'code': 403}), 403
    app = ReturnApplication.query.get_or_404(app_id)
    order = app.order
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'approve':
        app.level1_audit_result = 'approved'
        app.level1_audit_opinion = opinion
        app.status = 'approved'
        order.status = 'pending_secret_check'
        log_action = '返还审核通过'
        create_task(order, '一级备件管理员', f'涉密认定：{order.order_no}', 'secret_check', f'/replacement/orders/{order.id}')
    else:
        app.level1_audit_result = 'rejected'
        app.status = 'rejected'
        order.status = 'pending_return_submit'
        log_action = '返还审核退回'
        create_task(order, '二级备件管理员', f'返还申请退回修改：{order.order_no}', 'return_submit', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/secret-confirm', methods=['POST'])
@login_required
def api_secret_confirm(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.is_secret = data.get('is_secret', False)
    order.status = 'pending_return_ship'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action='涉密认定',
        content=f"涉密:{order.is_secret}"
    ))
    db.session.commit()
    create_task(order, '项目负责人', f'寄回旧件：{order.order_no}', 'return_ship', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/return-ship', methods=['POST'])
@login_required
def api_return_ship(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.return_tracking_no = data.get('tracking_no')
    order.status = 'pending_supplier_sign'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='项目负责人',
        action='寄回旧件',
        content=f"物流单号:{data.get('tracking_no')}"
    ))
    db.session.commit()
    create_task(order, '供应商', f'签收旧件：{order.order_no}', 'supplier_sign', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/supplier-sign', methods=['POST'])
@login_required
def api_supplier_sign(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    order.supplier_receive_confirm = True
    order.status = 'pending_settlement'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='供应商',
        action='签收旧件',
        content='供应商已确认收到返还备件'
    ))
    db.session.commit()
    create_task(order, '一级备件管理员', f'生成结算单：{order.order_no}', 'settlement', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/settlement', methods=['POST'])
@login_required
def api_settlement(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    order.settlement_amount = data.get('amount', order.purchase_price * order.quantity)
    order.diff_amount = data.get('diff_amount', 0)
    order.settlement_file = data.get('file')
    order.status = 'pending_finance'
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='一级备件管理员',
        action='生成结算单',
        content=f"结算金额:{order.settlement_amount}"
    ))
    db.session.commit()
    create_task(order, '财务', f'财务审核：{order.order_no}', 'finance_audit', f'/replacement/orders/{order.id}')
    return jsonify({'code': 0})

@replacement_bp.route('/api/order/<int:order_id>/finance-audit', methods=['POST'])
@login_required
def api_finance_audit(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    data = request.json
    action = data.get('action')
    opinion = data.get('opinion', '')
    if action == 'approve':
        order.finance_approve = True
        order.finance_pay_time = datetime.utcnow()
        order.status = 'completed'
        order.is_closed = True
        order.closed_time = datetime.utcnow()
        order.closed_by = current_user.id
        log_action = '财务审核通过，支付完成，流程闭环'
    else:
        order.status = 'pending_settlement'
        log_action = '财务审核退回'
        create_task(order, '一级备件管理员', f'结算单退回修改：{order.order_no}', 'settlement', f'/replacement/orders/{order.id}')
    db.session.add(ReplacementLog(
        order_id=order.id,
        operator_id=current_user.id,
        operator_role='财务',
        action=log_action,
        content=opinion
    ))
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 文件上传 ----------
@replacement_bp.route('/api/order/<int:order_id>/upload', methods=['POST'])
@login_required
def upload_attachment(order_id):
    order = ReplacementOrder.query.get_or_404(order_id)
    if 'file' not in request.files:
        return jsonify({'code': 1, 'msg': '未选择文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'code': 1, 'msg': '未选择文件'}), 400
    if not allowed_file(file.filename):
        return jsonify({'code': 1, 'msg': '文件类型不允许'}), 400
    
    filename = secure_filename(file.filename)
    unique_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}_{filename}"
    upload_folder = current_app.config['UPLOAD_FOLDER']
    filepath = os.path.join(upload_folder, unique_name)
    file.save(filepath)
    
    attachment = Attachment(
        filename=filename,
        filepath=f'/static/uploads/{unique_name}',
        file_type=file.content_type,
        order_id=order.id,
        uploader_id=current_user.id,
        remark=request.form.get('remark', '')
    )
    db.session.add(attachment)
    db.session.commit()
    return jsonify({'code': 0, 'id': attachment.id, 'url': attachment.filepath})