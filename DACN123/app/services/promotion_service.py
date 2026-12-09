"""Scheduled online promotions. Never mutate the base catalog price."""
from datetime import datetime
from bson import ObjectId
from app.database.connection import get_db
import math


def list_all():
    return list(get_db().promotions.find().sort('created_at', -1))


def active(now=None):
    now = now or datetime.now()
    return list(get_db().promotions.find({'enabled': True, 'starts_at': {'$lte': now}, 'ends_at': {'$gt': now}}))


def save(data, promotion_id=None):
    title = str(data.get('title', '')).strip()
    kind = data.get('kind')
    value = float(data.get('value', 0))
    start, end = data.get('starts_at'), data.get('ends_at')
    if not title or len(title)>120 or kind not in ('percent', 'fixed'):
        raise ValueError('Nhập tên và kiểu chương trình hợp lệ.')
    if not math.isfinite(value) or value<=0 or (kind=='percent' and value>90):
        raise ValueError('Giảm phần trăm phải từ trên 0 đến 90%; số tiền giảm phải lớn hơn 0.')
    if not isinstance(start, datetime) or not isinstance(end, datetime) or end<=start:
        raise ValueError('Ngày kết thúc phải sau ngày bắt đầu.')
    ids = data.get('product_ids', [])
    if not isinstance(ids, list):
        raise ValueError('Danh sách sản phẩm không hợp lệ.')
    doc = {'title': title, 'kind': kind, 'value': value, 'starts_at': start, 'ends_at': end,
           'category': str(data.get('category', '')).strip(), 'product_ids': [str(ObjectId(i)) for i in ids],
           'enabled': bool(data.get('enabled', True)), 'updated_at': datetime.now()}
    if promotion_id:
        get_db().promotions.update_one({'_id': ObjectId(promotion_id)}, {'$set': doc})
        return ObjectId(promotion_id)
    doc['created_at'] = datetime.now()
    return get_db().promotions.insert_one(doc).inserted_id


def price_product(product, promotions=None):
    """Best applicable offer wins; overlapping campaigns never stack."""
    promos = active() if promotions is None else promotions
    result = dict(product)
    base = float(product['price'])
    best, winning = base, None
    for promo in promos:
        if promo.get('category') and promo['category'] != product.get('category'):
            continue
        if promo.get('product_ids') and str(product['_id']) not in promo['product_ids']:
            continue
        amount = base*promo['value']/100 if promo['kind']=='percent' else promo['value']
        candidate = max(1, round(base-amount))
        if candidate < best:
            best, winning = candidate, promo
    result['base_price'] = base
    result['price'] = best
    result['compare_at_price'] = max(float(product.get('compare_at_price', 0) or 0), base)
    if winning:
        result['promotion'] = {'id': str(winning['_id']), 'title': winning['title'], 'ends_at': winning['ends_at'],
                               'kind': winning['kind'], 'value': winning['value'], 'starts_at': winning['starts_at']}
    return result
