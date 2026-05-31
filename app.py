from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///bom.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Component(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    receipt_no   = db.Column(db.String(20))
    order_date   = db.Column(db.String(20))
    customer     = db.Column(db.String(200))
    order_qty    = db.Column(db.Float)
    product_code = db.Column(db.String(200))
    product_name = db.Column(db.String(400))
    part_code    = db.Column(db.String(200))
    part_name    = db.Column(db.String(400))
    part_qty     = db.Column(db.Float)
    unit         = db.Column(db.String(50))
    notes        = db.Column(db.String(500))

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify([])

    like = f'%{q}%'
    rows = Component.query.filter(
        db.or_(
            Component.product_code.ilike(like),
            Component.product_name.ilike(like),
            Component.part_code.ilike(like),
            Component.part_name.ilike(like),
            Component.receipt_no.ilike(like),
            Component.customer.ilike(like),
        )
    ).all()

    products = {}
    for r in rows:
        key = r.product_code
        if key not in products:
            products[key] = {
                'product_code': r.product_code,
                'product_name': r.product_name,
                'receipt_no':   r.receipt_no,
                'customer':     r.customer,
                'order_date':   r.order_date,
                'order_qty':    r.order_qty,
                'parts': []
            }
        products[key]['parts'].append({
            'part_code': r.part_code,
            'part_name': r.part_name,
            'part_qty':  r.part_qty,
            'total_qty': round(r.part_qty * r.order_qty, 4),
            'unit':      r.unit,
            'notes':     r.notes,
        })

    return jsonify(list(products.values()))

if __name__ == '__main__':
    app.run(debug=True)
