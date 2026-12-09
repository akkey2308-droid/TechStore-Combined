"""Download product packshots for the coursework catalog; source manifest retained."""
import json,sys,io,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT.parent/'DACN123'
sys.path.insert(0,str(APP))
from app.models.product import search
DEST=APP/'assets/images/catalog';DEST.mkdir(parents=True,exist_ok=True)
BASE='https://cellphones.com.vn/'
PAGES={
'DT001':'iphone-15-pro-max.html','DT002':'iphone-15.html','DT003':'samsung-galaxy-s24-ultra.html',
'DT004':'samsung-galaxy-a55.html','DT005':'xiaomi-14.html','DT006':'oppo-reno11-f-5g-8gb-256gb-tim.html',
'DT007':'https://www.didongmy.com/google-pixel-8-cu-99',
'LT001':'macbook-air-m3-13-inch-2024.html','LT002':'macbook-pro-14-inch-m3-pro-2023-18gb-512gb-sac-96w.html',
'LT003':'laptop-dell-xps-13-plus-9320-1y0wg-cu-dep.html','LT004':'laptop-asus-rog-strix-g16-g614pp-rv262w.html',
'LT005':'laptop-lenovo-thinkpad-x1-carbon-gen-8.html','LT006':'laptop-hp-pavilion-15-eg0007tx.html',
'LT007':'laptop-gaming-acer-nitro-5-an515.html',
'TN001':'apple-airpods-pro-2022.html','TN002':'apple-airpods-4.html','TN003':'tai-nghe-chup-tai-sony-wh-1000xm5.html',
'TN004':'tai-nghe-samsung-galaxy-buds-3-pro.html','TN005':'tai-nghe-chup-tai-jbl-tune-720bt.html',
'TN006':'https://www.soundcore.com/products/a3028011',
'PK001':'cu-sac-nhanh-anker-nano-ii-65w-a2663.html','PK002':'cap-usb-c-to-lightning-9fit-1m.html',
'PK003':'op-lung-iphone-15-pro-max-raigor.html','PK004':'chuot-khong-day-logitech-mx-master-3s.html',
'PK005':'https://www.keychron.com/products/keychron-k2-wireless-mechanical-keyboard',
'PK006':'pin-du-phong-xiaomi-20000-gen-3-2019.html','PK007':'gia-do-laptopmacbook-orico-ma13.html',
'MT001':'ipad-air-6-m2-11-inch.html','MT002':'ipad-pro-m4-11-inch.html','MT003':'samsung-galaxy-tab-s9.html','MT004':'xiaomi-mi-pad-6.html'}


def fetch(row):
    sku=row['sku'];page=urljoin(BASE,PAGES[sku]);target=DEST/(sku+'.webp')
    response=requests.get(page,timeout=25);response.raise_for_status()
    soup=BeautifulSoup(response.text,'html.parser');meta=soup.select_one('meta[property="og:image"]')
    if not meta or not meta.get('content'):raise ValueError('No og:image '+sku)
    source=urljoin(page,meta['content'])
    if 'cellphones.com.vn' in page:
        filename=source.rsplit('/',1)[-1]
        candidates=[img.get('src','') for img in soup.select('img') if filename in img.get('src','') and img.get('src','').startswith('https://')]
        if candidates:
            source=next((src for src in candidates if '0:358' in src),candidates[0])
    data=requests.get(source,timeout=25);data.raise_for_status()
    im=Image.open(io.BytesIO(data.content));im.load()
    if min(im.size)<100:raise ValueError('Image too small '+sku)
    im.thumbnail((900,900));im.save(target,'WEBP',quality=88)
    title=soup.select_one('h1')
    return {'sku':sku,'name':row['name'],'source_page':page,'source_title':title.get_text(' ',strip=True) if title else '',
            'source_image':source,'path':target.relative_to(APP).as_posix(),'width':im.width,'height':im.height}

if __name__=='__main__':
    manifest_path=ROOT/'tools/image-sources.json'
    existing=json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else []
    done={x['sku'] for x in existing};rows=[p for p in search() if p.get('sku') in PAGES and p['sku'] not in done]
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures={executor.submit(fetch,row):row['sku'] for row in rows}
        for future in as_completed(futures):
            try:
                result=future.result();existing.append(result);print('OK',result['sku'],result['source_title'][:100],flush=True)
                manifest_path.write_text(json.dumps(existing,ensure_ascii=False,indent=2),encoding='utf-8')
            except Exception as exc:print('FAILED',futures[future],str(exc)[:160],flush=True)
    print('Downloaded',len(existing),'of',len(PAGES),flush=True)
