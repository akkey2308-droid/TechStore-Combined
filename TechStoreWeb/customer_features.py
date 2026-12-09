"""Customer reviews and after-sales requests shared with the desktop app."""
from datetime import datetime, timedelta
import secrets, os
from bson import ObjectId
from flask import request, jsonify
from app.database.connection import get_db


def register(app, login_required):
    def visible_product(pid):
        p=get_db().products.find_one({'_id':ObjectId(pid),'active':{'$ne':False},'online_enabled':{'$ne':False}})
        if not p:raise ValueError('Sản phẩm không còn được bán online.')
        return p

    @app.get('/api/contact')
    def contact():
        settings=get_db().store_settings.find_one({'_id':'public_contact'}) or {}
        return jsonify(**{key:settings.get(key,os.getenv('SHOP_'+key.upper(),'')) for key in ['phone','email','address']})

    @app.get('/api/products/<pid>/reviews')
    def reviews(pid):
        visible_product(pid)
        rows=list(get_db().reviews.find({'product_id':ObjectId(pid),'hidden':{'$ne':True}}).sort('created_at',-1).limit(200))
        real=[r for r in rows if not r.get('sample_data')];sample=[r for r in rows if r.get('sample_data')]
        return jsonify(display_count=len(rows),display_average=round(sum(r['rating'] for r in rows)/len(rows),1) if rows else 0,items=[{'id':str(r['_id']),'name':r['name'],'rating':r['rating'],'comment':r['comment'],'sample_data':bool(r.get('sample_data')),'verified_purchase':bool(r.get('verified_purchase')),'created_at':r['created_at'].isoformat()} for r in rows],count=len(real),average=round(sum(r['rating'] for r in real)/len(real),1) if real else 0,sample_count=len(sample),sample_average=round(sum(r['rating'] for r in sample)/len(sample),1) if sample else 0)

    @app.post('/api/products/<pid>/reviews')
    @login_required
    def add_review(account,pid):
        visible_product(pid);data=request.get_json() or {};rating=data.get('rating');comment=data.get('comment','')
        if type(rating) is not int or not 1<=rating<=5 or not isinstance(comment,str) or not 10<=len(comment.strip())<=2000:raise ValueError('Chọn từ 1–5 sao và nhập nhận xét từ 10–2000 ký tự.')
        verified=get_db().orders.find_one({'customer_id':account['_id'],'status':'completed','items.product_id':ObjectId(pid)}) is not None
        get_db().reviews.update_one({'product_id':ObjectId(pid),'account_id':account['_id']},{'$set':{'name':account['name'],'rating':rating,'comment':comment.strip(),'verified_purchase':verified,'sample_data':False,'updated_at':datetime.utcnow()},'$setOnInsert':{'created_at':datetime.utcnow(),'hidden':False}},upsert=True)
        return jsonify(ok=True)

    @app.get('/api/support')
    @login_required
    def my_support(account):
        rows=get_db().support_requests.find({'account_id':account['_id']}).sort('created_at',-1).limit(50)
        return jsonify([{'code':r['code'],'kind':r['kind'],'product':r['product'],'order_code':r['order_code'],'message':r['message'],'status':r['status'],'reply':r.get('reply',''),'created_at':r['created_at'].isoformat()} for r in rows])

    @app.post('/api/support')
    @login_required
    def support(account):
        data=request.get_json() or {};fields={}
        for key,maximum in [('phone',12),('product',180),('message',3000),('order_code',80),('kind',30)]:
            value=data.get(key,'')
            if not isinstance(value,str) or len(value)>maximum:raise ValueError('Dữ liệu yêu cầu không hợp lệ.')
            fields[key]=value.strip()
        if fields['kind'] not in ['warranty','return','consultation'] or not fields['phone'].isdigit() or len(fields['phone'])<9 or len(fields['message'])<10 or not fields['product']:raise ValueError('Vui lòng nhập sản phẩm, số điện thoại và mô tả ít nhất 10 ký tự.')
        if fields['order_code'] and not get_db().orders.find_one({'order_code':fields['order_code'],'customer_id':account['_id']}):raise ValueError('Mã đơn không thuộc tài khoản của bạn. Với hóa đơn tại cửa hàng, hãy ghi mã trong mô tả để nhân viên kiểm tra.')
        if get_db().support_requests.count_documents({'account_id':account['_id'],'created_at':{'$gte':datetime.utcnow()-timedelta(days=1)}})>=5:return jsonify(error='Bạn đã gửi 5 yêu cầu hôm nay. Vui lòng theo dõi phản hồi tại danh sách bên dưới.'),429
        code='HT-'+secrets.token_hex(5).upper()
        get_db().support_requests.insert_one({**fields,'code':code,'account_id':account['_id'],'name':account['name'],'email':account['email'],'status':'new','reply':'','created_at':datetime.utcnow()})
        return jsonify(code=code),201
