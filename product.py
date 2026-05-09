from flask import Blueprint, render_template
from flask_login import login_required

product_bp = Blueprint('product', __name__, template_folder='templates')

@product_bp.route('/categories')
@login_required
def category_list():
    return render_template('product/category_list.html')

@product_bp.route('/units')
@login_required
def unit_list():
    return render_template('product/unit_list.html')

@product_bp.route('/products')
@login_required
def product_list():
    return render_template('product/product_list.html')