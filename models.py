# models.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ---------- 系统管理 ----------
class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    users = db.relationship('User', backref='department', lazy='dynamic')

class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    can_edit = db.Column(db.Boolean, default=False)
    can_audit = db.Column(db.Boolean, default=False)
    can_operate = db.Column(db.Boolean, default=False)
    users = db.relationship('User', backref='role', lazy='dynamic')
    # 权限关联
    permissions = db.relationship('Permission', secondary='role_permissions', backref='roles')

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(256))
    realname = db.Column(db.String(64))
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # 特殊权限关联
    special_permissions = db.relationship('Permission', secondary='user_permissions', backref='users')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_permission(self, perm_code):
        if not self.is_active:
            return False
        if self.role and self.role.name == '超级管理员':
            return True
        # 检查用户特殊权限（禁止优先，此处简化处理）
        for perm in self.special_permissions:
            if perm.code == perm_code:
                return True
        # 检查角色权限
        if self.role:
            for perm in self.role.permissions:
                if perm.code == perm_code:
                    return True
        # 检查供应商权限（如果用户关联了供应商）
        if hasattr(self, 'supplier') and self.supplier:
            for perm in self.supplier.permissions:
                if perm.code == perm_code:
                    return True
        return False

# ---------- 权限管理 ----------
class Permission(db.Model):
    __tablename__ = 'permissions'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(128), nullable=False)
    category = db.Column(db.String(64))
    description = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 角色-权限关联表
role_permissions = db.Table('role_permissions',
    db.Column('role_id', db.Integer, db.ForeignKey('roles.id'), primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'), primary_key=True)
)

# 供应商-权限关联表
supplier_permissions = db.Table('supplier_permissions',
    db.Column('supplier_id', db.Integer, db.ForeignKey('suppliers.id'), primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'), primary_key=True)
)

# 用户-特殊权限关联表
user_permissions = db.Table('user_permissions',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'), primary_key=True),
    db.Column('granted', db.Boolean, default=True)
)

# ---------- 硬件基础设施 ----------
class Gateway(db.Model):
    __tablename__ = 'gateways'
    id = db.Column(db.Integer, primary_key=True)
    gateway_code = db.Column(db.String(32), unique=True, nullable=False)
    ip_address = db.Column(db.String(64))
    location_desc = db.Column(db.String(128))
    status = db.Column(db.String(16), default='active')
    tags = db.relationship('Tag', backref='gateway', lazy='dynamic')

class Tag(db.Model):
    __tablename__ = 'tags'
    id = db.Column(db.Integer, primary_key=True)
    tag_id = db.Column(db.String(32), unique=True, nullable=False)
    gateway_id = db.Column(db.Integer, db.ForeignKey('gateways.id'))
    template_id = db.Column(db.Integer, default=1)
    last_heartbeat = db.Column(db.DateTime)
    battery = db.Column(db.Integer)
    temperature = db.Column(db.Integer)
    rssi = db.Column(db.Integer)
    location = db.relationship('Location', backref='tag', uselist=False)

# ---------- 仓库与库位 ----------
class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    address = db.Column(db.String(128))
    locations = db.relationship('Location', backref='warehouse', lazy='dynamic')

class Location(db.Model):
    __tablename__ = 'locations'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id'), unique=True)
    is_frozen = db.Column(db.Boolean, default=False)
    capacity = db.Column(db.Float, default=0)
    location_type = db.Column(db.String(16), default='tag')
    stocks = db.relationship('Stock', backref='location', lazy='dynamic')

# ---------- 产品基础数据 ----------
class ProductCategory(db.Model):
    __tablename__ = 'product_categories'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    products = db.relationship('Product', backref='category', lazy='dynamic')

class Unit(db.Model):
    __tablename__ = 'units'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(16), unique=True, nullable=False)
    name = db.Column(db.String(32), nullable=False)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(128), nullable=False)
    spec = db.Column(db.String(64))
    category_id = db.Column(db.Integer, db.ForeignKey('product_categories.id'))
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    min_stock = db.Column(db.Float, default=0)
    max_stock = db.Column(db.Float, default=0)
    stocks = db.relationship('Stock', backref='product', lazy='dynamic')

