from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from models import db, User, Supplier, Customer, Item, Sale, InventoryLog, Purchase
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import uuid
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Add these configurations to avoid cookie issues
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True if using HTTPS
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=30)

db.init_app(app)

# Flask-Login setup with proper configuration
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.session_protection = "strong"

class UserLogin(UserMixin):
    def __init__(self, user):
        self.id = user.id
        self.employee_id = user.employee_id
        self.name = user.name
        self.role = user.role

@login_manager.user_loader
def load_user(user_id):
    user = User.query.get(int(user_id))
    if user:
        return UserLogin(user)
    return None

# Helper functions for logging
def log_activity(action_type, item_id=None, employee_id=None, quantity=None, 
                previous_value=None, new_value=None, description=None):
    log_entry = InventoryLog(
        log_id=f"LOG_{uuid.uuid4().hex[:8].upper()}",
        action_type=action_type,
        item_id=item_id,
        employee_id=employee_id,
        quantity=quantity,
        previous_value=json.dumps(previous_value) if previous_value else None,
        new_value=json.dumps(new_value) if new_value else None,
        description=description
    )
    db.session.add(log_entry)
    db.session.commit()

def calculate_profit_margin(cost_price, selling_price):
    if cost_price > 0:
        return ((selling_price - cost_price) / cost_price) * 100
    return 0

