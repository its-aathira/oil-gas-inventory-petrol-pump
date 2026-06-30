import csv
from io import StringIO
from flask import Flask, render_template, request, redirect, url_for, flash, make_response, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date, timedelta
import calendar

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'super_secret_key' 
db = SQLAlchemy(app)

# --- MODELS ---
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    price = db.Column(db.Float, nullable=False) # Selling price / Refill price
    cost_price = db.Column(db.Float, default=0.0) # Cost/Buying price
    stock = db.Column(db.Integer, default=0)
    new_connection_price = db.Column(db.Float, default=0.0) # For gas cylinder new connections

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'))
    quantity = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    sale_date = db.Column(db.Date, default=date.today) 
    sale_type = db.Column(db.String(20), default='Standard') # 'Standard', 'Refill', or 'New Connection'

class StockEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'))
    quantity = db.Column(db.Integer, nullable=False)
    cost_price = db.Column(db.Float, default=0.0)
    bill_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='Received') # 'Received' or 'Pending Delivery'
    entry_date = db.Column(db.Date, default=date.today)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    payment_date = db.Column(db.Date, default=date.today)
    notes = db.Column(db.String(200))

class SupplierBill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    bill_date = db.Column(db.Date, default=date.today)
    notes = db.Column(db.String(200))
    category = db.Column(db.String(20), nullable=False) # 'OIL' or 'GAS'

# --- HELPER: GET TOTALS & COMMON CONTEXT ---
def get_daily_totals(selected_date_obj):
    sales = Sale.query.filter_by(sale_date=selected_date_obj).all()
    oil_total = 0.0
    gas_total = 0.0
    for s in sales:
        p = Product.query.get(s.product_id)
        if p:
            if p.category == 'OIL':
                oil_total += s.total_amount
            elif p.category == 'GAS':
                gas_total += s.total_amount
    return oil_total, gas_total

def get_common_context():
    # Handle Date Change
    if request.method == 'POST' and 'change_date' in request.form:
        session['current_date'] = request.form.get('selected_date')
    
    # Default Date logic
    if 'current_date' not in session:
        session['current_date'] = date.today().strftime('%Y-%m-%d')
    
    current_date_str = session['current_date']
    current_date_obj = datetime.strptime(current_date_str, '%Y-%m-%d').date()

    # Calculate Revenue Totals
    oil_cash, gas_cash = get_daily_totals(current_date_obj)
    
    # Supplier Bills & Payments Data
    total_supplier_bills = db.session.query(db.func.sum(SupplierBill.amount)).scalar() or 0.0
    total_payments = db.session.query(db.func.sum(Payment.amount)).scalar() or 0.0
    pending_payments = total_supplier_bills - total_payments
    
    pending_deliveries = StockEntry.query.filter_by(status='Pending Delivery').all()
    completed_deliveries = StockEntry.query.filter_by(status='Received').order_by(StockEntry.id.desc()).all()
    payments = Payment.query.order_by(Payment.id.desc()).all()
    supplier_bills = SupplierBill.query.order_by(SupplierBill.id.desc()).all()
    
    # Fetch Daily Sales
    daily_sales = Sale.query.filter_by(sale_date=current_date_obj).all()
    
    return {
        'current_date': current_date_str,
        'current_date_obj': current_date_obj,
        'oil_cash': oil_cash,
        'gas_cash': gas_cash,
        'grand_total': oil_cash + gas_cash,
        'pending_payments': pending_payments,
        'pending_deliveries': pending_deliveries,
        'completed_deliveries': completed_deliveries,
        'payments': payments,
        'supplier_bills': supplier_bills,
        'daily_sales': daily_sales,
        'Product': Product
    }

# --- ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def index():
    ctx = get_common_context()
    all_products = Product.query.all()
    low_stock_products = [p for p in all_products if p.stock < 10]
    return render_template('index.html', 
                           low_stock_products=low_stock_products,
                           all_products=all_products,
                           active_page='dashboard',
                           **ctx)

