import openpyxl, os
from app import app, db, Component

FOLDER = '.'

def read_file(path):
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
    except Exception as e:
        print(f'  خطا: {e}'); return []

    sheet = None
    for name in wb.sheetnames:
        if 'قیض' in name or 'قبض' in name:
            sheet = wb[name]; break
    if not sheet:
        print('  شیت قیض پیدا نشد'); return []

    rows = list(sheet.iter_rows(values_only=True))

    receipt_no = product_code = product_name = customer = order_date = ''
    order_qty = 1

    # ردیف 3: شماره قبض در ستون C (index 2)، تاریخ سفارش در ستون H (index 7)
    # ردیف 4: تعداد در ستون C (index 2)، مشتری در ستون E (index 4)
    if len(rows) >= 4:
        r3 = [str(c).strip() if c is not None else '' for c in rows[2]]
        r4 = [str(c).strip() if c is not None else '' for c in rows[3]]
        receipt_no = r3[2] if len(r3) > 2 else ''
        order_date = r3[7] if len(r3) > 7 else ''
        try: order_qty = int(float(r4[2])) if r4[2] else 1
        except: order_qty = 1
        customer = r4[4] if len(r4) > 4 else ''

    # کد محصول: ردیف 8 (index 7)، ستون A (index 0)
    if len(rows) >= 8:
        r8 = [str(c).strip() if c is not None else '' for c in rows[7]]
        product_code = r8[0] if r8 else ''
        product_name = r8[6] if len(r8) > 6 else ''

    # قطعات: بعد از ردیف "مقدار کل"
    components = []
    in_parts = False
    for row in rows:
        vals = [str(c).strip() if c is not None else '' for c in row]
        joined = ' '.join(vals)
        if 'مقدار کل' in joined and 'مقدار جز' in joined:
            in_parts = True; continue
        if not in_parts: continue
        if 'کنترل کیفیت' in joined or 'پیوست' in joined: break
        if len(vals) >= 6:
            part_code = vals[5]
            part_name = vals[9] if len(vals) > 9 else ''
            part_qty_str = vals[1]
            if not part_code or part_code in ['0','','FALSE','TRUE']: continue
            if any(x in part_code for x in ['مقدار','کنترل','پیوست']): continue
            try: part_qty = float(part_qty_str)
            except: part_qty = 1.0
            components.append({
                'part_code': part_code,
                'part_name': part_name,
                'part_qty':  part_qty,
            })

    results = []
    for c in components:
        results.append({
            'receipt_no':   receipt_no,
            'order_date':   order_date,
            'customer':     customer,
            'order_qty':    order_qty,
            'product_code': product_code,
            'product_name': product_name,
            'part_code':    c['part_code'],
            'part_name':    c['part_name'],
            'part_qty':     c['part_qty'],
            'unit':         'عدد',
            'notes':        '',
        })
    return results


def main():
    files = [f for f in os.listdir(FOLDER)
             if f.endswith('.xlsm') or f.endswith('.xlsx')]
    if not files:
        print('هیچ فایل اکسلی پیدا نشد. فایل‌های xlsx رو داخل پوشه bom-app بذار.')
        return

    with app.app_context():
        imported = 0
        for fname in sorted(files):
            path = os.path.join(FOLDER, fname)
            print(f'در حال خواندن: {fname}')
            rows = read_file(path)
            for r in rows:
                exists = Component.query.filter_by(
                    receipt_no=r['receipt_no'],
                    part_code=r['part_code']
                ).first()
                if not exists:
                    db.session.add(Component(**r))
                    imported += 1
            db.session.commit()
            print(f'  {len(rows)} قطعه خوانده شد')

        total = Component.query.count()
        print(f'\nتموم شد! {imported} ردیف جدید وارد شد. مجموع کل: {total} ردیف.')

if __name__ == '__main__':
    main()
