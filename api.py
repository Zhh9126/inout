# api.py
import io
import uuid
import json
import pandas as pd
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_login import current_user, login_required
from models import db, Gateway, Tag, Warehouse, Location, ProductCategory, Unit, Product
from models import User, Role, Department, Menu, InboundOrder, InboundItem, OutboundOrder, OutboundItem
from models import Stock, StockLedger
from models import Supplier, Contract, SupplierProduct, PurchaseOrder, PurchaseOrderItem
from models import ReplacementOrder, ReplacementLog, InquiryRecord, ReturnApplication, Attachment, Task
from models import Permission
from utils import permission_required

api_bp = Blueprint('api', __name__, url_prefix='/api')

# ---------- 硬件模拟 ----------
@api_bp.route('/LightTurnOn')
def light_turn_on():
    tagid = request.args.get('tagid')
    return jsonify({'Status': 'OK', 'TagID': tagid})

@api_bp.route('/LightTurnOff')
def light_turn_off():
    return jsonify({'Status': 'OK'})

@api_bp.route('/FreshTag')
def fresh_tag():
    return jsonify({'Status': 'OK'})

# ---------- 模板下载 ----------
@api_bp.route('/template/<string:type>')
def download_template(type):
    output = io.BytesIO()
    if type == 'tag':
        df = pd.DataFrame(columns=['标签ID', '网关序号', '模板编号'])
    elif type == 'location':
        df = pd.DataFrame(columns=['库位编码', '仓库编号', '标签ID', '类型(tag/scale)'])
    elif type == 'product':
        df = pd.DataFrame(columns=['产品编码', '产品名称', '规格', '类别编号', '单位编号', '库存下限', '库存上限'])
    elif type == 'inbound':
        df = pd.DataFrame(columns=['申请单序号', '入库类型', '操作员编号', '备注', '产品序号', '库位编码', '数量'])
    elif type == 'outbound':
        df = pd.DataFrame(columns=['申请单序号', '出库类型', '操作员编号', '备注', '产品序号', '库位编码', '数量'])
    else:
        return jsonify({'code': 1})
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return send_file(output, download_name=f'{type}_template.xlsx', as_attachment=True)

# ---------- 导入（占位）----------
@api_bp.route('/import/tag', methods=['POST'])
def import_tag():
    return jsonify({'code': 0, 'success': 0, 'failed': 0})

@api_bp.route('/import/inbound', methods=['POST'])
def import_inbound():
    return jsonify({'code': 0})

# ---------- 网关 ----------
@api_bp.route('/gateways', methods=['GET'])
def get_gateways():
    gateways = Gateway.query.all()
    return jsonify([{
        'id': g.id, 'gateway_code': g.gateway_code, 'ip_address': g.ip_address,
        'location_desc': g.location_desc, 'status': g.status
    } for g in gateways])

@api_bp.route('/gateway', methods=['POST'])
@login_required
def create_gateway():
    data = request.json
    gw = Gateway(
        gateway_code=data['gateway_code'],
        ip_address=data.get('ip_address'),
        location_desc=data.get('location_desc')
    )
    db.session.add(gw)
    db.session.commit()
    return jsonify({'code': 0, 'id': gw.id})