@app.route('/oil', methods=['GET', 'POST'])
def oil_page():
    ctx = get_common_context()
    oils = Product.query.filter_by(category='OIL').all()
    # Filter completed deliveries for OIL category only
    oil_completed_deliveries = [
        entry for entry in ctx['completed_deliveries'] 
        if Product.query.get(entry.product_id) and Product.query.get(entry.product_id).category == 'OIL'
    ]
    # Filter daily sales for OIL category only
    daily_oil_sales = [
        s for s in ctx['daily_sales']
        if Product.query.get(s.product_id) and Product.query.get(s.product_id).category == 'OIL'
    ]
    return render_template('oil.html', 
                           oils=oils,
                           oil_completed_deliveries=oil_completed_deliveries,
                           daily_oil_sales=daily_oil_sales,
                           active_page='oil',
                           **ctx)

@app.route('/gas', methods=['GET', 'POST'])
def gas_page():
    ctx = get_common_context()
    gases = Product.query.filter_by(category='GAS').all()
    # Filter completed deliveries for GAS category only
    gas_completed_deliveries = [
        entry for entry in ctx['completed_deliveries'] 
        if Product.query.get(entry.product_id) and Product.query.get(entry.product_id).category == 'GAS'
    ]
    # Filter daily sales for GAS category only
    daily_gas_sales = [
        s for s in ctx['daily_sales']
        if Product.query.get(s.product_id) and Product.query.get(s.product_id).category == 'GAS'
    ]
    return render_template('gas.html', 
                           gases=gases,
                           gas_completed_deliveries=gas_completed_deliveries,
                           daily_gas_sales=daily_gas_sales,
                           active_page='gas',
                           **ctx)

@app.route('/sell', methods=['POST'])
def sell_item():
    product_id = request.form.get('product_id')
    qty = int(request.form.get('quantity'))
    sale_type = request.form.get('sale_type', 'Standard')
    
    sale_date_str = session.get('current_date', date.today().strftime('%Y-%m-%d'))
    sale_date_obj = datetime.strptime(sale_date_str, '%Y-%m-%d').date()

    product = Product.query.get(product_id)
    dest_page = 'index'
    if product:
        dest_page = 'oil_page' if product.category == 'OIL' else 'gas_page'
        if product.stock >= qty:
            product.stock -= qty
            
            # Determine price based on sale type
            if sale_type == 'New Connection' and product.category == 'GAS':
                price = product.new_connection_price
            else:
                price = product.price # Refill rate or standard rate
                
            total_amount = price * qty
            new_sale = Sale(
                product_id=product.id,
                quantity=qty,
                total_amount=total_amount,
                sale_date=sale_date_obj,
                sale_type=sale_type
            )
            db.session.add(new_sale)
            db.session.commit()
            flash(f"Logged sale: {qty} x {product.name} ({sale_type}) for ₹{total_amount:.2f}", "success")
        else:
            flash("Error: Insufficient Stock!", "danger")
    else:
        flash("Error: Product not found!", "danger")
    return redirect(url_for(dest_page))

