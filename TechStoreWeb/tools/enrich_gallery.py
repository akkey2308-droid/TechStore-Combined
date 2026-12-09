import requests,json,io
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
from concurrent.futures import ThreadPoolExecutor,as_completed
ROOT=Path('D:/Project');manifest=ROOT/'TechStoreWeb/tools/image-sources.json'
rows=json.loads(manifest.read_text(encoding='utf-8'))
def enrich(row):
    if 'cellphones.com.vn' not in row['source_page']:return row
    soup=BeautifulSoup(requests.get(row['source_page'],timeout=20).text,'html.parser')
    candidates=list(dict.fromkeys(img.get('src','') for img in soup.select('img') if '0:358' in img.get('src','')))
    candidates=[src for src in candidates if not any(x in src.rsplit('/',1)[-1].lower() for x in ['text','frame','group','ksp','thong-so'])]
    if not candidates:return row
    paths=[];sources=[]
    for i,src in enumerate(candidates[:2]):
        response=requests.get(src,timeout=20);response.raise_for_status();im=Image.open(io.BytesIO(response.content));im.load();im.thumbnail((900,900))
        path=ROOT/'DACN123/assets/images/catalog'/f"{row['sku']}-gallery-{i}.webp";im.save(path,'WEBP',quality=88)
        paths.append(path.relative_to(ROOT/'DACN123').as_posix());sources.append(src)
    row['paths']=paths;row['source_images']=sources;return row
with ThreadPoolExecutor(max_workers=3) as pool:
    futures={pool.submit(enrich,row):row for row in rows};result=[]
    for future in as_completed(futures):
        try:result.append(future.result())
        except Exception as exc:result.append(futures[future]);print('Keep primary',futures[future]['sku'])
manifest.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('Gallery rows',sum(bool(r.get('paths')) for r in result),flush=True)
