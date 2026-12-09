import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from bson import ObjectId
from app.views.base_frame import BaseFrame, make_title
from app.services import promotion_service
from app.database.connection import get_db
from app.models import category, product
from app.utils.formatters import dt


class PromotionView(BaseFrame):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.selected_id = None
        make_title(self, 'Chương trình giảm giá online', 'Tự động theo thời gian · lấy ưu đãi tốt nhất · giữ nguyên giá gốc và hóa đơn cũ')
        controls = ttk.Frame(self); controls.pack(fill='x', pady=8)
        for label, callback in [('Thêm chương trình',self.new),('Sửa chương trình',self.edit),('Bật / tắt',self.toggle),('Làm mới',self.reload)]:
            ttk.Button(controls,text=label,command=callback).pack(side='left',padx=4)
        self.tree = ttk.Treeview(self,columns=('title','discount','scope','start','end','state'),show='headings')
        for key,title,width in [('title','Chương trình',240),('discount','Mức giảm',110),('scope','Phạm vi',180),('start','Bắt đầu',145),('end','Kết thúc',145),('state','Trạng thái',125)]:
            self.tree.heading(key,text=title);self.tree.column(key,width=width)
        self.tree.pack(fill='both',expand=True);self.tree.bind('<Double-1>',lambda e:self.edit())
        ttk.Label(self,text='Khuyến mãi áp dụng trên website. Giá cuối cùng được tính lại khi đặt hàng; các chương trình không cộng dồn.').pack(anchor='w',pady=12)
        self.rows = {}

    def on_show(self):self.reload()

    def reload(self):
        self.rows={str(p['_id']):p for p in promotion_service.list_all()}
        self.tree.delete(*self.tree.get_children());now=datetime.now()
        for pid,p in self.rows.items():
            state='Tắt' if not p['enabled'] else ('Sắp diễn ra' if now<p['starts_at'] else 'Đã hết hạn' if now>=p['ends_at'] else 'Đang áp dụng')
            amount=f"{p['value']:g}%" if p['kind']=='percent' else f"{p['value']:,.0f} đ"
            scope=f"{len(p['product_ids'])} sản phẩm" if p.get('product_ids') else p.get('category') or 'Tất cả sản phẩm'
            self.tree.insert('','end',iid=pid,values=(p['title'],amount,scope,dt(p['starts_at']),dt(p['ends_at']),state))

    def new(self):self.form()
    def edit(self):
        selected=self.tree.selection()
        if selected:self.form(self.rows[selected[0]])
    def toggle(self):
        selected=self.tree.selection()
        if selected:
            p=self.rows[selected[0]]
            get_db().promotions.update_one({'_id':p['_id']},{'$set':{'enabled':not p['enabled'],'updated_at':datetime.now()}})
            self.reload()

    def form(self, existing=None):
        p=existing or {};win=tk.Toplevel(self);win.title('Chương trình giảm giá');win.geometry('660x720');win.transient(self);win.grab_set()
        body=ttk.Frame(win,padding=20);body.pack(fill='both',expand=True)
        fields={}
        defaults={'title':'','value':'10','starts_at':datetime.now().strftime('%Y-%m-%d %H:%M'),'ends_at':(datetime.now()+timedelta(days=30)).strftime('%Y-%m-%d %H:%M')}
        for key,label in [('title','Tên chương trình'),('value','Mức giảm'),('starts_at','Bắt đầu (YYYY-MM-DD HH:MM)'),('ends_at','Kết thúc (YYYY-MM-DD HH:MM)')]:
            ttk.Label(body,text=label).pack(anchor='w',pady=(8,3));entry=ttk.Entry(body)
            value=p.get(key,defaults[key]);entry.insert(0,value.strftime('%Y-%m-%d %H:%M') if isinstance(value,datetime) else str(value));entry.pack(fill='x');fields[key]=entry
        kind=ttk.Combobox(body,values=['Phần trăm (%)','Số tiền (đ)'],state='readonly');kind.set('Số tiền (đ)' if p.get('kind')=='fixed' else 'Phần trăm (%)');kind.pack(fill='x',pady=10)
        cat=ttk.Combobox(body,values=['Tất cả danh mục']+category.list_names(),state='readonly');cat.set(p.get('category') or 'Tất cả danh mục');cat.pack(fill='x',pady=6)
        enabled=tk.BooleanVar(value=p.get('enabled',True));ttk.Checkbutton(body,text='Kích hoạt chương trình',variable=enabled).pack(anchor='w',pady=5)
        ttk.Label(body,text='Chọn sản phẩm cụ thể (Ctrl/click nhiều dòng; bỏ chọn = toàn danh mục)').pack(anchor='w',pady=5)
        choices=product.search();listing=tk.Listbox(body,selectmode='extended',exportselection=False,height=8)
        for i,item in enumerate(choices):
            listing.insert('end',item['name'])
            if str(item['_id']) in p.get('product_ids',[]):listing.selection_set(i)
        listing.pack(fill='both',expand=True)
        ttk.Button(body,text='Bỏ chọn sản phẩm',command=lambda:listing.selection_clear(0,'end')).pack(anchor='w',pady=5)
        def save():
            try:
                data={k:entry.get().strip() for k,entry in fields.items()}
                for k in ('starts_at','ends_at'):data[k]=datetime.strptime(data[k],'%Y-%m-%d %H:%M')
                data.update(kind='percent' if kind.get().startswith('Phần') else 'fixed',category='' if cat.get()=='Tất cả danh mục' else cat.get(),enabled=enabled.get(),product_ids=[str(choices[i]['_id']) for i in listing.curselection()])
                promotion_service.save(data,p.get('_id'));win.destroy();self.reload()
            except (ValueError,TypeError) as exc:messagebox.showerror('Dữ liệu không hợp lệ',str(exc),parent=win)
        ttk.Button(body,text='Lưu chương trình',command=save,style='Accent.TButton').pack(fill='x',pady=10)