@app.route('/report_hub', methods=['POST'])
def report_hub():
    """Handles generating CSV or Print View based on Month/Year selection."""
    report_type = request.form.get('report_type')
    month = int(request.form.get('month'))
    year = int(request.form.get('year'))
    
    start_date = date(year, month, 1)
    _, last_day = calendar.monthrange(year, month)
    end_date = date(year, month, last_day)

    sales = Sale.query.filter(Sale.sale_date >= start_date, Sale.sale_date <= end_date).order_by(Sale.sale_date).all()
    
    if report_type == 'csv':
        si = StringIO()
        cw = csv.writer(si)
        cw.writerow(['Date', 'Category', 'Product Name', 'Quantity', 'Rate', 'Total Amount'])
        
        for sale in sales:
            product = Product.query.get(sale.product_id)
            prod_name = product.name if product else "Deleted Product"
            prod_category = product.category if product else "Unknown"
            prod_price = product.price if product else (sale.total_amount / sale.quantity if sale.quantity > 0 else 0.0)
            cw.writerow([
                sale.sale_date.strftime('%Y-%m-%d'), 
                prod_category, 
                prod_name, 
                sale.quantity, 
                prod_price, 
                sale.total_amount
            ])
            
        output = make_response(si.getvalue())
        output.headers["Content-Disposition"] = f"attachment; filename=Sales_{month}_{year}.csv"
        output.headers["Content-type"] = "text/csv"
        return output

    elif report_type == 'print':
        oil_sales = []
        gas_sales = []
        oil_total = 0
        gas_total = 0
        
        for sale in sales:
            product = Product.query.get(sale.product_id)
            prod_name = product.name if product else "Deleted Product"
            prod_category = product.category if product else "Unknown"
            prod_price = product.price if product else (sale.total_amount / sale.quantity if sale.quantity > 0 else 0.0)
            item = {
                'date': sale.sale_date.strftime('%d-%b'),
                'name': prod_name,
                'qty': sale.quantity,
                'rate': prod_price,
                'total': sale.total_amount
            }
            if prod_category == 'OIL':
                oil_sales.append(item)
                oil_total += item['total']
            else:
                gas_sales.append(item)
                gas_total += item['total']
                
        month_name = calendar.month_name[month]
        return render_template('report_print.html', 
                               oil_sales=oil_sales, gas_sales=gas_sales, 
                               oil_total=oil_total, gas_total=gas_total,
                               month_name=month_name, year=year, grand_total=oil_total+gas_total)

    return redirect(request.referrer or url_for('index'))

# --- CORE ENDPOINTS ---

@app.route('/add_product', methods=['POST'])
def add_product():
    name = request.form.get('name')
    category = request.form.get('category')
    price = float(request.form.get('price'))
    new_connection_price = float(request.form.get('new_connection_price', 0.0))
    cost_price = float(request.form.get('cost_price', 0.0))
    stock = int(request.form.get('stock', 0))
    
    new_product = Product(
        name=name,
        category=category,
        price=price,
        new_connection_price=new_connection_price,
        cost_price=cost_price,
        stock=stock
    )
    db.session.add(new_product)
    db.session.commit()
    
    if stock > 0:
        entry_date_str = session.get('current_date', date.today().strftime('%Y-%m-%d'))
        entry_date_obj = datetime.strptime(entry_date_str, '%Y-%m-%d').date()
        
        bill_amount = stock * cost_price
        new_entry = StockEntry(
            product_id=new_product.id,
            quantity=stock,
            cost_price=cost_price,
            bill_amount=bill_amount,
            status='Received',
            entry_date=entry_date_obj
        )
        db.session.add(new_entry)
        
        if bill_amount > 0:
            new_bill = SupplierBill(
                bill_number=f"Init-Stock-{new_product.id}",
                amount=bill_amount,
                bill_date=entry_date_obj,
                notes=f"Auto-generated initial stock for {new_product.name}",
                category=category
            )
            db.session.add(new_bill)
            
        db.session.commit()
        
    flash(f"Product '{name}' added successfully!", "success")
    return redirect(url_for('oil_page' if category == 'OIL' else 'gas_page'))

@app.route('/delete_product', methods=['POST'])
def delete_product():
    product_id = request.form.get('product_id')
    admin_pin = request.form.get('admin_pin')
    
    if admin_pin != '1234':
        flash("Error: Incorrect Admin PIN!", "danger")
        return redirect(request.referrer or url_for('index'))
        
    product = Product.query.get(product_id)
    dest_page = 'index'
    if product:
        dest_page = 'oil_page' if product.category == 'OIL' else 'gas_page'
        Sale.query.filter_by(product_id=product.id).delete()
        StockEntry.query.filter_by(product_id=product.id).delete()
        db.session.delete(product)
        db.session.commit()
        flash(f"Product '{product.name}' deleted successfully.", "success")
    else:
        flash("Error: Product not found!", "danger")
    return redirect(url_for(dest_page))