# Create tables and default data
with app.app_context():
    db.create_all()
    
    # Create default admin user if not exists
    if not User.query.filter_by(employee_id='admin').first():
        admin = User(
            employee_id='admin',
            password=generate_password_hash('admin123'),
            name='Administrator',
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()

# Routes
@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login_post():
    employee_id = request.form.get('employee_id')
    password = request.form.get('password')
    
    user = User.query.filter_by(employee_id=employee_id, is_active=True).first()
    
    if user and check_password_hash(user.password, password):
        user_login = UserLogin(user)
        login_user(user_login)
        log_activity('USER_LOGIN', employee_id=user.employee_id, description=f"User {user.name} logged in")
        return redirect(url_for('dashboard'))
    else:
        flash('Invalid employee ID or password')
        return redirect(url_for('login'))

@app.route('/logout')
@login_required
def logout():
    log_activity('USER_LOGOUT', employee_id=current_user.employee_id, description=f"User {current_user.name} logged out")
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get dashboard statistics
    total_items = Item.query.count()
    low_stock_items = Item.query.filter(Item.stock_quantity <= Item.minimum_stock).count()
    today_sales = Sale.query.filter(
        db.func.date(Sale.sale_date) == db.func.date(db.func.now())
    ).count()
    total_customers = Customer.query.count()
    
    # Recent activities
    recent_logs = InventoryLog.query.order_by(InventoryLog.timestamp.desc()).limit(10).all()
    
    return render_template('dashboard.html', 
                         total_items=total_items,
                         low_stock_items=low_stock_items,
                         today_sales=today_sales,
                         total_customers=total_customers,
                         recent_logs=recent_logs)

# User Management Routes
@app.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('Access denied')
        return redirect(url_for('dashboard'))
    
    users = User.query.all()
    return render_template('users.html', users=users)

@app.route('/add_user', methods=['GET', 'POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        flash('Access denied')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        employee_id = request.form.get('employee_id')
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        role = request.form.get('role', 'employee')
        
        # Check if user already exists
        if User.query.filter_by(employee_id=employee_id).first():
            flash('User with this employee ID already exists!')
            return redirect(url_for('add_user'))
        
        new_user = User(
            employee_id=employee_id,
            name=name,
            email=email,
            phone=phone,
            password=generate_password_hash(password),
            role=role
        )
        
        db.session.add(new_user)
        db.session.commit()
        log_activity('ADD_USER', employee_id=current_user.employee_id, 
                    description=f"Added new user: {name}")
        flash('User added successfully!')
        return redirect(url_for('users'))
    
    return render_template('add_user.html')

# Supplier Management Routes
@app.route('/suppliers')
@login_required
def suppliers():
    suppliers = Supplier.query.all()
    return render_template('suppliers.html', suppliers=suppliers)

@app.route('/add_supplier', methods=['GET', 'POST'])
@login_required
def add_supplier():
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id')
        name = request.form.get('name')
        contact_person = request.form.get('contact_person')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Check if supplier already exists
        if Supplier.query.filter_by(supplier_id=supplier_id).first():
            flash('Supplier with this ID already exists!')
            return redirect(url_for('add_supplier'))
        
        new_supplier = Supplier(
            supplier_id=supplier_id,
            name=name,
            contact_person=contact_person,
            email=email,
            phone=phone,
            address=address
        )
        
        db.session.add(new_supplier)
        db.session.commit()
        log_activity('ADD_SUPPLIER', employee_id=current_user.employee_id, 
                    description=f"Added new supplier: {name}")
        flash('Supplier added successfully!')
        return redirect(url_for('suppliers'))
    
    return render_template('add_supplier.html')

@app.route('/edit_supplier/<supplier_id>', methods=['GET', 'POST'])
@login_required
def edit_supplier(supplier_id):
    supplier = Supplier.query.filter_by(supplier_id=supplier_id).first_or_404()
    
    if request.method == 'POST':
        supplier.name = request.form.get('name')
        supplier.contact_person = request.form.get('contact_person')
        supplier.email = request.form.get('email')
        supplier.phone = request.form.get('phone')
        supplier.address = request.form.get('address')
        
        db.session.commit()
        log_activity('UPDATE_SUPPLIER', employee_id=current_user.employee_id, 
                    description=f"Updated supplier: {supplier.name}")
        flash('Supplier updated successfully!')
        return redirect(url_for('suppliers'))
    
    return render_template('add_supplier.html', supplier=supplier)

# Customer Management Routes
@app.route('/customers')
@login_required
def customers():
    customers = Customer.query.all()
    return render_template('customers.html', customers=customers)

@app.route('/add_customer', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Check if customer already exists
        if Customer.query.filter_by(customer_id=customer_id).first():
            flash('Customer with this ID already exists!')
            return redirect(url_for('add_customer'))
        
        new_customer = Customer(
            customer_id=customer_id,
            name=name,
            email=email,
            phone=phone,
            address=address
        )
        
        db.session.add(new_customer)
        db.session.commit()
        log_activity('ADD_CUSTOMER', employee_id=current_user.employee_id, 
                    description=f"Added new customer: {name}")
        flash('Customer added successfully!')
        return redirect(url_for('customers'))
    
    return render_template('add_customer.html')

@app.route('/edit_customer/<customer_id>', methods=['GET', 'POST'])
@login_required
def edit_customer(customer_id):
    customer = Customer.query.filter_by(customer_id=customer_id).first_or_404()
    
    if request.method == 'POST':
        customer.name = request.form.get('name')
        customer.email = request.form.get('email')
        customer.phone = request.form.get('phone')
        customer.address = request.form.get('address')
        
        db.session.commit()
        log_activity('UPDATE_CUSTOMER', employee_id=current_user.employee_id, 
                    description=f"Updated customer: {customer.name}")
        flash('Customer updated successfully!')
        return redirect(url_for('customers'))
    
    return render_template('add_customer.html', customer=customer)

# Item Management Routes
@app.route('/items')
@login_required
def items():
    search_query = request.args.get('search', '')
    
    if search_query:
        items = Item.query.filter(
            db.or_(
                Item.name.contains(search_query),
                Item.item_id.contains(search_query),
                Item.brand.contains(search_query)
            )
        ).all()
    else:
        items = Item.query.all()
    
    return render_template('items.html', items=items, search_query=search_query)

@app.route('/add_item', methods=['GET', 'POST'])
@login_required
def add_item():
    if request.method == 'POST':
        item_id = request.form.get('item_id')
        name = request.form.get('name')
        brand = request.form.get('brand')
        description = request.form.get('description')
        category = request.form.get('category')
        cost_price = float(request.form.get('cost_price'))
        selling_price = float(request.form.get('selling_price'))
        minimum_stock = int(request.form.get('minimum_stock'))
        supplier_id = request.form.get('supplier_id')
        
        # Check if item already exists
        if Item.query.filter_by(item_id=item_id).first():
            flash('Item with this ID already exists!')
            return redirect(url_for('add_item'))
        
        profit_margin = calculate_profit_margin(cost_price, selling_price)
        
        new_item = Item(
            item_id=item_id,
            name=name,
            brand=brand,
            description=description,
            category=category,
            cost_price=cost_price,
            selling_price=selling_price,
            profit_margin=profit_margin,
            minimum_stock=minimum_stock,
            supplier_id=supplier_id
        )
        
        db.session.add(new_item)
        db.session.commit()
        log_activity('ADD_ITEM', item_id=item_id, employee_id=current_user.employee_id, 
                    description=f"Added new item: {name}")
        flash('Item added successfully!')
        return redirect(url_for('items'))
    
    suppliers = Supplier.query.all()
    return render_template('add_item.html', suppliers=suppliers)

@app.route('/edit_item/<item_id>', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    item = Item.query.filter_by(item_id=item_id).first_or_404()
    previous_values = {
        'name': item.name,
        'brand': item.brand,
        'cost_price': item.cost_price,
        'selling_price': item.selling_price,
        'minimum_stock': item.minimum_stock
    }
    
    if request.method == 'POST':
        item.name = request.form.get('name')
        item.brand = request.form.get('brand')
        item.description = request.form.get('description')
        item.category = request.form.get('category')
        item.cost_price = float(request.form.get('cost_price'))
        item.selling_price = float(request.form.get('selling_price'))
        item.minimum_stock = int(request.form.get('minimum_stock'))
        item.supplier_id = request.form.get('supplier_id')
        item.profit_margin = calculate_profit_margin(item.cost_price, item.selling_price)
        item.updated_at = datetime.utcnow()
        
        new_values = {
            'name': item.name,
            'brand': item.brand,
            'cost_price': item.cost_price,
            'selling_price': item.selling_price,
            'minimum_stock': item.minimum_stock
        }
        
        db.session.commit()
        log_activity('UPDATE_ITEM', item_id=item_id, employee_id=current_user.employee_id,
                    previous_value=previous_values, new_value=new_values,
                    description=f"Updated item: {item.name}")
        flash('Item updated successfully!')
        return redirect(url_for('items'))
    
    suppliers = Supplier.query.all()
    return render_template('add_item.html', item=item, suppliers=suppliers)

@app.route('/delete_item/<item_id>')
@login_required
def delete_item(item_id):
    item = Item.query.filter_by(item_id=item_id).first_or_404()
    item_name = item.name
    
    db.session.delete(item)
    db.session.commit()
    log_activity('DELETE_ITEM', item_id=item_id, employee_id=current_user.employee_id,
                description=f"Deleted item: {item_name}")
    flash('Item deleted successfully!')
    return redirect(url_for('items'))

# Inventory Management Routes
@app.route('/restock_item', methods=['GET', 'POST'])
@login_required
def restock_item():
    if request.method == 'POST':
        item_id = request.form.get('item_id')
        quantity = int(request.form.get('quantity'))
        action = request.form.get('action')  # 'add' or 'remove'
        
        item = Item.query.filter_by(item_id=item_id).first_or_404()
        previous_stock = item.stock_quantity
        
        if action == 'add':
            item.stock_quantity += quantity
            action_type = 'RESTOCK_ITEM'
        else:  # remove
            if item.stock_quantity >= quantity:
                item.stock_quantity -= quantity
                action_type = 'REDUCE_STOCK'
            else:
                flash('Cannot remove more items than available in stock!')
                return redirect(url_for('restock_item'))
        
        db.session.commit()
        log_activity(action_type, item_id=item_id, employee_id=current_user.employee_id,
                    quantity=quantity, previous_value={'stock': previous_stock},
                    new_value={'stock': item.stock_quantity},
                    description=f"{'Added' if action == 'add' else 'Removed'} {quantity} units of {item.name}")
        flash(f'Item stock updated successfully! Current stock: {item.stock_quantity}')
        return redirect(url_for('restock_item'))
    
    items = Item.query.all()
    return render_template('restock_item.html', items=items)

# Sales Management Routes
@app.route('/record_sale', methods=['GET', 'POST'])
@login_required
def record_sale():
    if request.method == 'POST':
        item_id = request.form.get('item_id')
        customer_id = request.form.get('customer_id')
        quantity = int(request.form.get('quantity'))
        discount_percentage = float(request.form.get('discount_percentage', 0))
        tax_percentage = float(request.form.get('tax_percentage', 0))
        payment_method = request.form.get('payment_method', 'cash')
        
        item = Item.query.filter_by(item_id=item_id).first_or_404()
        customer = Customer.query.filter_by(customer_id=customer_id).first() if customer_id else None
        
        # Check if enough stock is available
        if item.stock_quantity < quantity:
            flash('Not enough items in stock!')
            return redirect(url_for('record_sale'))
        
        # Calculate prices
        unit_price = item.selling_price
        subtotal = unit_price * quantity
        discount_amount = subtotal * (discount_percentage / 100)
        after_discount = subtotal - discount_amount
        tax_amount = after_discount * (tax_percentage / 100)
        final_amount = after_discount + tax_amount
        
        # Generate unique sale ID
        sale_id = f"SAL_{uuid.uuid4().hex[:8].upper()}"
        
        # Create sale record
        sale = Sale(
            sale_id=sale_id,
            item_id=item.item_id,
            customer_id=customer.customer_id if customer else None,
            quantity_sold=quantity,
            unit_price=unit_price,
            discount_percentage=discount_percentage,
            tax_percentage=tax_percentage,
            total_amount=subtotal,
            final_amount=final_amount,
            payment_method=payment_method,
            employee_id=current_user.employee_id
        )
        
        # Update stock
        previous_stock = item.stock_quantity
        item.stock_quantity -= quantity
        
        db.session.add(sale)
        db.session.commit()
        
        log_activity('SALE', item_id=item_id, employee_id=current_user.employee_id,
                    quantity=quantity, previous_value={'stock': previous_stock},
                    new_value={'stock': item.stock_quantity},
                    description=f"Sold {quantity} units of {item.name} to {customer.name if customer else 'Anonymous'}")
        
        flash(f'Sale recorded successfully! Final amount: ${final_amount:.2f}')
        return redirect(url_for('sales_history'))
    
    items = Item.query.all()
    customers = Customer.query.all()
    return render_template('record_sale.html', items=items, customers=customers)

@app.route('/sales_history')
@login_required
def sales_history():
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales_history.html', sales=sales)

# Purchase Management Routes
@app.route('/purchases')
@login_required
def purchases():
    purchases = Purchase.query.order_by(Purchase.purchase_date.desc()).all()
    return render_template('purchases.html', purchases=purchases)

@app.route('/add_purchase', methods=['GET', 'POST'])
@login_required
def add_purchase():
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id')
        item_id = request.form.get('item_id')
        quantity = int(request.form.get('quantity'))
        unit_cost = float(request.form.get('unit_cost'))
        
        supplier = Supplier.query.filter_by(supplier_id=supplier_id).first_or_404()
        item = Item.query.filter_by(item_id=item_id).first_or_404()
        
        total_cost = unit_cost * quantity
        purchase_id = f"PUR_{uuid.uuid4().hex[:8].upper()}"
        
        # Create purchase record
        purchase = Purchase(
            purchase_id=purchase_id,
            supplier_id=supplier_id,
            item_id=item_id,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
            employee_id=current_user.employee_id
        )
        
        # Update stock
        previous_stock = item.stock_quantity
        item.stock_quantity += quantity
        
        db.session.add(purchase)
        db.session.commit()
        
        log_activity('PURCHASE', item_id=item_id, employee_id=current_user.employee_id,
                    quantity=quantity, previous_value={'stock': previous_stock},
                    new_value={'stock': item.stock_quantity},
                    description=f"Purchased {quantity} units of {item.name} from {supplier.name}")
        
        flash(f'Purchase recorded successfully! Added {quantity} units to stock.')
        return redirect(url_for('purchases'))
    
    suppliers = Supplier.query.all()
    items = Item.query.all()
    return render_template('add_purchase.html', suppliers=suppliers, items=items)

# Reports and Logs
@app.route('/inventory_logs')
@login_required
def inventory_logs():
    logs = InventoryLog.query.order_by(InventoryLog.timestamp.desc()).all()
    return render_template('inventory_logs.html', logs=logs)

# API endpoints
@app.route('/api/item/<item_id>')
@login_required
def get_item_details(item_id):
    item = Item.query.filter_by(item_id=item_id).first()
    if item:
        return jsonify({
            'selling_price': item.selling_price,
            'stock_quantity': item.stock_quantity,
            'name': item.name
        })
    return jsonify({'error': 'Item not found'}), 404

@app.route('/api/customer/<customer_id>')
@login_required
def get_customer_details(customer_id):
    customer = Customer.query.filter_by(customer_id=customer_id).first()
    if customer:
        return jsonify({
            'name': customer.name,
            'email': customer.email,
            'phone': customer.phone
        })
    return jsonify({'error': 'Customer not found'}), 404

if __name__ == '__main__':
    app.run(debug=True)