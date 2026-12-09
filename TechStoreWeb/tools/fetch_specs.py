import requests,json
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
rows=json.load(open('tools/image-sources.json',encoding='utf-8'))
def get(row):
 cache=Path('tools/spec-cache')/(row['sku']+'.json');cache.parent.mkdir(exist_ok=True)
 if cache.exists():return json.loads(cache.read_text(encoding='utf-8'))
 try:
  soup=BeautifulSoup(requests.get(row['source_page'],timeout=20).text,'html.parser');table=soup.select_one('table[class*="TechnicalInfo"]');specs={}
  if table:
   for tr in table.select('tr'):
    cells=tr.select('td')
    if len(cells)==2:specs[cells[0].get_text(' ',strip=True)]=cells[1].get_text(' ',strip=True)
  result={'sku':row['sku'],'source':row['source_page'],'title':soup.title.get_text() if soup.title else '', 'specs':specs}
  cache.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
 except Exception as e:return {'sku':row['sku'],'error':str(e)}
with ThreadPoolExecutor(max_workers=5) as pool:
 for r in pool.map(get,rows):print(r['sku'],len(r.get('specs',{})),r.get('title','')[:110])