@app.route('/add_stock', methods=['POST'])
def add_stock():
    product_id = request.form.get('product_id')
    qty = int(request.form.get('quantity'))
    status = request.form.get('status', 'Received')
    
    product = Product.query.get(product_id)
    dest_page = 'index'
    if product:
        dest_page = 'oil_page' if product.category == 'OIL' else 'gas_page'
        
        # Read the manual total bill amount (optional)
        bill_input = request.form.get('total_bill')
        bill_amount = 0.0
        if bill_input:
            try:
                bill_amount = float(bill_input)
            except ValueError:
                bill_amount = 0.0
            
        cost_price = bill_amount / qty if qty > 0 else 0.0
        
        entry_date_str = session.get('current_date', date.today().strftime('%Y-%m-%d'))
        entry_date_obj = datetime.strptime(entry_date_str, '%Y-%m-%d').date()
        
        if status == 'Received':
            product.stock += qty
            
        new_entry = StockEntry(
            product_id=product.id,
            quantity=qty,
            cost_price=cost_price,
            bill_amount=bill_amount,
            status=status,
            entry_date=entry_date_obj
        )
        db.session.add(new_entry)
        
        # If bill_amount is logged, record it as a SupplierBill
        if bill_amount > 0 and status == 'Received':
            new_bill = SupplierBill(
                bill_number=f"Stock-Arrival-{entry_date_obj.strftime('%Y%m%d')}-{product.id}",
                amount=bill_amount,
                bill_date=entry_date_obj,
                notes=f"Auto-generated for arrival of {qty} units of {product.name}",
                category=product.category
            )
            db.session.add(new_bill)
            
        db.session.commit()
        
        if status == 'Received':
            if bill_amount > 0:
                flash(f"Recorded arrival of {qty} units of '{product.name}' and added bill of ₹{bill_amount:.2f} to pending balance.", "success")
            else:
                flash(f"Recorded arrival of {qty} units of '{product.name}' in inventory (No bill recorded).", "success")
        else:
            flash(f"Created pending delivery order for {qty} units of '{product.name}'.", "warning")
    else:
        flash("Error: Product not found!", "danger")
    return redirect(url_for(dest_page))

# --- LEDGER & PAYMENTS ENDPOINTS ---

@app.route('/receive_stock/<int:entry_id>', methods=['POST'])
def receive_stock(entry_id):
    entry = StockEntry.query.get_or_404(entry_id)
    dest_page = 'index'
    if entry.status == 'Pending Delivery':
        product = Product.query.get(entry.product_id)
        if product:
            dest_page = 'oil_page' if product.category == 'OIL' else 'gas_page'
            product.stock += entry.quantity
            entry.status = 'Received'
            
            # Allow updating cost price and total bill on actual receipt
            new_cost = request.form.get('cost_price')
            if new_cost:
                entry.cost_price = float(new_cost)
                entry.bill_amount = entry.quantity * entry.cost_price
            
            new_bill = request.form.get('total_bill')
            bill_amount = 0.0
            if new_bill:
                try:
                    bill_amount = float(new_bill)
                    entry.bill_amount = bill_amount
                except ValueError:
                    pass
            
            if bill_amount > 0:
                new_supplier_bill = SupplierBill(
                    bill_number=f"Order-Recv-{entry.id}",
                    amount=bill_amount,
                    bill_date=date.today(),
                    notes=f"Auto-generated on receipt of pending order #{entry.id} ({product.name})",
                    category=product.category
                )
                db.session.add(new_supplier_bill)
                
            db.session.commit()
            flash(f"Successfully received delivery of {entry.quantity} units of '{product.name}'.", "success")
        else:
            flash("Error: Associated product not found!", "danger")
    else:
        flash("Error: This order has already been received.", "warning")
    return redirect(url_for(dest_page))

