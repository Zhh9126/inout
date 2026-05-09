# init_db.py
from app import create_app
from models import db, User, Role

app = create_app()
with app.app_context():
    # 删除所有表并重建（谨慎，仅开发环境使用）
    db.drop_all()
    db.create_all()
    
    # 创建角色
    role = Role(name='超级管理员', can_edit=True, can_audit=True, can_operate=True)
    db.session.add(role)
    db.session.commit()
    
    # 创建管理员用户
    admin = User(username='admin', realname='系统管理员', role_id=role.id)
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    
    print("数据库初始化完成，管理员账号：admin / admin123")