# utils.py
from functools import wraps
from flask import abort, current_app
from flask_login import current_user

def permission_required(perm_code):
    """检查当前用户是否拥有指定权限，无权限则返回 403"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not current_user.has_permission(perm_code):
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_visible_menus_for_user(user):
    """返回用户可见的菜单树（用于动态渲染侧边栏）"""
    # 所有菜单定义（可根据需要存入数据库，此处硬编码示例）
    all_menus = [
        # 主功能
        {'type': 'link', 'name': '仪表盘', 'url': '/', 'icon': 'tachometer-alt', 'perm': 'dashboard:view'},
        {'type': 'link', 'name': '智慧大屏', 'url': '/smart-screen', 'icon': 'chart-pie', 'perm': 'smart_screen:view'},
        
        # 仓库设置
        {'type': 'group', 'name': '仓库设置', 'perm': 'warehouse:group'},
        {'type': 'link', 'name': '网关管理', 'url': '/warehouse/gateways', 'icon': 'wifi', 'perm': 'warehouse:gateway:view', 'parent': '仓库设置'},
        {'type': 'link', 'name': '标签管理', 'url': '/warehouse/tags', 'icon': 'tag', 'perm': 'warehouse:tag:view', 'parent': '仓库设置'},
        {'type': 'link', 'name': '仓库管理', 'url': '/warehouse/warehouses', 'icon': 'warehouse', 'perm': 'warehouse:warehouse:view', 'parent': '仓库设置'},
        {'type': 'link', 'name': '库位管理', 'url': '/warehouse/locations', 'icon': 'map-pin', 'perm': 'warehouse:location:view', 'parent': '仓库设置'},
        
        # 产品设置
        {'type': 'group', 'name': '产品设置', 'perm': 'product:group'},
        {'type': 'link', 'name': '产品类别', 'url': '/product/categories', 'icon': 'folder-tree', 'perm': 'product:category:view', 'parent': '产品设置'},
        {'type': 'link', 'name': '计量单位', 'url': '/product/units', 'icon': 'balance-scale', 'perm': 'product:unit:view', 'parent': '产品设置'},
        {'type': 'link', 'name': '产品管理', 'url': '/product/products', 'icon': 'cube', 'perm': 'product:product:view', 'parent': '产品设置'},
        
        # 仓库作业
        {'type': 'group', 'name': '仓库作业', 'perm': 'task:group'},
        {'type': 'link', 'name': '入库管理', 'url': '/task/inbound', 'icon': 'sign-in-alt', 'perm': 'task:inbound:view', 'parent': '仓库作业'},
        {'type': 'link', 'name': '出库管理', 'url': '/task/outbound', 'icon': 'sign-out-alt', 'perm': 'task:outbound:view', 'parent': '仓库作业'},
        {'type': 'link', 'name': '移库管理', 'url': '/task/move', 'icon': 'exchange-alt', 'perm': 'task:move:view', 'parent': '仓库作业'},
        {'type': 'link', 'name': '盘点管理', 'url': '/task/inventory', 'icon': 'clipboard-list', 'perm': 'task:inventory:view', 'parent': '仓库作业'},
        
        # 采购管理
        {'type': 'group', 'name': '采购管理', 'perm': 'purchase:group'},
        {'type': 'link', 'name': '供应商管理', 'url': '/purchase/suppliers', 'icon': 'truck', 'perm': 'purchase:supplier:view', 'parent': '采购管理'},
        {'type': 'link', 'name': '合同管理', 'url': '/purchase/contracts', 'icon': 'file-contract', 'perm': 'purchase:contract:view', 'parent': '采购管理'},
        {'type': 'link', 'name': '报价管理', 'url': '/purchase/quotes', 'icon': 'file-invoice-dollar', 'perm': 'purchase:quote:view', 'parent': '采购管理'},
        {'type': 'link', 'name': '采购订单', 'url': '/purchase/orders', 'icon': 'shopping-cart', 'perm': 'purchase:order:view', 'parent': '采购管理'},
        {'type': 'link', 'name': '新建采购单', 'url': '/purchase/orders/create', 'icon': 'plus-circle', 'perm': 'purchase:order:create', 'parent': '采购管理'},
        {'type': 'link', 'name': '供应商权限', 'url': '/purchase/supplier-permissions', 'icon': 'user-shield', 'perm': 'system:permission:edit', 'parent': '采购管理'},
        
        # 备件更换
        {'type': 'group', 'name': '备件更换', 'perm': 'replacement:group'},
        {'type': 'link', 'name': '更换单管理', 'url': '/replacement/orders', 'icon': 'tools', 'perm': 'replacement:order:view', 'parent': '备件更换'},
        {'type': 'link', 'name': '发起申请', 'url': '/replacement/orders/create', 'icon': 'pen-alt', 'perm': 'replacement:order:create', 'parent': '备件更换'},
        
        # 报表管理
        {'type': 'group', 'name': '报表管理', 'perm': 'report:group'},
        {'type': 'link', 'name': '库存清单', 'url': '/report/stock', 'icon': 'boxes', 'perm': 'report:stock:view', 'parent': '报表管理'},
        {'type': 'link', 'name': '货品统计', 'url': '/report/product-stats', 'icon': 'chart-bar', 'perm': 'report:product:view', 'parent': '报表管理'},
        {'type': 'link', 'name': '入库报表', 'url': '/report/inbound', 'icon': 'download', 'perm': 'report:inbound:view', 'parent': '报表管理'},
        {'type': 'link', 'name': '出库报表', 'url': '/report/outbound', 'icon': 'upload', 'perm': 'report:outbound:view', 'parent': '报表管理'},
        {'type': 'link', 'name': '台账记录', 'url': '/report/ledger', 'icon': 'book', 'perm': 'report:ledger:view', 'parent': '报表管理'},
        {'type': 'link', 'name': '统计看板', 'url': '/statistics/dashboard', 'icon': 'chart-line', 'perm': 'statistics:dashboard:view', 'parent': '报表管理'},
        
        # 系统设置
        {'type': 'group', 'name': '系统设置', 'perm': 'system:group'},
        {'type': 'link', 'name': '员工管理', 'url': '/system/users', 'icon': 'users', 'perm': 'system:user:view', 'parent': '系统设置'},
        {'type': 'link', 'name': '角色管理', 'url': '/system/roles', 'icon': 'user-tag', 'perm': 'system:role:view', 'parent': '系统设置'},
        {'type': 'link', 'name': '部门管理', 'url': '/system/departments', 'icon': 'sitemap', 'perm': 'system:dept:view', 'parent': '系统设置'},
        {'type': 'link', 'name': '菜单管理', 'url': '/system/menus', 'icon': 'bars', 'perm': 'system:menu:view', 'parent': '系统设置'},
        {'type': 'link', 'name': '角色权限', 'url': '/system/role-permissions', 'icon': 'shield-alt', 'perm': 'system:permission:edit', 'parent': '系统设置'},
    ]
    
    visible = []
    for item in all_menus:
        if item['type'] == 'group':
            if user.has_permission(item['perm']):
                visible.append(item)
        else:
            if user.has_permission(item['perm']):
                visible.append(item)
    return visible