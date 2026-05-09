# app.py
import os
from flask import Flask, render_template
from flask_migrate import Migrate
from flask_login import LoginManager, current_user
from config import Config
from models import db, User, Role, Permission
from utils import get_visible_menus_for_user

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录'

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 确保 instance 文件夹存在
    instance_path = os.path.join(app.root_path, 'instance')
    os.makedirs(instance_path, exist_ok=True)

    # 文件上传配置
    app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    Migrate(app, db)
    login_manager.init_app(app)

    # 自动初始化数据库（表结构 + 初始数据）
    with app.app_context():
        db.create_all()  # 创建所有表（如果不存在）
        init_permissions(app)  # 初始化权限数据
        init_admin_user(app)   # 初始化管理员账户

    # 注册蓝图
    from auth import auth_bp
    from dashboard import dashboard_bp
    from warehouse import warehouse_bp
    from product import product_bp
    from task import task_bp
    from report import report_bp
    from system import system_bp
    from api import api_bp
    from purchase import purchase_bp
    from replacement import replacement_bp
    from statistics import stat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(warehouse_bp, url_prefix='/warehouse')
    app.register_blueprint(product_bp, url_prefix='/product')
    app.register_blueprint(task_bp, url_prefix='/task')
    app.register_blueprint(report_bp, url_prefix='/report')
    app.register_blueprint(system_bp, url_prefix='/system')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(purchase_bp, url_prefix='/purchase')
    app.register_blueprint(replacement_bp, url_prefix='/replacement')
    app.register_blueprint(stat_bp, url_prefix='/statistics')

    # 上下文处理器：注入动态菜单
    @app.context_processor
    def inject_menus():
        if current_user.is_authenticated:
            return {'menus': get_visible_menus_for_user(current_user)}
        return {'menus': []}

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    return app

def init_permissions(app):
    """初始化权限数据"""
    from models import Permission
    permissions = [
        ('dashboard:view', '仪表盘查看', 'menu'),
        ('smart_screen:view', '智慧大屏查看', 'menu'),
        ('warehouse:group', '仓库设置分组', 'group'),
        ('warehouse:gateway:view', '网关管理查看', 'menu'),
        ('warehouse:gateway:edit', '网关管理编辑', 'button'),
        ('warehouse:tag:view', '标签管理查看', 'menu'),
        ('warehouse:tag:edit', '标签管理编辑', 'button'),
        ('warehouse:warehouse:view', '仓库管理查看', 'menu'),
        ('warehouse:warehouse:edit', '仓库管理编辑', 'button'),
        ('warehouse:location:view', '库位管理查看', 'menu'),
        ('warehouse:location:edit', '库位管理编辑', 'button'),
        ('product:group', '产品设置分组', 'group'),
        ('product:category:view', '产品类别查看', 'menu'),
        ('product:category:edit', '产品类别编辑', 'button'),
        ('product:unit:view', '计量单位查看', 'menu'),
        ('product:unit:edit', '计量单位编辑', 'button'),
        ('product:product:view', '产品管理查看', 'menu'),
        ('product:product:edit', '产品管理编辑', 'button'),
        ('task:group', '仓库作业分组', 'group'),
        ('task:inbound:view', '入库管理查看', 'menu'),
        ('task:inbound:edit', '入库管理编辑', 'button'),
        ('task:inbound:audit', '入库审核', 'button'),
        ('task:outbound:view', '出库管理查看', 'menu'),
        ('task:outbound:edit', '出库管理编辑', 'button'),
        ('task:outbound:audit', '出库审核', 'button'),
        ('task:move:view', '移库管理查看', 'menu'),
        ('task:move:edit', '移库管理编辑', 'button'),
        ('task:inventory:view', '盘点管理查看', 'menu'),
        ('task:inventory:edit', '盘点管理编辑', 'button'),
        ('purchase:group', '采购管理分组', 'group'),
        ('purchase:supplier:view', '供应商管理查看', 'menu'),
        ('purchase:supplier:edit', '供应商管理编辑', 'button'),
        ('purchase:contract:view', '合同管理查看', 'menu'),
        ('purchase:contract:edit', '合同管理编辑', 'button'),
        ('purchase:quote:view', '报价管理查看', 'menu'),
        ('purchase:quote:edit', '报价管理编辑', 'button'),
        ('purchase:order:view', '采购订单查看', 'menu'),
        ('purchase:order:create', '新建采购单', 'button'),
        ('purchase:order:edit', '采购订单编辑', 'button'),
        ('replacement:group', '备件更换分组', 'group'),
        ('replacement:order:view', '更换单管理查看', 'menu'),
        ('replacement:order:create', '发起更换申请', 'button'),
        ('replacement:order:audit', '更换审核', 'button'),
        ('report:group', '报表管理分组', 'group'),
        ('report:stock:view', '库存清单查看', 'menu'),
        ('report:product:view', '货品统计查看', 'menu'),
        ('report:inbound:view', '入库报表查看', 'menu'),
        ('report:outbound:view', '出库报表查看', 'menu'),
        ('report:ledger:view', '台账记录查看', 'menu'),
        ('statistics:dashboard:view', '统计看板查看', 'menu'),
        ('system:group', '系统设置分组', 'group'),
        ('system:user:view', '员工管理查看', 'menu'),
        ('system:user:edit', '员工管理编辑', 'button'),
        ('system:role:view', '角色管理查看', 'menu'),
        ('system:role:edit', '角色管理编辑', 'button'),
        ('system:dept:view', '部门管理查看', 'menu'),
        ('system:dept:edit', '部门管理编辑', 'button'),
        ('system:permission:edit', '权限分配编辑', 'button'),
    ]
    for code, name, category in permissions:
        if not Permission.query.filter_by(code=code).first():
            db.session.add(Permission(code=code, name=name, category=category))
    db.session.commit()
    print("权限数据初始化完成")

def init_admin_user(app):
    """初始化超级管理员账户"""
    from models import User, Role
    with app.app_context():
        # 创建超级管理员角色
        admin_role = Role.query.filter_by(name='超级管理员').first()
        if not admin_role:
            admin_role = Role(name='超级管理员', can_edit=True, can_audit=True, can_operate=True)
            db.session.add(admin_role)
            db.session.commit()
        # 赋予所有权限
        admin_role.permissions = Permission.query.all()
        db.session.commit()
        # 创建管理员用户
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', realname='系统管理员', role=admin_role)
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("管理员账户创建成功：admin / admin123")
        else:
            # 确保管理员角色正确
            admin_user.role = admin_role
            db.session.commit()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)