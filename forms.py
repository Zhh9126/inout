# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, FloatField, TextAreaField, IntegerField
from wtforms.validators import DataRequired, Email, Optional, Length

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

# ---------- 网关 ----------
class GatewayForm(FlaskForm):
    code = StringField('网关编号', validators=[DataRequired(), Length(max=32)])
    ip = StringField('IP地址', validators=[Optional(), Length(max=64)])
    desc = StringField('位置描述', validators=[Optional(), Length(max=128)])
    submit = SubmitField('保存')

# ---------- 标签 ----------
class TagForm(FlaskForm):
    tag_id = StringField('标签ID', validators=[DataRequired(), Length(max=32)])
    gateway_id = SelectField('所属网关', coerce=int, validators=[DataRequired()])
    template_id = IntegerField('模板编号', default=1)
    submit = SubmitField('保存')

# ---------- 仓库 ----------
class WarehouseForm(FlaskForm):
    code = StringField('仓库编码', validators=[DataRequired(), Length(max=32)])
    name = StringField('仓库名称', validators=[DataRequired(), Length(max=64)])
    address = StringField('仓库地址', validators=[Optional(), Length(max=128)])
    submit = SubmitField('保存')

# ---------- 库位 ----------
class LocationForm(FlaskForm):
    code = StringField('库位编码', validators=[DataRequired(), Length(max=32)])
    warehouse_id = SelectField('所属仓库', coerce=int, validators=[DataRequired()])
    tag_id = SelectField('绑定标签', coerce=int, validators=[Optional()])
    location_type = SelectField('库位类型', choices=[('tag', '电子标签'), ('scale', '电子秤')], default='tag')
    capacity = FloatField('容量', default=0.0)
    submit = SubmitField('保存')

# ---------- 产品相关 ----------
class ProductCategoryForm(FlaskForm):
    code = StringField('类别编码', validators=[DataRequired(), Length(max=32)])
    name = StringField('类别名称', validators=[DataRequired(), Length(max=64)])
    submit = SubmitField('保存')

class UnitForm(FlaskForm):
    code = StringField('单位编码', validators=[DataRequired(), Length(max=16)])
    name = StringField('单位名称', validators=[DataRequired(), Length(max=32)])
    submit = SubmitField('保存')

class ProductForm(FlaskForm):
    code = StringField('产品编码', validators=[DataRequired(), Length(max=32)])
    name = StringField('产品名称', validators=[DataRequired(), Length(max=128)])
    spec = StringField('规格型号', validators=[Optional(), Length(max=64)])
    category_id = SelectField('产品类别', coerce=int, validators=[DataRequired()])
    unit_id = SelectField('计量单位', coerce=int, validators=[DataRequired()])
    min_stock = FloatField('库存下限', default=0.0)
    max_stock = FloatField('库存上限', default=0.0)
    submit = SubmitField('保存')

# ---------- 任务相关（占位）----------
class InboundOrderForm(FlaskForm):
    inbound_type = SelectField('入库类型', choices=[(1,'采购收货'),(2,'销售退货'),(3,'生产产品'),(4,'领用退还'),(5,'借货'),(6,'借出还入')], coerce=int)
    operator_id = SelectField('操作员', coerce=int, validators=[DataRequired()])
    remark = TextAreaField('备注')
    submit = SubmitField('创建')

class OutboundOrderForm(FlaskForm):
    outbound_type = SelectField('出库类型', choices=[(1,'采购退货'),(2,'销售提货'),(3,'领用出库'),(4,'借货出库'),(5,'借入还出')], coerce=int)
    operator_id = SelectField('操作员', coerce=int, validators=[DataRequired()])
    remark = TextAreaField('备注')
    submit = SubmitField('创建')

class MoveOrderForm(FlaskForm):
    product_id = SelectField('产品', coerce=int, validators=[DataRequired()])
    from_location_id = SelectField('移出库位', coerce=int, validators=[DataRequired()])
    to_location_id = SelectField('移入库位', coerce=int, validators=[DataRequired()])
    quantity = FloatField('数量', validators=[DataRequired()])
    operator_id = SelectField('操作员', coerce=int, validators=[DataRequired()])
    submit = SubmitField('创建')

class InventoryOrderForm(FlaskForm):
    # 盘点单一般通过选择库位范围生成
    submit = SubmitField('生成盘点单')