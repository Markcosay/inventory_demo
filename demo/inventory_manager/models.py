from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), default='employee')  # employee, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class Customer(db.Model):
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class Item(db.Model):
    __tablename__ = 'items'
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    brand = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(100))
    cost_price = db.Column(db.Float, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)
    profit_margin = db.Column(db.Float)
    stock_quantity = db.Column(db.Integer, default=0)
    minimum_stock = db.Column(db.Integer, default=10)  # restock alert value
    supplier_id = db.Column(db.String(50), db.ForeignKey('suppliers.supplier_id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    supplier = db.relationship('Supplier', backref='items')

class Sale(db.Model):
    __tablename__ = 'sales'
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.String(50), unique=True, nullable=False)
    item_id = db.Column(db.String(50), db.ForeignKey('items.item_id'), nullable=False)
    customer_id = db.Column(db.String(50), db.ForeignKey('customers.customer_id'))
    quantity_sold = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    discount_percentage = db.Column(db.Float, default=0)
    tax_percentage = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, nullable=False)
    final_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20))  # cash, card, credit
    employee_id = db.Column(db.String(50), db.ForeignKey('users.employee_id'))
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    item = db.relationship('Item', backref='sales')
    customer = db.relationship('Customer', backref='sales')
    employee = db.relationship('User', backref='sales')

class InventoryLog(db.Model):
    __tablename__ = 'inventory_logs'
    id = db.Column(db.Integer, primary_key=True)
    log_id = db.Column(db.String(50), unique=True, nullable=False)
    action_type = db.Column(db.String(50), nullable=False)  # ADD_ITEM, UPDATE_ITEM, DELETE_ITEM, SALE, RESTOCK, etc.
    item_id = db.Column(db.String(50), db.ForeignKey('items.item_id'))
    employee_id = db.Column(db.String(50), db.ForeignKey('users.employee_id'))
    quantity = db.Column(db.Integer)
    previous_value = db.Column(db.Text)  # JSON string of previous values
    new_value = db.Column(db.Text)  # JSON string of new values
    description = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    item = db.relationship('Item', backref='logs')
    employee = db.relationship('User', backref='logs')

class Purchase(db.Model):
    __tablename__ = 'purchases'
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.String(50), unique=True, nullable=False)
    supplier_id = db.Column(db.String(50), db.ForeignKey('suppliers.supplier_id'), nullable=False)
    item_id = db.Column(db.String(50), db.ForeignKey('items.item_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Float, nullable=False)
    total_cost = db.Column(db.Float, nullable=False)
    employee_id = db.Column(db.String(50), db.ForeignKey('users.employee_id'))
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='completed')  # pending, completed, cancelled
    
    # Relationships
    supplier = db.relationship('Supplier', backref='purchases')
    item = db.relationship('Item', backref='purchases')
    employee = db.relationship('User', backref='purchases')