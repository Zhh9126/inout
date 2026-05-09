# init_permissions.py
from app import create_app
from models import db, Permission, Role

app = create_app()
with app.app_context():
    # ---------- 权限定义 ----------
    permissions = [
        # 仪表盘
        ('dashboard:view', '仪表盘查看', 'menu'),
        ('smart_screen:view', '智慧大屏查看', 'menu'),
        # 仓库设置
        ('warehouse:group', '仓库设置分组', 'group'),
        ('warehouse:gateway:view', '网关管理查看', 'menu'),
        ('warehouse:gateway:edit', '网关管理编辑', 'button'),
        ('warehouse:tag:view', '标签管理查看', 'menu'),
        ('warehouse:tag:edit', '标签管理编辑', 'button'),
        ('warehouse:warehouse:view', '仓库管理查看', 'menu'),
        ('warehouse:warehouse:edit', '仓库管理编辑', 'button'),
        ('warehouse:location:view', '库位管理查看', 'menu'),
        ('warehouse:location:edit', '库位管理编辑', 'button'),
        # 产品设置
        ('product:group', '产品设置分组', 'group'),
        ('product:category:view', '产品类别查看', 'menu'),
        ('product:category:edit', '产品类别编辑', 'button'),
        ('product:unit:view', '计量单位查看', 'menu'),
        ('product:unit:edit', '计量单位编辑', 'button'),
        ('product:product:view', '产品管理查看', 'menu'),
        ('product:product:edit', '产品管理编辑', 'button'),
        # 仓库作业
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
        # 采购管理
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
        # 备件更换
        ('replacement:group', '备件更换分组', 'group'),
        ('replacement:order:view', '更换单管理查看', 'menu'),
        ('replacement:order:create', '发起更换申请', 'button'),
        ('replacement:order:audit', '更换审核', 'button'),
        # 报表管理
        ('report:group', '报表管理分组', 'group'),
        ('report:stock:view', '库存清单查看', 'menu'),
        ('report:product:view', '货品统计查看', 'menu'),
        ('report:inbound:view', '入库报表查看', 'menu'),
        ('report:outbound:view', '出库报表查看', 'menu'),
        ('report:ledger:view', '台账记录查看', 'menu'),
        ('statistics:dashboard:view', '统计看板查看', 'menu'),
        # 系统设置
        ('system:group', '系统设置分组', 'group'),
        ('system:user:view', '员工管理查看', 'menu'),
        ('system:user:edit', '员工管理编辑', 'button'),
        ('system:role:view', '角色管理查看', 'menu'),
        ('system:role:edit', '角色管理编辑', 'button'),
        ('system:dept:view', '部门管理查看', 'menu'),
        ('system:dept:edit', '部门管理编辑', 'button'),
        ('system:menu:view', '菜单管理查看', 'menu'),
        ('system:menu:edit', '菜单管理编辑', 'button'),
        ('system:permission:edit', '权限分配编辑', 'button'),
    ]

    print("正在初始化权限数据...")
    for code, name, category in permissions:
        if not Permission.query.filter_by(code=code).first():
            db.session.add(Permission(code=code, name=name, category=category))
    db.session.commit()
    print(f"已创建/更新 {len(permissions)} 条权限记录。")

    # ---------- 超级管理员授权 ----------
    admin_role = Role.query.filter_by(name='超级管理员').first()
    if admin_role:
        admin_role.permissions = Permission.query.all()
        db.session.commit()
        print("超级管理员角色已获得所有权限。")
    else:
        print("警告：未找到名为'超级管理员'的角色，请先创建该角色。")

    print("初始化完成！")