"""Local storefront and API sharing the desktop application's MongoDB."""
import os, sys, secrets, hashlib
from pathlib import Path
from datetime import datetime, timedelta
from functools import wraps
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "DACN123"))
from flask import Flask, request, jsonify, make_response, send_file, send_from_directory
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError, PyMongoError
from app.config import IMAGES_DIR
from app.database.connection import get_db
from app.models import product
from app.services.auth_service import password_fields, _hash
from app.services.online_service import place_order, cancel_online
from app.services.sales_service import OutOfStockError
import hmac

app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
app.config['MAX_CONTENT_LENGTH'] = 128 * 1024

def setup():
    db=get_db()
    db.customer_accounts.create_index('email', unique=True)
    db.web_sessions.create_index('expires_at', expireAfterSeconds=0)
    db.orders.create_index('customer_id')
    db.orders.create_index('checkout_key', unique=True, sparse=True)
    db.reviews.create_index([('product_id',1),('account_id',1)], unique=True, partialFilterExpression={'account_id':{'$exists':True}})
    db.support_requests.create_index('account_id')
    db.support_requests.create_index('code', unique=True)
    db.chat_limits.create_index('expires_at', expireAfterSeconds=0)
    db.promotions.create_index([('enabled',1),('starts_at',1),('ends_at',1)])

def safe(doc):
    if isinstance(doc, dict): return {k:safe(v) for k,v in doc.items()}
    if isinstance(doc, list): return [safe(v) for v in doc]
    if isinstance(doc, ObjectId): return str(doc)
    if isinstance(doc, datetime): return doc.isoformat()
    return doc

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token=request.cookies.get('session','')
        session=get_db().web_sessions.find_one({'_id':hashlib.sha256(token.encode()).hexdigest(), 'expires_at':{'$gt':datetime.utcnow()}})
        account=get_db().customer_accounts.find_one({'_id':session['account_id']}) if session else None
        if not account: return jsonify(error='Vui lòng đăng nhập.'),401
        return fn(account,*args,**kwargs)
    return wrapper

@app.before_request
def protect():
    if request.method=='POST' and request.is_json and not isinstance(request.get_json(silent=True), dict):
        return jsonify(error='Dữ liệu phải là một đối tượng JSON.'),400
    if request.method=='POST' and request.headers.get('X-Requested-With')!='TechStore':
        return jsonify(error='Yêu cầu không hợp lệ.'),403

@app.after_request
def headers(response):
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Cache-Control']='no-store'
    response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' https://img.vietqr.io; style-src 'self'; script-src 'self'; frame-ancestors 'none'"
    return response

@app.errorhandler(ValueError)
@app.errorhandler(InvalidId)
@app.errorhandler(OutOfStockError)
def invalid(exc): return jsonify(error=str(exc)),400
@app.errorhandler(PyMongoError)
def database_error(exc):
    app.logger.error('Database error: %s', type(exc).__name__)
    return jsonify(error='Cơ sở dữ liệu tạm thời không sẵn sàng. Vui lòng thử lại.'),503

@app.get('/products')
@app.get('/categories/<path:category>')
@app.get('/product/<pid>')
@app.get('/cart')
@app.get('/checkout')
@app.get('/account')
@app.get('/orders')
@app.get('/orders/<oid>')
@app.get('/login')
@app.get('/register')
@app.get('/offers')
@app.get('/bestsellers')
@app.get('/help/<slug>')
@app.get('/')
def index(**kwargs): return send_from_directory(ROOT/'static','index.html')

@app.get('/api/products')
def products():
    fields=['name','category','price','stock','description','sku','brand','warranty','specifications','specification_source']
    sold = {}
    for row in get_db().orders.aggregate([
        {'$match': {'status': 'completed'}}, {'$unwind': '$items'},
        {'$group': {'_id': '$items.product_id', 'quantity': {'$sum': {'$subtract': ['$items.quantity', {'$ifNull': ['$items.returned', 0]}]}}}}
    ]):
        sold[str(row['_id'])] = row['quantity']
    from app.services import promotion_service
    promos = promotion_service.active()
    result=[]
    for p in product.search(request.args.get('q','')[:100], request.args.get('category','')[:100]):
        if not p.get('online_enabled', True):
            continue
        p = promotion_service.price_product(p, promos)
        d={k:p.get(k,'') for k in fields}; d['id']=str(p['_id'])
        d['compare_at_price'] = max(p.get('compare_at_price', 0) or 0, p['price'])
        d['promotion'] = safe(p.get('promotion'))
        d['sold'] = sold.get(d['id'], 0)
        d['featured'] = bool(p.get('featured', p.get('favorite', False)))
        paths=p.get('image_path',[]); paths=paths if isinstance(paths,list) else [paths]
        d['images']=[f"/api/products/{p['_id']}/images/{i}" for i,x in enumerate(paths[:3]) if x]
        result.append(d)
    return jsonify(result)