# ---------- 库存核心 ----------
class Stock(db.Model):
    __tablename__ = 'stocks'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    quantity = db.Column(db.Float, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# ---------- 任务单据（出入库等）----------
class InboundOrder(db.Model):
    __tablename__ = 'inbound_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    inbound_type = db.Column(db.Integer, default=1)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    auditor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    remark = db.Column(db.String(256))
    items = db.relationship('InboundItem', backref='order', lazy='dynamic')
    operator = db.relationship('User', foreign_keys=[operator_id])
    creator = db.relationship('User', foreign_keys=[creator_id])
    auditor = db.relationship('User', foreign_keys=[auditor_id])

class InboundItem(db.Model):
    __tablename__ = 'inbound_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('inbound_orders.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    quantity = db.Column(db.Float, nullable=False)
    actual_quantity = db.Column(db.Float)
    status = db.Column(db.Integer, default=0)
    product = db.relationship('Product')
    location = db.relationship('Location')

class OutboundOrder(db.Model):
    __tablename__ = 'outbound_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    outbound_type = db.Column(db.Integer, default=1)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    auditor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    remark = db.Column(db.String(256))
    items = db.relationship('OutboundItem', backref='order', lazy='dynamic')
    operator = db.relationship('User', foreign_keys=[operator_id])
    creator = db.relationship('User', foreign_keys=[creator_id])
    auditor = db.relationship('User', foreign_keys=[auditor_id])

class OutboundItem(db.Model):
    __tablename__ = 'outbound_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('outbound_orders.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    quantity = db.Column(db.Float, nullable=False)
    actual_quantity = db.Column(db.Float)
    status = db.Column(db.Integer, default=0)
    product = db.relationship('Product')
    location = db.relationship('Location')

class MoveOrder(db.Model):
    __tablename__ = 'move_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    from_location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    to_location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    quantity = db.Column(db.Float, nullable=False)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    auditor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    product = db.relationship('Product')
    from_location = db.relationship('Location', foreign_keys=[from_location_id])
    to_location = db.relationship('Location', foreign_keys=[to_location_id])
    operator = db.relationship('User', foreign_keys=[operator_id])
    creator = db.relationship('User', foreign_keys=[creator_id])
    auditor = db.relationship('User', foreign_keys=[auditor_id])

class InventoryOrder(db.Model):
    __tablename__ = 'inventory_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    auditor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    items = db.relationship('InventoryItem', backref='order', lazy='dynamic')
    creator = db.relationship('User', foreign_keys=[creator_id])
    auditor = db.relationship('User', foreign_keys=[auditor_id])

class InventoryItem(db.Model):
    __tablename__ = 'inventory_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('inventory_orders.id'))
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    book_quantity = db.Column(db.Float)
    actual_quantity = db.Column(db.Float)
    diff_quantity = db.Column(db.Float)
    status = db.Column(db.Integer, default=0)
    location = db.relationship('Location')
    product = db.relationship('Product')

class StockLedger(db.Model):
    __tablename__ = 'stock_ledger'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    change_type = db.Column(db.String(32))
    ref_no = db.Column(db.String(32))
    before_qty = db.Column(db.Float)
    change_qty = db.Column(db.Float)
    after_qty = db.Column(db.Float)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    product = db.relationship('Product')
    location = db.relationship('Location')
    operator = db.relationship('User')

# ---------- 菜单 ----------
class Menu(db.Model):
    __tablename__ = 'menus'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    url = db.Column(db.String(128))
    parent_id = db.Column(db.Integer, db.ForeignKey('menus.id'))
    icon = db.Column(db.String(32))
    order = db.Column(db.Integer, default=0)
    children = db.relationship('Menu', backref=db.backref('parent', remote_side=[id]))

# ---------- 供应商与采购 ----------
class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(128), nullable=False)
    contact_person = db.Column(db.String(64))
    phone = db.Column(db.String(32))
    email = db.Column(db.String(64))
    address = db.Column(db.String(256))
    bank_account = db.Column(db.String(64))
    tax_id = db.Column(db.String(32))
    status = db.Column(db.String(16), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    products = db.relationship('SupplierProduct', backref='supplier', lazy='dynamic')
    contracts = db.relationship('Contract', backref='supplier', lazy='dynamic')
    purchase_orders = db.relationship('PurchaseOrder', backref='supplier', lazy='dynamic')
    permissions = db.relationship('Permission', secondary='supplier_permissions', backref='suppliers')

class Contract(db.Model):
    __tablename__ = 'contracts'
    id = db.Column(db.Integer, primary_key=True)
    contract_no = db.Column(db.String(64), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    title = db.Column(db.String(256))
    sign_date = db.Column(db.Date)
    expire_date = db.Column(db.Date)
    total_amount = db.Column(db.Float, default=0.0)
    terms = db.Column(db.Text)
    attachment = db.Column(db.String(256))
    status = db.Column(db.String(16), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SupplierProduct(db.Model):
    __tablename__ = 'supplier_products'
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    price = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(8), default='CNY')
    min_order_qty = db.Column(db.Float, default=1.0)
    lead_time_days = db.Column(db.Integer)
    is_preferred = db.Column(db.Boolean, default=False)
    remark = db.Column(db.String(256))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    product = db.relationship('Product')

class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    purchaser_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    expected_date = db.Column(db.Date)
    total_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.Integer, default=1)
    remark = db.Column(db.String(256))
    items = db.relationship('PurchaseOrderItem', backref='order', lazy='dynamic')
    purchaser = db.relationship('User')

class PurchaseOrderItem(db.Model):
    __tablename__ = 'purchase_order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    amount = db.Column(db.Float)
    received_qty = db.Column(db.Float, default=0.0)
    status = db.Column(db.Integer, default=1)
    product = db.relationship('Product')

# ---------- 备件更换核心 ----------
class ReplacementOrder(db.Model):
    __tablename__ = 'replacement_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False)
    project_name = db.Column(db.String(128))
    project_leader_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    product_name = db.Column(db.String(128))
    spec = db.Column(db.String(64))
    quantity = db.Column(db.Float, default=1.0)
    reason = db.Column(db.Text)
    customer_sign_file = db.Column(db.String(256))
    status = db.Column(db.String(32), default='draft')
    level2_checker_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    level2_check_time = db.Column(db.DateTime)
    level2_opinion = db.Column(db.Text)
    dept_approver_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    dept_approve_time = db.Column(db.DateTime)
    dept_opinion = db.Column(db.Text)
    level1_reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    level1_review_time = db.Column(db.DateTime)
    level1_opinion = db.Column(db.Text)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    inquiry_records = db.Column(db.Text)
    purchase_price = db.Column(db.Float)
    sla_info = db.Column(db.String(256))
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'))
    delivery_no = db.Column(db.String(64))
    delivery_company = db.Column(db.String(64))
    expected_arrival = db.Column(db.DateTime)
    actual_arrival = db.Column(db.DateTime)
    accept_result = db.Column(db.String(32))
    accept_opinion = db.Column(db.Text)
    accept_files = db.Column(db.Text)
    install_info = db.Column(db.Text)
    old_part_type = db.Column(db.String(32))
    return_apply_id = db.Column(db.Integer, db.ForeignKey('return_applications.id'))
    is_secret = db.Column(db.Boolean, default=False)
    return_tracking_no = db.Column(db.String(64))
    supplier_receive_confirm = db.Column(db.Boolean, default=False)
    settlement_amount = db.Column(db.Float)
    diff_amount = db.Column(db.Float)
    settlement_file = db.Column(db.String(256))
    finance_approve = db.Column(db.Boolean, default=False)
    finance_pay_time = db.Column(db.DateTime)
    is_closed = db.Column(db.Boolean, default=False)
    closed_time = db.Column(db.DateTime)
    closed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    logs = db.relationship('ReplacementLog', backref='order', lazy='dynamic')
    attachments = db.relationship('Attachment', backref='order', lazy='dynamic')
    project_leader = db.relationship('User', foreign_keys=[project_leader_id])
    level2_checker = db.relationship('User', foreign_keys=[level2_checker_id])
    dept_approver = db.relationship('User', foreign_keys=[dept_approver_id])
    level1_reviewer = db.relationship('User', foreign_keys=[level1_reviewer_id])
    supplier = db.relationship('Supplier', foreign_keys=[supplier_id])
    purchase_order = db.relationship('PurchaseOrder', foreign_keys=[purchase_order_id])
    return_apply = db.relationship('ReturnApplication', foreign_keys=[return_apply_id])

class ReplacementLog(db.Model):
    __tablename__ = 'replacement_logs'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('replacement_orders.id'))
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    operator_role = db.Column(db.String(32))
    action = db.Column(db.String(64))
    content = db.Column(db.Text)
    attachments = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class InquiryRecord(db.Model):
    __tablename__ = 'inquiry_records'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('replacement_orders.id'))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    price = db.Column(db.Float)
    sla_days = db.Column(db.Integer)
    quote_file = db.Column(db.String(256))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    supplier = db.relationship('Supplier')

class ReturnApplication(db.Model):
    __tablename__ = 'return_applications'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('replacement_orders.id'))
    return_type = db.Column(db.String(32))
    reason = db.Column(db.Text)
    old_part_sn = db.Column(db.String(64))
    status = db.Column(db.String(32), default='pending')
    level2_submit_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    level2_submit_time = db.Column(db.DateTime)
    level1_audit_result = db.Column(db.String(32))
    level1_audit_opinion = db.Column(db.Text)
    secret_confirm = db.Column(db.Boolean, default=False)
    tracking_no = db.Column(db.String(64))
    supplier_sign_time = db.Column(db.DateTime)

class Attachment(db.Model):
    __tablename__ = 'attachments'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256))
    filepath = db.Column(db.String(512))
    file_type = db.Column(db.String(32))
    order_id = db.Column(db.Integer, db.ForeignKey('replacement_orders.id'))
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    remark = db.Column(db.String(256))

# ---------- 待办任务 ----------
class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128), nullable=False)
    task_type = db.Column(db.String(32))
    target_url = db.Column(db.String(256))
    target_id = db.Column(db.Integer)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    assignee_role = db.Column(db.String(32))
    status = db.Column(db.String(16), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    assignee = db.relationship('User', backref='tasks')