@app.route('/record_payment', methods=['POST'])
def record_payment():
    try:
        amount = float(request.form.get('amount'))
        notes = request.form.get('notes', '')
        
        payment_date_str = session.get('current_date', date.today().strftime('%Y-%m-%d'))
        payment_date_obj = datetime.strptime(payment_date_str, '%Y-%m-%d').date()
        
        new_payment = Payment(amount=amount, notes=notes, payment_date=payment_date_obj)
        db.session.add(new_payment)
        db.session.commit()
        flash(f"Successfully recorded payment of ₹{amount:.2f}.", "success")
    except ValueError:
        flash("Error: Invalid payment amount!", "danger")
    return redirect(request.referrer or url_for('index'))

@app.route('/record_supplier_bill', methods=['POST'])
def record_supplier_bill():
    try:
        bill_number = request.form.get('bill_number')
        amount = float(request.form.get('amount'))
        notes = request.form.get('notes', '')
        category = request.form.get('category', 'OIL')
        
        bill_date_str = session.get('current_date', date.today().strftime('%Y-%m-%d'))
        bill_date_obj = datetime.strptime(bill_date_str, '%Y-%m-%d').date()
        
        new_bill = SupplierBill(
            bill_number=bill_number,
            amount=amount,
            bill_date=bill_date_obj,
            notes=notes,
            category=category
        )
        db.session.add(new_bill)
        db.session.commit()
        flash(f"Successfully recorded supplier invoice '{bill_number}' for ₹{amount:.2f}.", "success")
    except ValueError:
        flash("Error: Invalid bill amount!", "danger")
    return redirect(request.referrer or url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Schema migration helper for existing SQLite databases
        # 1. Product.cost_price
        try:
            db.session.execute(db.text("ALTER TABLE product ADD COLUMN cost_price FLOAT DEFAULT 0.0"))
            db.session.commit()
        except Exception:
            db.session.rollback()
            
        # 2. StockEntry.status
        try:
            db.session.execute(db.text("ALTER TABLE stock_entry ADD COLUMN status VARCHAR(20) DEFAULT 'Received'"))
            db.session.commit()
        except Exception:
            db.session.rollback()
            
        # 3. StockEntry.cost_price
        try:
            db.session.execute(db.text("ALTER TABLE stock_entry ADD COLUMN cost_price FLOAT DEFAULT 0.0"))
            db.session.commit()
        except Exception:
            db.session.rollback()

        # 4. StockEntry.bill_amount
        try:
            db.session.execute(db.text("ALTER TABLE stock_entry ADD COLUMN bill_amount FLOAT DEFAULT 0.0"))
            db.session.commit()
        except Exception:
            db.session.rollback()

        # 5. Product.new_connection_price
        try:
            db.session.execute(db.text("ALTER TABLE product ADD COLUMN new_connection_price FLOAT DEFAULT 0.0"))
            db.session.commit()
        except Exception:
            db.session.rollback()

        # 6. Sale.sale_type
        try:
            db.session.execute(db.text("ALTER TABLE sale ADD COLUMN sale_type VARCHAR(20) DEFAULT 'Standard'"))
            db.session.commit()
        except Exception:
            db.session.rollback()
            
        # Data migration: Copy existing received StockEntries with bill_amount > 0 to SupplierBill table
        try:
            if SupplierBill.query.count() == 0:
                old_entries = StockEntry.query.filter(StockEntry.bill_amount > 0, StockEntry.status == 'Received').all()
                for entry in old_entries:
                    prod = Product.query.get(entry.product_id)
                    prod_name = prod.name if prod else "Unknown"
                    bill = SupplierBill(
                        bill_number=f"Migrated-Stock-{entry.id}",
                        amount=entry.bill_amount,
                        bill_date=entry.entry_date,
                        notes=f"Auto-migrated from stock entry of {prod_name}",
                        category=prod.category if prod else "OIL"
                    )
                    db.session.add(bill)
                db.session.commit()
        except Exception as e:
            db.session.rollback()
            print("Migration error:", e)
            
    app.run(debug=True)