@app.get('/api/addresses/<version>/provinces')
def provinces(version):
    from app.services.address_service import lookup
    return jsonify(lookup(version))

@app.get('/api/addresses/<version>/provinces/<code>')
def province_details(version, code):
    from app.services.address_service import lookup
    return jsonify(lookup(version, 'p', code))

@app.get('/api/addresses/v1/districts/<code>')
def district_details(code):
    from app.services.address_service import lookup
    return jsonify(lookup('v1', 'd', code))

@app.post('/api/profile')
@login_required
def profile(account):
    data = request.get_json()
    name = str(data.get('name', '')).strip()
    phone = str(data.get('phone', '')).strip()
    if not name or len(name)>120 or (phone and (not phone.isdigit() or not 9<=len(phone)<=12)):
        raise ValueError('Họ tên hoặc số điện thoại không hợp lệ.')
    get_db().customer_accounts.update_one({'_id': account['_id']}, {'$set': {'name': name, 'phone': phone}})
    return jsonify(name=name, phone=phone, email=account['email'])

@app.post('/api/change-password')
@login_required
def change_password(account):
    data = request.get_json()
    if not hmac.compare_digest(account['password_hash'], _hash(str(data.get('current_password','')),account['salt'])):
        raise ValueError('Mật khẩu hiện tại chưa đúng.')
    fields = password_fields(str(data.get('new_password','')))
    get_db().customer_accounts.update_one({'_id': account['_id']}, {'$set': fields})
    get_db().web_sessions.delete_many({'account_id': account['_id']})
    response = make_response(jsonify(ok=True)); response.delete_cookie('session'); return response

@app.get('/api/products/<pid>/images/<int:index>')
def product_image(pid,index):
    p=product.get(pid)
    if not p or not p.get('is_active'): return '',404
    paths=p.get('image_path',[]); paths=paths if isinstance(paths,list) else [paths]
    if index>=len(paths): return '',404
    path=(IMAGES_DIR.parent.parent / paths[index]).resolve()
    if not path.is_relative_to(IMAGES_DIR.resolve()) or not path.is_file(): return '',404
    return send_file(path)

@app.post('/api/register')
def register():
    data=request.get_json() or {}; email=str(data.get('email','')).strip().lower(); name=str(data.get('name','')).strip()
    if '@' not in email or len(email)>254 or not name or len(name)>120: raise ValueError('Thông tin tài khoản không hợp lệ.')
    fields=password_fields(str(data.get('password','')))
    try: get_db().customer_accounts.insert_one(dict(email=email,name=name,created_at=datetime.utcnow(),**fields))
    except DuplicateKeyError: return jsonify(error='Email đã được đăng ký.'),409
    return jsonify(ok=True),201

@app.post('/api/login')
def login():
    data=request.get_json() or {}; email=str(data.get('email','')).strip().lower()
    key=hashlib.sha256((request.remote_addr+email).encode()).hexdigest(); db=get_db(); now=datetime.utcnow()
    row=db.login_attempts.find_one({'_id':key})
    if row and row['until']>now and row['count']>=10: return jsonify(error='Thử lại sau 15 phút.'),429
    if not row or row['until']<=now: db.login_attempts.update_one({'_id':key},{'$set':{'until':now+timedelta(minutes=15),'count':0}},upsert=True)
    db.login_attempts.update_one({'_id':key},{'$inc':{'count':1}})
    account=db.customer_accounts.find_one({'email':email})
    if not account or not hmac.compare_digest(account['password_hash'],_hash(str(data.get('password','')),account['salt'])):
        return jsonify(error='Email hoặc mật khẩu không đúng.'),401
    db.login_attempts.delete_one({'_id':key})
    token=secrets.token_urlsafe(32)
    db.web_sessions.insert_one({'_id':hashlib.sha256(token.encode()).hexdigest(),'account_id':account['_id'],'expires_at':now+timedelta(days=7)})
    response=make_response(jsonify(name=account['name'],email=account['email']))
    response.set_cookie('session',token,httponly=True,samesite='Lax',secure=os.getenv('COOKIE_SECURE')=='1',max_age=604800)
    return response

@app.get('/api/me')
@login_required
def me(account): return jsonify(name=account['name'],email=account['email'],phone=account.get('phone',''))

