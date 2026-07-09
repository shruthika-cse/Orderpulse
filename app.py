from flask import Flask, jsonify, request, render_template, send_from_directory
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(os.path.join(os.path.dirname(__file__)), filename)

def get_db():
    conn = sqlite3.connect('orderpulse.db')
    conn.row_factory = sqlite3.Row
    return conn

def calculate_status(stage, created_at):
    try:
        created = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
    except:
        try:
            created = datetime.strptime(created_at, '%Y-%m-%d')
        except:
            created = datetime.now()
    hours = (datetime.now() - created).total_seconds() / 3600

    if stage == 'Delivered':
        return 'Delivered'
    elif stage == 'Order Placed':
        if hours > 24: return 'Delayed'
        elif hours > 12: return 'At Risk'
        else: return 'On Track'
    elif stage == 'Warehouse Packing':
        if hours > 48: return 'Delayed'
        elif hours > 24: return 'At Risk'
        else: return 'On Track'
    elif stage == 'Dispatched':
        if hours > 72: return 'Delayed'
        elif hours > 48: return 'At Risk'
        else: return 'On Track'
    elif stage == 'Out for Delivery':
        if hours > 24: return 'Delayed'
        elif hours > 12: return 'At Risk'
        else: return 'On Track'
    return 'On Track'

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT,
        customer_name TEXT,
        product_name TEXT,
        current_stage TEXT,
        status TEXT,
        brand TEXT,
        priority TEXT,
        notes TEXT,
        customer_phone TEXT,
        address TEXT,
        order_date TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/add-order', methods=['GET', 'POST'])
def add_order():
    if request.method == 'GET':
        return render_template('add_order.html')
    data = request.json
    status = calculate_status(data['current_stage'], datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    conn = get_db()
    conn.execute('''INSERT INTO orders
        (order_id, customer_name, product_name, current_stage, status,
         brand, priority, notes, customer_phone, address, order_date)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (
            data.get('order_id'),
            data.get('customer_name'),
            data.get('product_name'),
            data.get('current_stage'),
            status,
            data.get('brand', ''),
            data.get('priority', 'Medium'),
            data.get('notes', ''),
            data.get('customer_phone', ''),
            data.get('address', ''),
            data.get('order_date', '')
        ))
    conn.commit()
    conn.close()
    return jsonify({"message": "Order added!"})

@app.route('/orders', methods=['GET'])
def get_orders():
    conn = get_db()
    orders = conn.execute('SELECT * FROM orders').fetchall()
    conn.close()
    result = []
    for o in orders:
        o_dict = dict(o)
        o_dict['status'] = calculate_status(o['current_stage'], o['created_at'])
        result.append(o_dict)
    return jsonify(result)

@app.route('/order/<int:order_id>', methods=['GET'])
def get_order(order_id):
    conn = get_db()
    order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    conn.close()
    if not order:
        return jsonify({"error": "Not found"}), 404
    o_dict = dict(order)
    o_dict['status'] = calculate_status(order['current_stage'], order['created_at'])
    return jsonify(o_dict)

@app.route('/delete-order/<int:order_id>', methods=['DELETE'])
def delete_order(order_id):
    conn = get_db()
    conn.execute('DELETE FROM orders WHERE id = ?', (order_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Order deleted!"})

@app.route('/update-status/<int:order_id>', methods=['POST'])
def update_status(order_id):
    data = request.json
    conn = get_db()
    conn.execute('UPDATE orders SET current_stage = ?, status = ? WHERE id = ?',
        (data['stage'], data['status'], order_id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Updated!"})

@app.route('/detail/<int:order_id>')
def detail(order_id):
    return render_template('view.html', order_id=order_id)

@app.route('/orders-returns')
def orders_returns():
    return render_template('orders_returns.html')

@app.route('/orderbot')
def orderbot():
    return render_template('orderbot.html')

@app.route('/reports')
def reports():
    return render_template('reports.html')


@app.route('/alerts')
def alerts():
    return render_template('alerts.html')

@app.route('/settings')
def settings():
    return render_template('settings.html')


@app.route('/logout')
def logout():
    return render_template('logout.html')


@app.route('/update-order/<int:order_id>', methods=['POST'])
def update_order(order_id):
    data = request.get_json()
    conn = get_db()
    conn.execute('''UPDATE orders SET customer_name=?, product_name=?, brand=?,
                    current_stage=?, priority=?, customer_phone=?, address=?, notes=? WHERE id=?''',
                 (data['customer_name'], data['product_name'], data['brand'],
                  data['current_stage'], data['priority'], data.get('customer_phone',''),
                  data.get('address',''), data.get('notes',''), order_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=True)


    