@api_bp.route('/gateway/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_gateway(id):
    gw = Gateway.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(gw)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    gw.gateway_code = data.get('gateway_code', gw.gateway_code)
    gw.ip_address = data.get('ip_address', gw.ip_address)
    gw.location_desc = data.get('location_desc', gw.location_desc)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 仓库 ----------
@api_bp.route('/warehouses', methods=['GET'])
def get_warehouses():
    whs = Warehouse.query.all()
    return jsonify([{'id': w.id, 'code': w.code, 'name': w.name, 'address': w.address} for w in whs])

@api_bp.route('/warehouse', methods=['POST'])
@login_required
def create_warehouse():
    data = request.json
    wh = Warehouse(code=data['code'], name=data['name'], address=data.get('address'))
    db.session.add(wh)
    db.session.commit()
    return jsonify({'code': 0, 'id': wh.id})

@api_bp.route('/warehouse/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_warehouse(id):
    wh = Warehouse.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(wh)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    wh.code = data.get('code', wh.code)
    wh.name = data.get('name', wh.name)
    wh.address = data.get('address', wh.address)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 标签 ----------
@api_bp.route('/tags', methods=['GET'])
def get_tags():
    tags = Tag.query.all()
    return jsonify([{
        'id': t.id, 'tag_id': t.tag_id, 'gateway_id': t.gateway_id,
        'gateway_code': t.gateway.gateway_code if t.gateway else '',
        'template_id': t.template_id, 'battery': t.battery,
        'temperature': t.temperature, 'rssi': t.rssi
    } for t in tags])

@api_bp.route('/tag', methods=['POST'])
@login_required
def create_tag():
    data = request.json
    tag = Tag(
        tag_id=data['tag_id'],
        gateway_id=data.get('gateway_id'),
        template_id=data.get('template_id', 1)
    )
    db.session.add(tag)
    db.session.commit()
    return jsonify({'code': 0, 'id': tag.id})

@api_bp.route('/tag/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_tag(id):
    tag = Tag.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(tag)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    tag.tag_id = data.get('tag_id', tag.tag_id)
    tag.gateway_id = data.get('gateway_id', tag.gateway_id)
    tag.template_id = data.get('template_id', tag.template_id)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 库位 ----------
@api_bp.route('/locations', methods=['GET'])
def get_locations():
    locs = Location.query.all()
    return jsonify([{
        'id': l.id, 'code': l.code, 'warehouse_id': l.warehouse_id,
        'warehouse_name': l.warehouse.name if l.warehouse else '',
        'tag_id': l.tag_id, 'tag_code': l.tag.tag_id if l.tag else '',
        'is_frozen': l.is_frozen, 'location_type': l.location_type
    } for l in locs])

@api_bp.route('/location', methods=['POST'])
@login_required
def create_location():
    data = request.json
    loc = Location(
        code=data['code'],
        warehouse_id=data['warehouse_id'],
        tag_id=data.get('tag_id'),
        location_type=data.get('location_type', 'tag')
    )
    db.session.add(loc)
    db.session.commit()
    return jsonify({'code': 0, 'id': loc.id})

@api_bp.route('/location/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_location(id):
    loc = Location.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(loc)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    loc.code = data.get('code', loc.code)
    loc.warehouse_id = data.get('warehouse_id', loc.warehouse_id)
    loc.tag_id = data.get('tag_id', loc.tag_id)
    loc.location_type = data.get('location_type', loc.location_type)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 产品类别 ----------
@api_bp.route('/product-categories', methods=['GET'])
def get_categories():
    cats = ProductCategory.query.all()
    return jsonify([{'id': c.id, 'code': c.code, 'name': c.name} for c in cats])

@api_bp.route('/product-category', methods=['POST'])
@login_required
def create_category():
    data = request.json
    cat = ProductCategory(code=data['code'], name=data['name'])
    db.session.add(cat)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/product-category/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_category(id):
    cat = ProductCategory.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(cat)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    cat.code = data.get('code', cat.code)
    cat.name = data.get('name', cat.name)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 计量单位 ----------
@api_bp.route('/units', methods=['GET'])
def get_units():
    units = Unit.query.all()
    return jsonify([{'id': u.id, 'code': u.code, 'name': u.name} for u in units])

@api_bp.route('/unit', methods=['POST'])
@login_required
def create_unit():
    data = request.json
    u = Unit(code=data['code'], name=data['name'])
    db.session.add(u)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/unit/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_unit(id):
    u = Unit.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(u)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    u.code = data.get('code', u.code)
    u.name = data.get('name', u.name)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 产品 ----------
@api_bp.route('/products', methods=['GET'])
def get_products():
    products = Product.query.all()
    return jsonify([{
        'id': p.id, 'code': p.code, 'name': p.name, 'spec': p.spec,
        'category_id': p.category_id, 'unit_id': p.unit_id,
        'min_stock': p.min_stock, 'max_stock': p.max_stock
    } for p in products])

@api_bp.route('/product', methods=['POST'])
@login_required
def create_product():
    data = request.json
    p = Product(
        code=data['code'],
        name=data['name'],
        spec=data.get('spec'),
        category_id=data.get('category_id'),
        unit_id=data.get('unit_id'),
        min_stock=data.get('min_stock', 0),
        max_stock=data.get('max_stock', 0)
    )
    db.session.add(p)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/product/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_product(id):
    p = Product.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(p)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    p.name = data.get('name', p.name)
    p.spec = data.get('spec', p.spec)
    p.category_id = data.get('category_id', p.category_id)
    p.unit_id = data.get('unit_id', p.unit_id)
    p.min_stock = data.get('min_stock', p.min_stock)
    p.max_stock = data.get('max_stock', p.max_stock)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 员工 ----------
@api_bp.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([{
        'id': u.id, 'username': u.username, 'realname': u.realname,
        'department': u.department.name if u.department else '',
        'role': u.role.name if u.role else '', 'is_active': u.is_active
    } for u in users])

@api_bp.route('/user', methods=['POST'])
@login_required
def create_user():
    data = request.json
    u = User(
        username=data['username'],
        realname=data.get('realname'),
        department_id=data.get('department_id'),
        role_id=data.get('role_id')
    )
    u.set_password(data.get('password', '123456'))
    db.session.add(u)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/user/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_user(id):
    u = User.query.get_or_404(id)
    if request.method == 'DELETE':
        u.is_active = False
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    u.username = data.get('username', u.username)
    u.realname = data.get('realname', u.realname)
    u.department_id = data.get('department_id', u.department_id)
    u.role_id = data.get('role_id', u.role_id)
    if data.get('password'):
        u.set_password(data['password'])
    if 'special_permissions' in data:
        u.special_permissions = []
        for item in data['special_permissions']:
            perm = Permission.query.filter_by(code=item['code']).first()
            if perm:
                u.special_permissions.append(perm)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/user/<int:user_id>/permissions', methods=['GET'])
@login_required
def get_user_permissions(user_id):
    u = User.query.get_or_404(user_id)
    result = []
    for perm in u.special_permissions:
        result.append({'code': perm.code, 'granted': True})
    return jsonify(result)

# ---------- 角色 ----------
@api_bp.route('/roles', methods=['GET'])
def get_roles():
    roles = Role.query.all()
    return jsonify([{
        'id': r.id, 'name': r.name, 'can_edit': r.can_edit,
        'can_audit': r.can_audit, 'can_operate': r.can_operate
    } for r in roles])

@api_bp.route('/role', methods=['POST'])
@login_required
def create_role():
    data = request.json
    r = Role(
        name=data['name'],
        can_edit=data.get('can_edit', False),
        can_audit=data.get('can_audit', False),
        can_operate=data.get('can_operate', False)
    )
    db.session.add(r)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/role/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_role(id):
    r = Role.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(r)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    r.name = data.get('name', r.name)
    r.can_edit = data.get('can_edit', r.can_edit)
    r.can_audit = data.get('can_audit', r.can_audit)
    r.can_operate = data.get('can_operate', r.can_operate)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 部门 ----------
@api_bp.route('/departments', methods=['GET'])
def get_departments():
    depts = Department.query.all()
    return jsonify([{'id': d.id, 'name': d.name, 'parent_id': d.parent_id} for d in depts])

@api_bp.route('/department', methods=['POST'])
@login_required
def create_department():
    data = request.json
    dept = Department(name=data['name'], parent_id=data.get('parent_id'))
    db.session.add(dept)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/department/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_department(id):
    dept = Department.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(dept)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    dept.name = data.get('name', dept.name)
    dept.parent_id = data.get('parent_id', dept.parent_id)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 菜单 ----------
@api_bp.route('/menus', methods=['GET'])
def get_menus():
    menus = Menu.query.order_by(Menu.order).all()
    return jsonify([{
        'id': m.id, 'name': m.name, 'url': m.url,
        'parent_id': m.parent_id, 'icon': m.icon, 'order': m.order
    } for m in menus])

@api_bp.route('/menu', methods=['POST'])
@login_required
def create_menu():
    data = request.json
    m = Menu(
        name=data['name'],
        url=data.get('url'),
        parent_id=data.get('parent_id'),
        icon=data.get('icon'),
        order=data.get('order', 0)
    )
    db.session.add(m)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/menu/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_menu(id):
    m = Menu.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(m)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    m.name = data.get('name', m.name)
    m.url = data.get('url', m.url)
    m.parent_id = data.get('parent_id', m.parent_id)
    m.icon = data.get('icon', m.icon)
    m.order = data.get('order', m.order)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 供应商 ----------
@api_bp.route('/suppliers', methods=['GET'])
def get_suppliers():
    suppliers = Supplier.query.filter_by(status='active').all()
    return jsonify([{
        'id': s.id, 'code': s.code, 'name': s.name,
        'contact_person': s.contact_person, 'phone': s.phone,
        'email': s.email, 'status': s.status
    } for s in suppliers])

@api_bp.route('/supplier', methods=['POST'])
@login_required
def create_supplier():
    data = request.json
    supplier = Supplier(
        code=data['code'],
        name=data['name'],
        contact_person=data.get('contact_person'),
        phone=data.get('phone'),
        email=data.get('email'),
        address=data.get('address'),
        bank_account=data.get('bank_account'),
        tax_id=data.get('tax_id')
    )
    db.session.add(supplier)
    db.session.commit()
    return jsonify({'code': 0, 'id': supplier.id})

@api_bp.route('/supplier/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_supplier(id):
    supplier = Supplier.query.get_or_404(id)
    if request.method == 'DELETE':
        supplier.status = 'inactive'
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    supplier.name = data.get('name', supplier.name)
    supplier.contact_person = data.get('contact_person', supplier.contact_person)
    supplier.phone = data.get('phone', supplier.phone)
    supplier.email = data.get('email', supplier.email)
    supplier.address = data.get('address', supplier.address)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 合同 ----------
@api_bp.route('/contracts', methods=['GET'])
def get_contracts():
    contracts = Contract.query.order_by(Contract.created_at.desc()).all()
    return jsonify([{
        'id': c.id, 'contract_no': c.contract_no, 'title': c.title,
        'supplier_id': c.supplier_id, 'supplier_name': c.supplier.name if c.supplier else '',
        'sign_date': c.sign_date.isoformat() if c.sign_date else None,
        'expire_date': c.expire_date.isoformat() if c.expire_date else None,
        'total_amount': c.total_amount, 'status': c.status
    } for c in contracts])

@api_bp.route('/contract', methods=['POST'])
@login_required
def create_contract():
    data = request.json
    contract = Contract(
        contract_no=data['contract_no'],
        supplier_id=data['supplier_id'],
        title=data.get('title'),
        sign_date=datetime.strptime(data['sign_date'], '%Y-%m-%d').date() if data.get('sign_date') else None,
        expire_date=datetime.strptime(data['expire_date'], '%Y-%m-%d').date() if data.get('expire_date') else None,
        total_amount=data.get('total_amount', 0),
        terms=data.get('terms')
    )
    db.session.add(contract)
    db.session.commit()
    return jsonify({'code': 0, 'id': contract.id})

@api_bp.route('/contract/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_contract(id):
    c = Contract.query.get_or_404(id)
    if request.method == 'DELETE':
        c.status = 'terminated'
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    c.title = data.get('title', c.title)
    c.supplier_id = data.get('supplier_id', c.supplier_id)
    if data.get('sign_date'):
        c.sign_date = datetime.strptime(data['sign_date'], '%Y-%m-%d').date()
    if data.get('expire_date'):
        c.expire_date = datetime.strptime(data['expire_date'], '%Y-%m-%d').date()
    c.total_amount = data.get('total_amount', c.total_amount)
    c.terms = data.get('terms', c.terms)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 供应商产品报价 ----------
@api_bp.route('/supplier-products', methods=['GET'])
def get_supplier_products():
    supplier_id = request.args.get('supplier_id', type=int)
    product_id = request.args.get('product_id', type=int)
    query = SupplierProduct.query
    if supplier_id:
        query = query.filter(SupplierProduct.supplier_id == supplier_id)
    if product_id:
        query = query.filter(SupplierProduct.product_id == product_id)
    items = query.all()
    return jsonify([{
        'id': sp.id,
        'supplier_id': sp.supplier_id,
        'supplier_name': sp.supplier.name,
        'product_id': sp.product_id,
        'product_name': sp.product.name,
        'price': sp.price,
        'currency': sp.currency,
        'min_order_qty': sp.min_order_qty,
        'lead_time_days': sp.lead_time_days,
        'is_preferred': sp.is_preferred
    } for sp in items])

@api_bp.route('/supplier-product', methods=['POST'])
@login_required
def create_supplier_product():
    data = request.json
    sp = SupplierProduct(
        supplier_id=data['supplier_id'],
        product_id=data['product_id'],
        price=data['price'],
        currency=data.get('currency', 'CNY'),
        min_order_qty=data.get('min_order_qty', 1),
        lead_time_days=data.get('lead_time_days'),
        is_preferred=data.get('is_preferred', False),
        remark=data.get('remark')
    )
    db.session.add(sp)
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/supplier-product/<int:id>', methods=['PUT', 'DELETE'])
@login_required
def modify_supplier_product(id):
    sp = SupplierProduct.query.get_or_404(id)
    if request.method == 'DELETE':
        db.session.delete(sp)
        db.session.commit()
        return jsonify({'code': 0})
    data = request.json
    sp.price = data.get('price', sp.price)
    sp.min_order_qty = data.get('min_order_qty', sp.min_order_qty)
    sp.lead_time_days = data.get('lead_time_days', sp.lead_time_days)
    sp.is_preferred = data.get('is_preferred', sp.is_preferred)
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 智能比价 ----------
@api_bp.route('/best-supplier/<int:product_id>')
def get_best_supplier(product_id):
    quotes = SupplierProduct.query.filter_by(product_id=product_id).join(Supplier).filter(Supplier.status=='active').all()
    if not quotes:
        return jsonify({'code': 1, 'msg': '无可用供应商'})
    preferred = [q for q in quotes if q.is_preferred]
    if preferred:
        best = min(preferred, key=lambda x: x.price)
    else:
        best = min(quotes, key=lambda x: x.price)
    return jsonify({
        'code': 0,
        'supplier_id': best.supplier_id,
        'supplier_name': best.supplier.name,
        'price': best.price,
        'currency': best.currency,
        'lead_time_days': best.lead_time_days
    })

# ---------- 采购订单 ----------
@api_bp.route('/purchase-orders', methods=['GET'])
def get_purchase_orders():
    orders = PurchaseOrder.query.order_by(PurchaseOrder.order_date.desc()).all()
    return jsonify([{
        'id': o.id, 'order_no': o.order_no, 'supplier_name': o.supplier.name if o.supplier else '',
        'total_amount': o.total_amount, 'status': o.status,
        'order_date': o.order_date.strftime('%Y-%m-%d %H:%M')
    } for o in orders])

@api_bp.route('/purchase-order', methods=['POST'])
@login_required
def create_purchase_order():
    data = request.json
    order = PurchaseOrder(
        order_no='PO' + datetime.now().strftime('%Y%m%d%H%M%S') + uuid.uuid4().hex[:4].upper(),
        supplier_id=data['supplier_id'],
        purchaser_id=current_user.id,
        expected_date=datetime.strptime(data['expected_date'], '%Y-%m-%d').date() if data.get('expected_date') else None,
        status=1,
        remark=data.get('remark')
    )
    db.session.add(order)
    db.session.flush()
    total = 0
    for item_data in data['items']:
        amount = item_data['unit_price'] * item_data['quantity']
        total += amount
        item = PurchaseOrderItem(
            order_id=order.id,
            product_id=item_data['product_id'],
            quantity=item_data['quantity'],
            unit_price=item_data['unit_price'],
            amount=amount
        )
        db.session.add(item)
    order.total_amount = total
    db.session.commit()
    return jsonify({'code': 0, 'order_id': order.id})

# ---------- 待办任务 ----------
@api_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    tasks = Task.query.filter_by(assignee_id=current_user.id, status='pending').order_by(Task.created_at.desc()).all()
    return jsonify([{
        'id': t.id,
        'title': t.title,
        'task_type': t.task_type,
        'target_url': t.target_url,
        'created_at': t.created_at.strftime('%Y-%m-%d %H:%M')
    } for t in tasks])

@api_bp.route('/task/<int:task_id>/complete', methods=['POST'])
@login_required
def complete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.assignee_id != current_user.id:
        return jsonify({'code': 403}), 403
    task.status = 'completed'
    task.completed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'code': 0})

# ---------- 报表导出 ----------
@api_bp.route('/export/stock')
def export_stock():
    stocks = Stock.query.all()
    data = []
    for s in stocks:
        data.append({
            '库位编码': s.location.code if s.location else '',
            '产品名称': s.product.name if s.product else '',
            '规格': s.product.spec if s.product else '',
            '库存数量': s.quantity,
            '最后更新': s.updated_at.strftime('%Y-%m-%d %H:%M') if s.updated_at else ''
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as w:
        df.to_excel(w, index=False, sheet_name='库存清单')
    output.seek(0)
    return send_file(output, download_name='stock_list.xlsx', as_attachment=True)

@api_bp.route('/export/product-stats')
def export_product_stats():
    products = Product.query.all()
    data = []
    for p in products:
        total = db.session.query(db.func.sum(Stock.quantity)).filter(Stock.product_id == p.id).scalar() or 0
        status = '正常'
        if total <= p.min_stock: status = '低于下限'
        elif total >= p.max_stock: status = '高于上限'
        data.append({'产品编码': p.code, '产品名称': p.name, '总库存': total,
                     '预警下限': p.min_stock, '状态': status})
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as w:
        df.to_excel(w, index=False, sheet_name='货品统计')
    output.seek(0)
    return send_file(output, download_name='product_stats.xlsx', as_attachment=True)

@api_bp.route('/export/inbound-report')
def export_inbound_report():
    items = db.session.query(InboundItem).join(InboundOrder).filter(InboundOrder.status == 4).all()
    data = []
    for item in items:
        data.append({
            '单号': item.order.order_no,
            '产品': item.product.name if item.product else '',
            '库位': item.location.code if item.location else '',
            '数量': item.actual_quantity or item.quantity,
            '类型': item.order.inbound_type,
            '完成时间': item.order.completed_at.strftime('%Y-%m-%d %H:%M') if item.order.completed_at else ''
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as w:
        df.to_excel(w, index=False, sheet_name='入库报表')
    output.seek(0)
    return send_file(output, download_name='inbound_report.xlsx', as_attachment=True)

@api_bp.route('/export/outbound-report')
def export_outbound_report():
    items = db.session.query(OutboundItem).join(OutboundOrder).filter(OutboundOrder.status == 4).all()
    data = []
    for item in items:
        data.append({
            '单号': item.order.order_no,
            '产品': item.product.name if item.product else '',
            '库位': item.location.code if item.location else '',
            '数量': item.actual_quantity or item.quantity,
            '类型': item.order.outbound_type,
            '完成时间': item.order.completed_at.strftime('%Y-%m-%d %H:%M') if item.order.completed_at else ''
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as w:
        df.to_excel(w, index=False, sheet_name='出库报表')
    output.seek(0)
    return send_file(output, download_name='outbound_report.xlsx', as_attachment=True)

@api_bp.route('/export/ledger')
def export_ledger():
    ledgers = StockLedger.query.order_by(StockLedger.created_at.desc()).limit(5000).all()
    data = []
    for lg in ledgers:
        data.append({
            '时间': lg.created_at.strftime('%Y-%m-%d %H:%M') if lg.created_at else '',
            '单号': lg.ref_no,
            '产品': lg.product.name if lg.product else '',
            '库位': lg.location.code if lg.location else '',
            '变动前': lg.before_qty,
            '变动量': lg.change_qty,
            '变动后': lg.after_qty,
            '操作人': lg.operator.realname if lg.operator else ''
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as w:
        df.to_excel(w, index=False, sheet_name='台账记录')
    output.seek(0)
    return send_file(output, download_name='ledger.xlsx', as_attachment=True)

# ---------- 权限管理 ----------
@api_bp.route('/permissions', methods=['GET'])
def get_permissions():
    perms = Permission.query.all()
    return jsonify([{'id': p.id, 'code': p.code, 'name': p.name, 'category': p.category} for p in perms])

@api_bp.route('/role/<int:role_id>/permissions', methods=['GET'])
def get_role_permissions(role_id):
    role = Role.query.get_or_404(role_id)
    return jsonify([p.code for p in role.permissions])

@api_bp.route('/role/<int:role_id>/permissions', methods=['PUT'])
@login_required
@permission_required('system:permission:edit')
def set_role_permissions(role_id):
    role = Role.query.get_or_404(role_id)
    data = request.json
    perms = Permission.query.filter(Permission.code.in_(data['permissions'])).all()
    role.permissions = perms
    db.session.commit()
    return jsonify({'code': 0})

@api_bp.route('/supplier/<int:supplier_id>/permissions', methods=['GET'])
def get_supplier_permissions(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    return jsonify([p.code for p in supplier.permissions])

@api_bp.route('/supplier/<int:supplier_id>/permissions', methods=['PUT'])
@login_required
@permission_required('system:permission:edit')
def set_supplier_permissions(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    data = request.json
    perms = Permission.query.filter(Permission.code.in_(data['permissions'])).all()
    supplier.permissions = perms
    db.session.commit()
    return jsonify({'code': 0})