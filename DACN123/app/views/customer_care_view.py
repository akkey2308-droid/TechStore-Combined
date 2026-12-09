"""Staff inbox for storefront support requests and product reviews."""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from bson import ObjectId
from app.views.base_frame import BaseFrame,make_title
from app.database.connection import get_db

class CustomerCareView(BaseFrame):
    def __init__(self,parent,app):
        super().__init__(parent,app);make_title(self,'Chăm sóc khách hàng','Yêu cầu bảo hành / đổi trả từ website và đánh giá sản phẩm')
        ttk.Button(self,text='Làm mới',command=self.on_show).pack(anchor='e')
        if self.app.user.get('role')=='admin':
            ttk.Button(self,text='Thông tin liên hệ trên website',command=self.contact).pack(anchor='e',pady=4)
        tabs=ttk.Notebook(self);tabs.pack(fill='both',expand=True,pady=12)
        self.trees={}
        for key,title,columns in [('support','Yêu cầu hỗ trợ',[('code','Mã yêu cầu'),('name','Khách hàng'),('phone','Điện thoại'),('product','Sản phẩm'),('status','Trạng thái')]),('reviews','Đánh giá sản phẩm',[('product','Sản phẩm'),('name','Tên hiển thị'),('rating','Sao'),('type','Loại'),('state','Hiển thị')])]:
            frame=ttk.Frame(tabs);tabs.add(frame,text=title)
            tree=ttk.Treeview(frame,columns=[k for k,_ in columns],show='headings')
            for k,label in columns:tree.heading(k,text=label);tree.column(k,width=190,stretch=True)
            scroll=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);tree.configure(yscrollcommand=scroll.set)
            tree.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');tree.bind('<Double-1>',lambda e,k=key:self.detail(k));self.trees[key]=tree
        controls=ttk.Frame(self);controls.pack(fill='x')
        ttk.Button(controls,text='Mở yêu cầu hỗ trợ',command=lambda:self.detail('support')).pack(side='left',padx=5)
        ttk.Button(controls,text='Xem / ẩn đánh giá',command=lambda:self.detail('reviews')).pack(side='left',padx=5)
    def contact(self):
        win=tk.Toplevel(self);win.title('Liên hệ cửa hàng');win.geometry('550x330')
        body=ttk.Frame(win,padding=20);body.pack(fill='both',expand=True)
        current=get_db().store_settings.find_one({'_id':'public_contact'}) or {};fields={}
        for key,label in [('phone','Điện thoại'),('email','Email'),('address','Địa chỉ cửa hàng')]:
            ttk.Label(body,text=label).pack(anchor='w');entry=ttk.Entry(body);entry.insert(0,current.get(key,''));entry.pack(fill='x',pady=(4,12));fields[key]=entry
        def save():
            data={k:e.get().strip() for k,e in fields.items()}
            if any(len(v)>250 for v in data.values()):return messagebox.showerror('Dữ liệu dài','Mỗi trường tối đa 250 ký tự.',parent=win)
            get_db().store_settings.update_one({'_id':'public_contact'},{'$set':data},upsert=True);win.destroy()
        ttk.Button(body,text='Lưu thông tin liên hệ',command=save).pack(pady=10)

    def on_show(self):
        db=get_db();self.rows={'support':{},'reviews':{}};names={str(p['_id']):p['name'] for p in db.products.find({}, {'name':1})}
        for key,collection in [('support',db.support_requests),('reviews',db.reviews)]:
            tree=self.trees[key];tree.delete(*tree.get_children())
            for r in collection.find().sort('created_at',-1).limit(1000):
                rid=str(r['_id']);self.rows[key][rid]=r
                values=(r['code'],r['name'],r['phone'],r['product'],{'new':'Mới','processing':'Đang xử lý','resolved':'Hoàn tất'}.get(r['status'],r['status'])) if key=='support' else (names.get(str(r['product_id']),'Sản phẩm đã xóa'),r['name'],r['rating'],'Đánh giá sản phẩm','Ẩn' if r.get('hidden') else 'Hiện')
                tree.insert('','end',iid=rid,values=values)
    def detail(self,key):
        selected=self.trees[key].selection()
        if not selected:return
        r=self.rows[key][selected[0]];win=tk.Toplevel(self);win.title('Chi tiết chăm sóc khách hàng');win.geometry('700x650')
        body=ttk.Frame(win,padding=20);body.pack(fill='both',expand=True)
        content=(f"{r['code']} · {r['name']} · {r['phone']}\nEmail: {r.get('email','')}\nĐơn: {r.get('order_code','')}\nSản phẩm: {r['product']}\nLoại: {r['kind']}\n\n{r['message']}" if key=='support' else f"{r['name']} · {r['rating']}/5 sao\nĐánh giá sản phẩm\n\n{r['comment']}")
        text=tk.Text(body,height=12,wrap='word');text.insert('1.0',content);text.configure(state='disabled');text.pack(fill='both',expand=True)
        if key=='support':
            labels={'new':'Đã tiếp nhận','processing':'Đang xử lý','resolved':'Đã hoàn tất'}
            state=ttk.Combobox(body,values=list(labels.values()),state='readonly');state.set(labels[r['status']]);state.pack(fill='x',pady=10)
            ttk.Label(body,text='Phản hồi hiển thị cho khách hàng trên website').pack(anchor='w')
            reply=tk.Text(body,height=6,wrap='word');reply.insert('1.0',r.get('reply',''));reply.pack(fill='x',pady=10)
            def save():
                value=reply.get('1.0','end').strip()
                if len(value)>3000:return messagebox.showerror('Nội dung dài','Phản hồi tối đa 3000 ký tự.',parent=win)
                get_db().support_requests.update_one({'_id':r['_id']},{'$set':{'status':next(k for k,v in labels.items() if v==state.get()),'reply':value,'updated_at':datetime.utcnow()}})
                win.destroy();self.on_show()
            ttk.Button(body,text='Lưu trạng thái và phản hồi',command=save).pack()
        else:
            def toggle():
                get_db().reviews.update_one({'_id':r['_id']},{'$set':{'hidden':not r.get('hidden',False)}});win.destroy();self.on_show()
            ttk.Button(body,text='Hiện đánh giá' if r.get('hidden') else 'Ẩn đánh giá',command=toggle).pack(pady=15)
