"""Seed explicitly labeled sample reviews, without changing customer reviews."""
import sys
from pathlib import Path
from datetime import datetime,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'DACN123'))
from app.database.connection import get_db
from presentation_copy import NAMES,COMMENTS
comments=list(zip([5,4,4],COMMENTS))
db=get_db();count=0
for p in db.products.find({'active':{'$ne':False}}):
 for i,(rating,comment) in enumerate(comments):
  result=db.reviews.update_one({'seed_key':str(p['_id'])+'-demo-'+str(i)},{'$setOnInsert':{'product_id':p['_id'],'name':NAMES[i],'rating':rating,'comment':comment,'sample_data':True,'verified_purchase':False,'hidden':False,'created_at':datetime.utcnow()-timedelta(days=i+1)}},upsert=True)
  count+=int(result.upserted_id is not None)
print('Inserted sample reviews:',count)
