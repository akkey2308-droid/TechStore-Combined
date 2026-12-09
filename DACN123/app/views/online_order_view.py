"""Online order workbench: filters, fulfillment, payments and event history."""
import re
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from app.views.base_frame import BaseFrame, make_title
from app.database.connection import get_db
from app.services.online_service import STATES, update_order, cancel_online
from app.services.shipping_service import OPTIONS
from app.utils.formatters import money, dt

PAYMENTS = {'unpaid': 'Chưa thanh toán', 'paid': 'Đã thanh toán', 'refund_pending': 'Chờ hoàn tiền', 'refunded': 'Đã hoàn tiền'}


class OnlineOrderView(BaseFrame):
    workflow = "online"
    def __init__(self, parent, app):
        super().__init__(parent, app)
        is_shipping = self.workflow == 'shipping'
        make_title(self, 'Quản lý vận chuyển' if is_shipping else 'Quản lý đơn hàng online', 'Đơn đã xác nhận · bàn giao vận chuyển · theo dõi giao hàng · thu COD' if is_shipping else 'Tiếp nhận · kiểm tra thanh toán · xác nhận để chuyển sang tab Vận chuyển')
        bar = ttk.LabelFrame(self, text='Tìm kiếm và lọc', padding=10)
        bar.pack(fill='x', pady=10)
        ttk.Label(bar, text='Mã đơn / khách / điện thoại').grid(row=0, column=0, sticky='w')
        self.keyword = ttk.Entry(bar, width=30)
        self.keyword.grid(row=1, column=0, padx=(0, 12), pady=5)
        self.keyword.bind('<Return>', lambda e: self.reload())
        ttk.Label(bar, text='Trạng thái đơn').grid(row=0, column=1, sticky='w')
        self.filter = ttk.Combobox(bar, values=['Tất cả']+[v for k,v in STATES.items() if not is_shipping or k in ('confirmed','shipping','completed')], state='readonly', width=19)
        self.filter.set('Tất cả'); self.filter.grid(row=1, column=1, padx=(0, 12))
        ttk.Label(bar, text='Thanh toán').grid(row=0, column=2, sticky='w')
        self.payment_filter = ttk.Combobox(bar, values=['Tất cả']+list(PAYMENTS.values()), state='readonly', width=19)
        self.payment_filter.set('Tất cả'); self.payment_filter.grid(row=1, column=2, padx=(0, 12))
        ttk.Button(bar, text='Tìm / Làm mới', command=self.reload).grid(row=1, column=3, padx=5)
        ttk.Button(bar, text='Xuất Excel', command=self.export).grid(row=1, column=4, padx=5)
        for box in [self.filter, self.payment_filter]:
            box.bind('<<ComboboxSelected>>', lambda e: self.reload())
        self.summary = ttk.Label(self, text='')
        self.summary.pack(anchor='w', pady=(0, 10))
        table = ttk.Frame(self); table.pack(fill='both', expand=True)
        columns = [('code','Mã đơn',155),('time','Ngày đặt',145),('name','Khách hàng',170),('phone','Điện thoại',110),('total','Tổng tiền',120),('status','Trạng thái',125),('paid','Thanh toán',125),('carrier','Vận chuyển',145)]
        self.tree = ttk.Treeview(table, columns=[c[0] for c in columns], show='headings')
        for key, label, width in columns:
            self.tree.heading(key, text=label); self.tree.column(key, width=width, minwidth=90, stretch=False)
        scroll_y = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        scroll_x = ttk.Scrollbar(table, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.grid(row=0,column=0,sticky='nsew');scroll_y.grid(row=0,column=1,sticky='ns');scroll_x.grid(row=1,column=0,sticky='ew')
        table.rowconfigure(0,weight=1);table.columnconfigure(0,weight=1)
        self.tree.tag_configure('pending', background='#fff6df')
        self.tree.tag_configure('cancelled', foreground='#888888')
        self.tree.bind('<Double-1>', lambda e:self.edit())
        ttk.Button(self, text='Mở chi tiết đơn / Xử lý đơn được chọn', command=self.edit, style='Accent.TButton').pack(pady=12)
        self.rows = {}

    def on_show(self):
        self.reload()

    def reload(self):
        try:
            query = {'channel':'online'}
            if self.workflow == 'shipping':
                query['status'] = {'$in': ['confirmed','shipping','completed']}
            if self.filter.get() != 'Tất cả':
                query['status'] = next(k for k,v in STATES.items() if v == self.filter.get())
            if self.payment_filter.get() != 'Tất cả':
                query['payment_status'] = next(k for k,v in PAYMENTS.items() if v == self.payment_filter.get())
            if self.keyword.get().strip():
                regex = {'$regex':re.escape(self.keyword.get().strip()),'$options':'i'}
                query['$or'] = [{key:regex} for key in ['order_code','customer.name','customer.phone','tracking_code']]
            rows = list(get_db().orders.find(query).sort('created_at',-1))
            self.rows = {str(o['_id']):o for o in rows}
            self.tree.delete(*self.tree.get_children())
            for oid,o in self.rows.items():
                self.tree.insert('', 'end', iid=oid, tags=(o['status'],), values=(o['order_code'],dt(o['created_at']),o['customer']['name'],o['customer'].get('phone',''),money(o['total']),STATES.get(o['status'],o['status']),PAYMENTS.get(o.get('payment_status'),''),o.get('carrier','')))
            self.summary.config(text=f"{len(rows)} đơn · Chờ xác nhận: {sum(o['status']=='pending' for o in rows)} · Đang giao: {sum(o['status']=='shipping' for o in rows)} · Chờ hoàn tiền: {sum(o.get('payment_status')=='refund_pending' for o in rows)}")
        except Exception as exc:
            messagebox.showerror('Lỗi tải đơn hàng', str(exc), parent=self)

    def export(self):
        from app.services.excel_service import export_orders
        try:
            path = export_orders(list(self.rows.values()))
            messagebox.showinfo('Đã xuất Excel', str(path), parent=self)
        except Exception as exc:
            messagebox.showerror('Lỗi xuất Excel', str(exc), parent=self)

    def edit(self):
        selection = self.tree.selection()
        if not selection:
            return
        from bson import ObjectId
        oid = selection[0]
        o = get_db().orders.find_one({'_id':ObjectId(oid)})
        if not o:
            self.reload();return
        win = tk.Toplevel(self);win.title('Chi tiết '+o['order_code']);win.geometry('980x740');win.minsize(820,620);win.transient(self);win.grab_set()
        head=ttk.Frame(win,padding=16);head.pack(fill='x')
        ttk.Label(head,text=o['order_code'],font=('Segoe UI',18,'bold')).pack(side='left')
        ttk.Label(head,text=f"{STATES[o['status']]} · {dt(o['created_at'])}").pack(side='right')
        actions=ttk.Frame(win,padding=12);actions.pack(side='bottom',fill='x')
        notebook=ttk.Notebook(win);notebook.pack(fill='both',expand=True,padx=16,pady=8)
        overview=ttk.Frame(notebook,padding=16);shipping=ttk.Frame(notebook,padding=16);history=ttk.Frame(notebook,padding=16)
        notebook.add(overview,text='Khách hàng & sản phẩm');notebook.add(shipping,text='Thanh toán & vận chuyển');notebook.add(history,text='Lịch sử xử lý')
        ttk.Label(overview,text=f"Người nhận: {o['customer']['name']}  |  Điện thoại: {o['customer'].get('phone','')}",font=('Segoe UI',11,'bold')).pack(anchor='w')
        ttk.Label(overview,text='Địa chỉ: '+o.get('shipping_address',''),wraplength=850).pack(anchor='w',pady=8)
        ttk.Label(overview,text='Ghi chú khách: '+o.get('note',''),wraplength=850).pack(anchor='w',pady=(0,12))
        items=ttk.Treeview(overview,columns=('sku','name','price','qty','total'),show='headings',height=9)
        for key,label,width in [('sku','Mã SP',90),('name','Sản phẩm',330),('price','Đơn giá',125),('qty','SL',55),('total','Thành tiền',145)]:
            items.heading(key,text=label);items.column(key,width=width)
        for i in o['items']:
            items.insert('','end',values=(i.get('sku',''),i['name'],money(i['price']),i['quantity'],money(i['subtotal'])))
        items.pack(fill='both',expand=True)
        ttk.Label(overview,text=f"Tạm tính: {money(o['subtotal'])}   |   Giảm: {money(o['discount'])}   |   Phí giao: {money(o.get('shipping_fee',0))}\nTỔNG THANH TOÁN: {money(o['total'])}",font=('Segoe UI',12,'bold'),justify='right').pack(anchor='e',pady=16)
        shipping.columnconfigure(1,weight=1)
        ttk.Label(shipping,text='Trạng thái đơn').grid(row=0,column=0,sticky='w',pady=8)
        next_states = {'confirmed':['confirmed','shipping'],'shipping':['shipping','completed']} if self.workflow == 'shipping' else {'pending':['pending','confirmed']}
        state=ttk.Combobox(shipping,values=[STATES[k] for k in next_states.get(o['status'],[o['status']])],state='readonly',width=30)
        state.set(STATES[o['status']]);state.grid(row=0,column=1,sticky='ew',padx=15)
        ttk.Label(shipping,text='Thanh toán hiện tại').grid(row=1,column=0,sticky='w',pady=8)
        method_name={'cod':'COD','bank_transfer':'Chuyển khoản QR'}.get(o.get('payment_method'),'Thanh toán')
        ttk.Label(shipping,text=f"{method_name} · {PAYMENTS.get(o.get('payment_status'),'')}").grid(row=1,column=1,sticky='w',padx=15)
        paid=tk.BooleanVar(value=o.get('payment_status')=='paid')
        ttk.Checkbutton(shipping,text='Đã kiểm tra nhận đủ tiền / đã thu COD',variable=paid).grid(row=2,column=1,sticky='w',padx=15,pady=8)
        ttk.Label(shipping,text='Đơn vị vận chuyển').grid(row=3,column=0,sticky='w',pady=8)
        carrier=ttk.Combobox(shipping,values=[v['name'] for v in OPTIONS],state='readonly');carrier.set(o.get('carrier',''));carrier.grid(row=3,column=1,sticky='ew',padx=15)
        ttk.Label(shipping,text='Mã vận đơn').grid(row=4,column=0,sticky='w',pady=8)
        tracking=ttk.Entry(shipping);tracking.insert(0,o.get('tracking_code',''));tracking.grid(row=4,column=1,sticky='ew',padx=15)
        ttk.Label(shipping,text='Ghi chú nội bộ').grid(row=5,column=0,sticky='nw',pady=8)
        note=tk.Text(shipping,height=6,wrap='word');note.insert('1.0',o.get('admin_note',''));note.grid(row=5,column=1,sticky='ew',padx=15,pady=8)
        ttk.Label(shipping,text='Ghi chú nội bộ không hiển thị cho khách. Khi giao hàng cần nhập mã vận đơn.\nĐơn chuyển khoản cần đối soát trước khi giao; COD cần thu tiền trước khi hoàn tất.',wraplength=750).grid(row=6,column=0,columnspan=2,sticky='w',pady=15)
        timeline=tk.Text(history,wrap='word');timeline.pack(fill='both',expand=True)
        for event in o.get('history',[]):
            timeline.insert('end',f"{dt(event.get('at'))}  —  {STATES.get(event.get('status'),event.get('status',''))}\n{event.get('message','')}  {PAYMENTS.get(event.get('payment_status'),'')}\n\n")
        if not o.get('history'):timeline.insert('end','Đơn cũ chưa có lịch sử chi tiết.')
        timeline.config(state='disabled')
        def save():
            try:
                target=next(k for k,v in STATES.items() if v==state.get())
                update_order(oid,target,paid.get(),carrier.get(),tracking.get(),note.get('1.0','end').strip())
                win.destroy();self.reload()
                if target == 'confirmed' and self.workflow == 'online':
                    self.app.show('shipping')
            except Exception as exc:messagebox.showerror('Không cập nhật được',str(exc),parent=win)
        def cancel():
            if not messagebox.askyesno('Hủy đơn','Hủy đơn và hoàn lại tồn kho? Tiền đã thu cần hoàn riêng.',parent=win):return
            try:cancel_online(oid);win.destroy();self.reload()
            except Exception as exc:messagebox.showerror('Lỗi',str(exc),parent=win)
        def pdf():
            from app.views.order_view import export_order_to_pdf
            export_order_to_pdf(win,o)
        ttk.Button(actions,text='Xuất PDF',command=pdf).pack(side='left',padx=5)
        if o['status'] in ('pending','confirmed'):
            ttk.Button(actions,text='Hủy đơn',command=cancel).pack(side='left',padx=5)
        if o.get('payment_status')=='refund_pending':
            def refunded():
                if messagebox.askyesno('Hoàn tiền','Xác nhận đã chuyển hoàn đủ tiền cho khách?',parent=win):
                    get_db().orders.update_one({'_id':o['_id'],'payment_status':'refund_pending'},{'$set':{'payment_status':'refunded'},'$push':{'history':{'status':'cancelled','payment_status':'refunded','at':datetime.now(),'message':'Cửa hàng xác nhận đã hoàn tiền'}}})
                    win.destroy();self.reload()
            ttk.Button(actions,text='Xác nhận đã hoàn tiền',command=refunded).pack(side='left',padx=5)
        if self.workflow == 'online' and o['status'] in ('confirmed','shipping','completed'):
            ttk.Button(actions,text='Mở tab Vận chuyển',command=lambda:(win.destroy(),self.app.show('shipping'))).pack(side='left',padx=5)
        ttk.Button(actions,text='Đóng',command=win.destroy).pack(side='right',padx=5)
        if o['status'] in next_states:
            ttk.Button(actions,text='Lưu cập nhật',command=save,style='Accent.TButton').pack(side='right',padx=5)
