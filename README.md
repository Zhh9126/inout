# 智能仓库管理系统 (Smart Warehouse Management System)

基于 Flask 开发的智能仓库管理系统，集成电子标签（RFID/灯控）、采购管理、备件更换审批、多维度报表和 RBAC 权限控制。适用于中小型企业的仓储数字化管理。

## ✨ 主要功能

### 基础数据
- **仓库设置**：网关管理、标签管理、仓库管理、库位管理（支持电子标签绑定）
- **产品设置**：产品类别、计量单位、产品档案（库存上下限预警）
- **供应商管理**：供应商档案、合同管理、报价管理、供应商权限分配

### 仓库作业
- **入库管理**：创建入库单 → 审核 → 亮灯指引 → 确认入库 → 更新库存
- **出库管理**：创建出库单 → 审核 → 亮灯指引 → 确认出库 → 扣减库存
- **移库管理**：创建移库单 → 审核 → 双灯指引 → 确认移库
- **盘点管理**：按库位生成盘点单 → 审核 → 亮灯 → 录入实盘 → 盈亏处理

### 采购管理
- 供应商、合同、报价、采购订单全流程管理
- 支持采购订单创建、执行状态跟踪
- 供应商独立权限配置（供应商账号可登录查看相关订单）

### 备件更换管理
- 完整的备件更换申请流转：发起 → 二级审核 → 部门审批 → 一级评审
- 询价、采购、收货、验收、旧件返还、财务结算全流程
- 支持保密控制、附件上传、操作日志

### 报表与统计
- 库存清单、货品统计、入库/出库报表、台账记录
- 统计看板（ECharts 可视化）

### 系统管理
- 员工管理、部门管理、角色管理
- **细粒度权限控制**：基于角色 + 用户特殊权限 + 供应商权限
- 动态菜单：根据用户权限自动显示/隐藏菜单项

### 物联网集成
- 电子标签开花指令接口（可对接实际硬件）
- 支持网关、标签心跳、电池电量等状态监控

## 🛠 技术栈

| 分类       | 技术                                                         |
| ---------- | ------------------------------------------------------------ |
| 后端框架   | Flask 2.x                                                    |
| ORM        | Flask-SQLAlchemy + SQLite （可切换 PostgreSQL/MySQL）         |
| 认证       | Flask-Login + Werkzeug 密码哈希                              |
| 表单       | Flask-WTF                                                    |
| 前端       | Bootstrap 5 + Font Awesome + ECharts + jQuery                |
| 数据库迁移 | Flask-Migrate                                                |
| 其他       | Python 3.8+、uuid、datetime、functools                       |

## 📦 安装与运行

### 1. 克隆项目
```bash
git clone https://github.com/Zhh9126/inout.git
cd inout
```

### 2. 创建虚拟环境（推荐）
```bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

如果尚未生成 `requirements.txt`，可手动安装核心依赖：
```bash
pip install flask flask-sqlalchemy flask-login flask-migrate flask-wtf wtforms sqlalchemy werkzeug
```

### 4. 初始化数据库
项目在首次运行时会自动创建表结构、权限数据和管理员账户，无需手动执行脚本。  
你也可以手动运行初始化脚本（已集成在 `app.py` 中）：
```bash
python app.py
```

> 数据库文件默认生成在 `instance/app.db`

### 5. 启动应用
```bash
python app.py
```

访问 `http://127.0.0.1:5000` 即可进入登录页。

## 🔐 默认账户

| 角色         | 用户名 | 密码     |
| ------------ | ------ | -------- |
| 超级管理员   | admin  | admin123 |

超级管理员拥有所有权限，可以创建角色、分配权限、管理用户。

## 📁 项目结构

```
.
├── app.py                 # 应用工厂，入口
├── models.py              # 所有数据模型
├── config.py              # 配置类（数据库、秘钥等）
├── forms.py               # WTForms 表单定义
├── utils.py               # 权限装饰器、动态菜单函数
├── auth.py                # 登录/登出
├── dashboard.py           # 仪表盘、智慧大屏
├── warehouse.py           # 仓库设置（网关、标签、仓库、库位）
├── product.py             # 产品相关
├── task.py                # 入库、出库、移库、盘点
├── purchase.py            # 供应商、合同、报价、采购订单
├── replacement.py         # 备件更换申请流程
├── report.py              # 报表页面
├── statistics.py          # 统计看板
├── system.py              # 用户、角色、部门、权限分配
├── api.py                 # REST API（若有）
├── templates/             # Jinja2 模板
└── static/                # 静态资源（CSS/JS/上传文件）
```

## 🔧 权限说明

系统采用 **RBAC + 用户特殊权限 + 供应商权限** 三层模型：

- **角色**：可关联多个权限点（如 `task:inbound:view`）
- **用户**：可额外赋予特殊权限（覆盖角色限制）
- **供应商**：可授予独立权限（用于供应商账号登录）

权限点分为三类：
- `menu`：控制菜单显示
- `button`：控制按钮/操作
- `group`：菜单分组

运行 `init_permissions.py` 会初始化全部权限定义（已集成在 `app.create_app()` 中）。

## 🚀 扩展建议

1. **更换生产数据库**：修改 `config.py` 中的 `SQLALCHEMY_DATABASE_URI` 为 PostgreSQL 或 MySQL。
2. **对接真实硬件**：修改 `task.py` 中 `*_light_on` 函数的请求逻辑，改为调用实际网关 API。
3. **部署**：使用 Gunicorn + Nginx，或 Docker 容器化。
4. **安全性**：修改 `SECRET_KEY` 环境变量，关闭 `DEBUG` 模式。

## 📄 开源许可证

本项目采用 **MIT 许可证**。你可以自由使用、修改、分发，但需保留原始版权声明。

## 📬 联系方式

如有问题或建议，欢迎提交 Issue 或 Pull Request。

---

**感谢使用本系统！** 如果对你有帮助，欢迎点 ⭐️ 支持一下。
