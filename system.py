# system.py
from flask import Blueprint, render_template
from flask_login import login_required
from models import Role
from utils import permission_required

system_bp = Blueprint('system', __name__, template_folder='templates')

@system_bp.route('/users')
@login_required
def user_list():
    return render_template('system/user_list.html')

@system_bp.route('/roles')
@login_required
def role_list():
    return render_template('system/role_list.html')

@system_bp.route('/departments')
@login_required
def dept_list():
    return render_template('system/dept_list.html')

@system_bp.route('/menus')
@login_required
def menu_list():
    return render_template('system/menu_list.html')

# 新增角色权限配置页面
@system_bp.route('/role-permissions')
@login_required
@permission_required('system:permission:edit')
def role_permissions():
    roles = Role.query.all()
    return render_template('system/role_permissions.html', roles=roles)