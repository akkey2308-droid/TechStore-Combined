"""Idempotent coursework catalog expansion. Run with --apply after downloads succeed."""
import sys,json,io
from pathlib import Path
from datetime import datetime,timedelta
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image
from bson import json_util
ROOT=Path(__file__).resolve().parents[1];APP=ROOT.parent/'DACN123';sys.path.insert(0,str(APP))
from app.database.connection import get_db
from app.models import product
from app.services import promotion_service
SELECTED={79,80,81,82,99,100,101,103,104,105,106,107,108,123,124,125,126,128,131,132,133,159,160}
CATEGORY={'laptops':'Laptop','smartphones':'Điện thoại','tablets':'Máy tính bảng','mobile-accessories':'Phụ kiện'}
rows=[p for p in json.loads((ROOT/'tools/sample-products.json').read_text(encoding='utf-8')) if p['id'] in SELECTED]
def prepare(row):
    sku=f"WEB{row['id']:04d}";paths=[]
    for index,url in enumerate(row['images'][:2]):
        path=APP/'assets/images/catalog'/f'{sku}-{index}.webp'
        if not path.exists():
            r=requests.get(url,timeout=25);r.raise_for_status();im=Image.open(io.BytesIO(r.content));im.load();im.thumbnail((900,900));im.save(path,'WEBP',quality=88)
        with Image.open(path) as im:im.verify()
        paths.append(path.relative_to(APP).as_posix())
    price=max(100000,round(row['price']*25000/100000)*100000)
    category=CATEGORY[row['category']]
    if row['id'] in {100,101,107}:category='Tai nghe'
    return {'sku':sku,'name':row['title'],'category':category,'price':price,'cost':0,'stock':20,'min_stock':3,
            'brand':row.get('brand',''),'image_path':paths,'online_enabled':True,'featured':row['id'] in {79,101,123,159},
            'description':f"{row['title']} thuộc nhóm {category.lower()}. Sản phẩm trong bộ dữ liệu minh họa cho đồ án; giá và tồn kho dùng cho bản demo.",
            'warranty':'Xác nhận với cửa hàng','sample_data':True,'data_source':'https://dummyjson.com/products/'+str(row['id']),
            'image_sources':row['images'][:2]}
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:prepared=list(pool.map(prepare,rows))
    (ROOT/'tools/new-products-manifest.json').write_text(json.dumps(prepared,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared',len(prepared),'new products with images',flush=True)
    if '--apply' not in sys.argv:sys.exit(0)
    db=get_db();backup=APP/'data/backups'/('catalog-before-online-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.json');backup.parent.mkdir(parents=True,exist_ok=True)
    backup.write_text(json_util.dumps({name:list(db[name].find()) for name in ['products','categories','promotions']},ensure_ascii=False,indent=1),encoding='utf-8')
    old=json.loads((ROOT/'tools/image-sources.json').read_text(encoding='utf-8'))
    images_updated=0
    for item in old:
        current=db.products.find_one({'sku':item['sku']})
        if not current:continue
        paths=current.get('image_path',[]);paths=paths if isinstance(paths,list) else [paths]
        if any(p and not p.startswith('assets/images/catalog/') for p in paths):continue
        db.products.update_one({'_id':current['_id']},{'$set':{'image_path':item.get('paths',[item['path']]),'image_sources':item.get('source_images',[item['source_image']]),'image_source_page':item['source_page']}})
        images_updated+=1
    inserted=0
    for item in prepared:
        if db.products.find_one({'sku':item['sku']}):continue
        product.create(item);inserted+=1
        db.categories.update_one({'name':item['category']},{'$setOnInsert':{'description':''}},upsert=True)
    now=datetime.now()
    for key,title,category,value in [('demo-audio','Ưu đãi âm thanh tháng 12','Tai nghe',10),('demo-accessories','Phụ kiện giá tốt','Phụ kiện',12),('demo-laptop','Nâng cấp góc làm việc','Laptop',5)]:
        if not db.promotions.find_one({'seed_key':key}):
            pid=promotion_service.save({'title':title,'kind':'percent','value':value,'category':category,'product_ids':[], 'starts_at':now-timedelta(minutes=1),'ends_at':now+timedelta(days=30),'enabled':True})
            db.promotions.update_one({'_id':pid},{'$set':{'seed_key':key,'sample_data':True}})
    print('Backup:',backup,flush=True)
    print('Images updated:',images_updated,'new products:',inserted,'active total:',db.products.count_documents({'is_active':True}),flush=True)