@app.post('/api/logout')
def logout():
    get_db().web_sessions.delete_one({'_id':hashlib.sha256(request.cookies.get('session','').encode()).hexdigest()})
    response=make_response(jsonify(ok=True)); response.delete_cookie('session'); return response

@app.get('/api/orders')
@login_required
def orders(account):
    rows=list(get_db().orders.find({'customer_id':account['_id']}).sort('created_at',-1).limit(100))
    for row in rows:
        row.pop('admin_note', None)
        for item in row['items']: item.pop('cost',None)
    return jsonify(safe(rows))

@app.post('/api/orders')
@login_required
def checkout(account):
    data=request.get_json() or {}
    if not isinstance(data.get('address_detail'), dict) or not data.get('shipping_method'):
        raise ValueError('Vui lòng chọn địa chỉ và đơn vị vận chuyển.')
    code=place_order(account,data)
    return jsonify(order_code=code),201

@app.post('/api/orders/<oid>/cancel')
@login_required
def cancel(account,oid):
    if not get_db().orders.find_one({'_id':ObjectId(oid),'customer_id':account['_id']}): return jsonify(error='Không tìm thấy đơn.'),404
    cancel_online(oid); return jsonify(ok=True)

@app.get('/api/config')
def config():
    from app.services.shipping_service import OPTIONS
    return jsonify(bank_enabled=True, bank_demo=True, shipping_options=OPTIONS)

def transfer_order(account,oid):
    order=get_db().orders.find_one({'_id':ObjectId(oid),'customer_id':account['_id'],'channel':'online'})
    if not order:return None
    if order.get('payment_method')!='bank_transfer':raise ValueError('Đơn không sử dụng chuyển khoản.')
    if order.get('payment_status')!='unpaid' or order.get('status') not in ('pending','confirmed'):raise ValueError('Đơn không còn chờ chuyển khoản.')
    return order

@app.get('/api/orders/<oid>/payment')
@login_required
def payment(account,oid):
    from demo_payment import details
    order=transfer_order(account,oid)
    if not order:return jsonify(error='Không tìm thấy đơn.'),404
    return jsonify(**details(order),qr=f'/api/orders/{oid}/payment/qr')

@app.get('/api/orders/<oid>/payment/qr')
@login_required
def payment_qr(account,oid):
    from demo_payment import qr_png
    order=transfer_order(account,oid)
    if not order:return jsonify(error='Không tìm thấy đơn.'),404
    return send_file(qr_png(order),mimetype='image/png',download_name='techstore-demo-qr.png')

# Bound anonymous chat requests to protect the shared provider quota.
from threading import BoundedSemaphore
_chat_slots = BoundedSemaphore(2)

@app.post('/api/chat')
def customer_chat():
    data = request.get_json() or {}
    question = data.get('message', '')
    history = data.get('history', [])
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1500:
        raise ValueError('Câu hỏi cần từ 1 đến 1500 ký tự.')
    if not isinstance(history, list) or len(history)>10:
        raise ValueError('Hội thoại quá dài.')
    for entry in history:
        if not isinstance(entry,dict) or entry.get('role') not in ('user','assistant') or not isinstance(entry.get('content'),str) or len(entry['content'])>6000:
            raise ValueError('Hội thoại không hợp lệ.')
    now = datetime.utcnow()
    address = request.remote_addr or 'local'
    for window, maximum in [(60,10),(3600,60)]:
        bucket=int(now.timestamp())//window
        key=hashlib.sha256(f'{address}:{window}:{bucket}'.encode()).hexdigest()
        from pymongo import ReturnDocument
        limit=get_db().chat_limits.find_one_and_update({'_id':key},{'$inc':{'count':1},'$setOnInsert':{'expires_at':now+timedelta(seconds=window*2)}},upsert=True,return_document=ReturnDocument.AFTER)
        if limit['count']>maximum:
            return jsonify(error='Bạn gửi quá nhiều tin nhắn. Vui lòng thử lại sau.'),429
    if not _chat_slots.acquire(blocking=False):
        return jsonify(error='Trợ lý đang bận, bạn thử lại sau vài giây nhé.'),429
    try:
        from app.services.customer_chat_service import ask
        return jsonify(ask(question.strip(),history))
    finally:
        _chat_slots.release()

from customer_features import register as register_customer_features
register_customer_features(app, login_required)

if __name__=='__main__':
    setup()
    from waitress import serve
    print('TechStore: http://localhost:8080',flush=True)
    serve(app,host=os.getenv('WEB_HOST','127.0.0.1'),port=int(os.getenv('WEB_PORT','8080')))
