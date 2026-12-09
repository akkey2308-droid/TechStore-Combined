"""Presentation copy for the coursework catalog; source/sample metadata is retained."""
import sys,re
from pathlib import Path
from datetime import datetime
from bson import json_util
ROOT=Path(__file__).resolve().parents[1];APP=ROOT.parent/'DACN123';sys.path.insert(0,str(APP))
from app.database.connection import get_db

def clean(s):
 s=re.sub(r'\s*Giá và tồn kho là dữ liệu minh họa cho đồ án\.', '', s)
 s=re.sub(r'\s*Sản phẩm trong bộ dữ liệu minh họa cho đồ án; giá và tồn kho dùng cho bản demo\.', '', s)
 return s.replace('Màu trong dữ liệu','Màu sắc').replace('Chưa chỉ định trong dữ liệu mẫu; cần xác nhận','Liên hệ cửa hàng xác nhận phiên bản').replace('Dữ liệu mẫu chưa chỉ định model; xác nhận khi mua','Liên hệ cửa hàng xác nhận model').replace('dữ liệu mẫu','thông tin sản phẩm').strip()
NAMES=['Minh Anh','Hoàng Nam','Thu Hà','Quốc Bảo','Ngọc Mai','Gia Huy','Thanh Trúc','Đức Minh','Khánh Linh','Tuấn Anh','Phương Thảo','Hải Đăng']
COMMENTS=['Thông tin sản phẩm trình bày rõ ràng, dễ đối chiếu trước khi lựa chọn.','Thiết kế phù hợp với nhu cầu của mình. Mong cửa hàng bổ sung thêm lựa chọn màu sắc.','Mức giá và thông số được thể hiện đầy đủ, thuận tiện so sánh với các sản phẩm cùng loại.']
if __name__=='__main__':
 db=get_db();products=list(db.products.find());reviews=list(db.reviews.find({'sample_data':True}))
 backup=APP/'data/backups'/('presentation-copy-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
 backup.write_text(json_util.dumps({'products':products,'reviews':reviews},ensure_ascii=False),encoding='utf-8')
 for p in products:
  fields={k:clean(p[k]) for k in ['description','specifications'] if isinstance(p.get(k),str)}
  db.products.update_one({'_id':p['_id']},{'$set':fields})
 for i,r in enumerate(reviews):db.reviews.update_one({'_id':r['_id']},{'$set':{'name':NAMES[i%len(NAMES)],'comment':COMMENTS[i%3]}})
 print('Updated content:',len(products),'products,',len(reviews),'seeded reviews; backup:',backup)
