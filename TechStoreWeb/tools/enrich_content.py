"""Enrich catalog content from recorded product sources; never alter prices or inventory."""
import json,sys
from pathlib import Path
from datetime import datetime
from bson import json_util
ROOT=Path(__file__).resolve().parents[1];APP=ROOT.parent/'DACN123';sys.path.insert(0,str(APP))
from app.database.connection import get_db
from presentation_copy import clean
# Model-wide features only when the sample catalog does not identify an exact hardware variant.
EXTRA={
'PK005':('Keychron','Bàn phím cơ bố cục gọn, giữ hàng phím chức năng và hỗ trợ chuyển đổi giữa máy Mac và Windows.',{'Bố cục':'75%, 84 phím','Kết nối':'Bluetooth 5.1 / cáp USB-C','Thiết bị Bluetooth':'Tối đa 3 thiết bị','Pin':'4000 mAh','Tương thích':'macOS / Windows','Phiên bản':'K2 Version 2; switch và đèn tùy lựa chọn'}),
'TN006':('Soundcore','Tai nghe chụp tai phù hợp nghe nhạc và làm việc trong môi trường có tiếng ồn. Có các chế độ chống ồn theo bối cảnh sử dụng.',{'Kiểu tai nghe':'Chụp tai không dây','Chống ồn':'Hybrid ANC; Transport / Outdoor / Indoor','Driver':'40 mm','Kết nối':'Bluetooth / AUX','Lưu ý':'ANC không hoạt động khi dùng cáp AUX'}),
'DT007':('Google','Pixel 8 hướng đến trải nghiệm Android và chụp ảnh hằng ngày trong thiết kế gọn. Màn hình OLED hỗ trợ thao tác mượt và hiển thị tương phản cao.',{'Chip xử lý':'Google Tensor G3','RAM':'8 GB','Màn hình':'OLED 6,2 inch, tối đa 120 Hz','Camera chính':'50 MP','Kết nối sạc':'USB-C','Dung lượng lưu trữ':'128 / 256 GB tùy phiên bản'}),
'WEB0079':('ASUS','Zenbook Pro Dual Screen có thiết kế hai màn hình, thuận tiện bố trí công cụ sáng tạo và nội dung làm việc đồng thời.',{'Dòng máy':'Zenbook Pro Dual Screen','Thiết kế':'Hai màn hình','Loại thiết bị':'Laptop','Mục đích':'Đa nhiệm, sáng tạo nội dung','Cấu hình':'CPU / RAM / SSD phụ thuộc mã máy; xác nhận trước khi mua'}),
'WEB0080':('Huawei','MateBook X Pro là laptop mỏng với màn hình cảm ứng độ phân giải cao, phù hợp người cần máy tính làm việc di động.',{'Dòng máy':'MateBook X Pro','Màn hình':'Cảm ứng, độ phân giải cao','Kiểu máy':'Laptop mỏng','Cấu hình':'Phụ thuộc năm sản xuất và mã máy; xác nhận CPU / RAM / SSD'}),
'WEB0081':('Lenovo','Yoga 920 có thiết kế chuyển đổi giữa laptop và máy tính bảng để linh hoạt làm việc, xem nội dung hoặc thao tác cảm ứng.',{'Dòng máy':'Yoga 920','Thiết kế':'Laptop 2 trong 1','Bản lề':'Xoay chuyển đổi chế độ','Chế độ dùng':'Laptop / máy tính bảng','Cấu hình':'CPU / RAM / SSD tùy phiên bản'}),
'WEB0082':('Dell','XPS 13 9300 có màn hình InfinityEdge viền mỏng trong thân máy nhỏ gọn, phù hợp mang theo để làm việc và giải trí.',{'Model':'XPS 13 9300','Màn hình':'InfinityEdge','Loại thiết bị':'Laptop','Cấu hình':'CPU / RAM / SSD và cảm ứng tùy phiên bản'}),
'WEB0099':('Amazon','Echo Plus là loa thông minh có Alexa, dùng điều khiển bằng giọng nói và kết nối các thiết bị nhà thông minh tương thích.',{'Dòng loa':'Echo Plus','Trợ lý giọng nói':'Alexa','Chức năng':'Phát âm thanh, điều khiển nhà thông minh','Loại thiết bị':'Loa thông minh','Lưu ý':'Tính năng phụ thuộc dịch vụ và khu vực'}),
'WEB0100':('Apple','AirPods là tai nghe không dây hỗ trợ ghép đôi thuận tiện và Siri, phù hợp nghe nhạc và sử dụng khi di chuyển.',{'Dòng sản phẩm':'AirPods','Kiểu tai nghe':'Không dây','Trợ lý':'Siri','Ghép đôi':'Không dây với thiết bị tương thích','Thế hệ':'Chưa chỉ định trong dữ liệu mẫu; cần xác nhận'}),
'WEB0101':('Apple','AirPods Max kết hợp thiết kế chụp tai với chống ồn chủ động và cân bằng âm thanh thích ứng để nghe nhạc tập trung hơn.',{'Kiểu tai nghe':'Chụp tai','Màu sắc':'Silver / bạc','Chống ồn':'Chủ động ANC','Âm thanh':'Adaptive EQ','Cổng sạc':'Tùy phiên bản Lightning / USB-C; xác nhận trước khi mua'}),
'WEB0103':('Apple','HomePod mini là loa thông minh nhỏ gọn dành cho hệ sinh thái Apple, phù hợp bổ sung âm thanh cho bàn làm việc hoặc phòng sinh hoạt.',{'Dòng sản phẩm':'HomePod mini','Loại thiết bị':'Loa thông minh','Màu trong dữ liệu':'Cosmic Grey','Hệ sinh thái':'Apple','Ứng dụng':'Nghe nhạc và nhà thông minh tương thích'}),
'WEB0104':('Apple','Bộ sạc dành cho iPhone hỗ trợ nạp năng lượng hằng ngày. Cần chọn đúng cáp, cổng kết nối và công suất cho thiết bị.',{'Loại phụ kiện':'Bộ sạc iPhone','Hãng':'Apple','Thiết bị sử dụng':'iPhone tương thích','Công suất và cổng':'Dữ liệu mẫu chưa chỉ định model; xác nhận khi mua'}),
'WEB0105':('Apple','MagSafe Battery Pack gắn từ tính vào iPhone tương thích để bổ sung năng lượng khi di chuyển, hạn chế phải cầm thêm dây sạc.',{'Dòng sản phẩm':'MagSafe Battery Pack','Loại phụ kiện':'Pin sạc gắn từ tính','Kết nối':'MagSafe','Tương thích':'iPhone hỗ trợ MagSafe','Cách sử dụng':'Gắn vào mặt lưng thiết bị tương thích'}),
'WEB0106':('Apple','Apple Watch Series 4 hỗ trợ theo dõi nhịp tim và hoạt động thể chất, hiển thị thông tin trên màn hình Retina.',{'Dòng sản phẩm':'Apple Watch Series 4','Màu sắc':'Gold / vàng','Màn hình':'Retina','Theo dõi sức khỏe':'Nhịp tim, hoạt động thể chất','Phiên bản':'Kích thước và GPS / Cellular cần xác nhận'}),
'WEB0107':('Beats','Beats Flex là tai nghe không dây có hai bên tai hút nam châm, thích hợp nghe nhạc trong sinh hoạt và khi di chuyển.',{'Kiểu tai nghe':'Không dây dạng dây nối','Thiết kế':'Tai nghe nam châm','Pin':'Tối đa 12 giờ theo thông tin sản phẩm','Dòng sản phẩm':'Beats Flex'}),
'WEB0108':('Apple','Ốp silicone màu Plum bảo vệ iPhone 12 và hỗ trợ gắn phụ kiện MagSafe thuận tiện.',{'Tương thích':'iPhone 12','Chất liệu':'Silicone','Màu sắc':'Plum','Kết nối phụ kiện':'MagSafe','Loại phụ kiện':'Ốp bảo vệ'}),
'WEB0123':('Apple','iPhone 13 Pro chú trọng khả năng chụp ảnh, xử lý ứng dụng và chất lượng hiển thị cho nhu cầu sử dụng hằng ngày.',{'Dòng máy':'iPhone 13 Pro','Hệ điều hành':'iOS','Loại thiết bị':'Điện thoại thông minh','Dung lượng':'Tùy phiên bản; xác nhận khi mua'}),
'WEB0124':('Apple','iPhone X sử dụng màn hình OLED tràn cạnh và nhận diện khuôn mặt Face ID, phù hợp người dùng hệ sinh thái Apple.',{'Dòng máy':'iPhone X','Màn hình':'OLED','Bảo mật':'Face ID','Hệ điều hành':'iOS','Dung lượng':'Tùy phiên bản'}),
'WEB0125':('OPPO','OPPO A57 hướng đến nhu cầu liên lạc, sử dụng ứng dụng và giải trí hằng ngày với thiết kế điện thoại dễ sử dụng.',{'Dòng máy':'A57','Hệ điều hành':'Android / ColorOS','Loại thiết bị':'Điện thoại thông minh','Phiên bản':'Tên A57 có nhiều đời; năm máy, RAM và bộ nhớ cần xác nhận'}),
'WEB0126':('OPPO','OPPO F19 Pro Plus chú trọng tính năng chụp ảnh và hiệu năng sử dụng ứng dụng trong một thiết bị di động.',{'Dòng máy':'F19 Pro Plus','Hệ điều hành':'Android / ColorOS','Loại thiết bị':'Điện thoại thông minh','Cấu hình':'RAM và bộ nhớ tùy phiên bản'}),
'WEB0128':('realme','realme C35 phục vụ các nhu cầu liên lạc, học tập và giải trí cơ bản với giao diện điện thoại dễ làm quen.',{'Dòng máy':'C35','Hệ điều hành':'Android','Loại thiết bị':'Điện thoại thông minh','Cấu hình':'RAM và bộ nhớ tùy phiên bản'}),
'WEB0131':('Samsung','Galaxy S7 kết hợp màn hình độ phân giải cao và camera trong thiết kế điện thoại nhỏ gọn cho các tác vụ hằng ngày.',{'Dòng máy':'Galaxy S7','Hệ điều hành':'Android','Loại thiết bị':'Điện thoại thông minh','Cấu hình':'Chip và bộ nhớ tùy thị trường'}),
'WEB0132':('Samsung','Galaxy S8 có màn hình Infinity Display, phù hợp xem nội dung, chụp ảnh và sử dụng các ứng dụng Android.',{'Dòng máy':'Galaxy S8','Màn hình':'Infinity Display','Hệ điều hành':'Android','Cấu hình':'Chip và bộ nhớ tùy thị trường'}),
'WEB0133':('Samsung','Galaxy S10 sử dụng màn hình Dynamic AMOLED và hệ thống camera đa dụng để xem nội dung và ghi lại hình ảnh hằng ngày.',{'Dòng máy':'Galaxy S10','Màn hình':'Dynamic AMOLED','Hệ điều hành':'Android','Cấu hình':'Chip và bộ nhớ tùy thị trường'}),
'WEB0159':('Apple','iPad mini 2021 có thiết kế máy tính bảng gọn với màn hình Retina, thuận tiện đọc tài liệu, học tập và giải trí khi di chuyển.',{'Dòng máy':'iPad mini 2021','Màu sắc':'Starlight','Màn hình':'Retina','Bộ xử lý':'Apple A-series','Phiên bản':'Dung lượng và Wi-Fi / Cellular cần xác nhận'}),
'WEB0160':('Samsung','Galaxy Tab S8 Plus có màn hình AMOLED lớn và hỗ trợ S Pen, thích hợp ghi chú, học tập và giải trí.',{'Dòng máy':'Galaxy Tab S8 Plus','Màu sắc':'Grey / xám','Màn hình':'AMOLED','Bút cảm ứng':'Hỗ trợ S Pen','Hệ điều hành':'Android','Phiên bản':'Dung lượng và kết nối di động cần xác nhận'})}
BRANDS={'DT':'','LT':'','MT':'','TN':''}
def enrich(p):
 sku=p['sku'];cache=ROOT/'tools/spec-cache'/f'{sku}.json';source=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {};specs=source.get('specs',{})
 if sku in EXTRA:
  brand,desc,manual=EXTRA[sku];specs=manual|specs
 else:
  name=p['name'];brand=next((b for b in ['Samsung','Xiaomi','OPPO','Sony','JBL','Anker','Logitech','Lenovo','Dell','HP','Acer','Asus'] if b.lower() in name.lower()),'Apple' if any(x in name for x in ['iPhone','iPad','MacBook','AirPods']) else 'Phụ kiện tương thích')
  intro={'Laptop':'phù hợp làm việc, học tập và sử dụng các ứng dụng trên máy tính','Điện thoại':'phục vụ liên lạc, chụp ảnh và giải trí di động','Máy tính bảng':'phù hợp đọc tài liệu, học tập và giải trí trên màn hình lớn','Tai nghe':'phù hợp nghe nhạc và đàm thoại trên thiết bị tương thích','Phụ kiện':'bổ sung tiện ích cho thiết bị công nghệ trong sử dụng hằng ngày'}
  desc=f"{name} {intro.get(p['category'],'phục vụ nhu cầu sử dụng hằng ngày')}."
  if sku=='PK002':specs={'Đầu vào':'USB-C','Đầu ra':'Lightning','Chiều dài':'1 m','Chức năng':'Sạc và kết nối thiết bị Lightning'}
  if sku=='PK003':specs={'Tương thích':'iPhone 15 Pro Max','Loại phụ kiện':'Ốp bảo vệ mặt lưng','Thiết kế':'Ốp trong','Mục đích':'Hạn chế trầy xước khi sử dụng'}
  if sku=='PK007':specs={'Chất liệu':'Nhôm','Loại phụ kiện':'Giá đỡ laptop','Thiết kế':'Khung thoáng','Mục đích':'Nâng góc đặt máy, bố trí bàn làm việc'}
  if p['category']=='Laptop':desc+=' Thông số bên dưới tham khảo cấu hình tại nguồn: '+source.get('title','').split('|')[0].strip()+'. Các cấu hình cùng dòng có thể khác CPU, RAM và SSD; xác nhận mã máy trước khi mua.'
 # Keep copy readable, avoid duplicating long marketing claims in specs.
 specs={str(k):str(v).replace('\n',' ') for k,v in specs.items() if v}
 if p.get('sample_data'):desc+=' Giá và tồn kho là dữ liệu minh họa cho đồ án.'
 assert len(specs)>=3,(sku,specs)
 if len(specs)>4:desc+='\n\nĐiểm đáng chú ý: '+ '; '.join(f'{k.lower()}: {v[:110]}' for k,v in list(specs.items())[:3])+'.'
 return {'brand':brand,'description':clean(desc),'specifications':clean('\n'.join(f'{k}: {v}' for k,v in specs.items())),'warranty':p.get('warranty') or 'Liên hệ cửa hàng xác nhận theo sản phẩm','specification_source':source.get('source') or p.get('data_source'),'content_updated_at':datetime.now()}
if __name__=='__main__':
 db=get_db();rows=list(db.products.find({'active':{'$ne':False}}));updates=[(p,enrich(p)) for p in rows]
 (ROOT/'tools/content-manifest.json').write_text(json_util.dumps([{'sku':p['sku'],**u} for p,u in updates],ensure_ascii=False,indent=2),encoding='utf-8')
 print('Prepared',len(updates),'products')
 if '--apply' in sys.argv:
  backup=APP/'data/backups'/('content-before-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.json');backup.write_text(json_util.dumps(rows,ensure_ascii=False),encoding='utf-8')
  for p,u in updates:db.products.update_one({'_id':p['_id']},{'$set':u})
  print('Updated',len(updates),'backup',backup)
