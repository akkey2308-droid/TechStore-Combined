import tkinter as tk
from tkinter import ttk, messagebox
from app.utils.formatters import money
from app.utils.validators import parse_price, ValidationError

class PaymentDialog(tk.Toplevel):
    def __init__(self,parent,total):
        super().__init__(parent);self.title('Thanh toán');self.result=None;self.total=total;self.transient(parent);self.grab_set()
        self.code='POS'+__import__('secrets').token_hex(5).upper()
        body=ttk.Frame(self,padding=24);body.pack()
        ttk.Label(body,text='Tổng thanh toán: '+money(total),font=('Segoe UI',16,'bold')).pack(pady=10)
        self.method=tk.StringVar(value='cash')
        for text,value in [('Tiền mặt','cash'),('Chuyển khoản / QR','bank_transfer')]:ttk.Radiobutton(body,text=text,variable=self.method,value=value,command=self.refresh).pack(anchor='w')
        ttk.Label(body,text='Tiền khách đưa (tiền mặt)').pack(anchor='w',pady=(12,0))
        self.received=ttk.Entry(body);self.received.insert(0,str(int(total)));self.received.pack(fill='x');self.received.bind('<KeyRelease>',lambda e:self.refresh())
        self.change=ttk.Label(body);self.change.pack(pady=8)
        self.qr=ttk.Label(body,wraplength=400);self.qr.pack()
        self.paid=tk.BooleanVar();ttk.Checkbutton(body,text='Đã kiểm tra nhận đủ tiền chuyển khoản',variable=self.paid).pack(pady=8)
        ttk.Button(body,text='Hoàn tất thanh toán',command=self.submit).pack(fill='x');self.refresh()
    def refresh(self):
        try:self.change.config(text='Tiền thừa: '+money(max(0,parse_price(self.received.get() or '0')-self.total)))
        except (ValueError, ValidationError):self.change.config(text='Số tiền không hợp lệ')
        self.qr.config(image='',text='')
        if self.method.get()=='bank_transfer':
            import os
            from urllib.parse import urlencode
            if not all(os.getenv(k) for k in ['BANK_BIN','BANK_ACCOUNT','BANK_NAME']):
                self.qr.config(text='Chưa cấu hình BANK_BIN, BANK_ACCOUNT, BANK_NAME trong .env. Có thể đối soát chuyển khoản thủ công.');return
            # Open QR in the browser, avoiding network work on the Tk event loop.
            import webbrowser
            query=urlencode({'amount':int(self.total),'addInfo':self.code,'accountName':os.getenv('BANK_NAME')})
            url=f"https://img.vietqr.io/image/{os.getenv('BANK_BIN')}-{os.getenv('BANK_ACCOUNT')}-compact2.png?{query}"
            self.qr.config(text='Bấm để mở mã QR · Nội dung: '+self.code,cursor='hand2');self.qr.bind('<Button-1>',lambda e:webbrowser.open(url))
    def submit(self):
        try:
            received=parse_price(self.received.get() or '0') if self.method.get()=='cash' else self.total
            if received<self.total:raise ValueError('Tiền khách đưa chưa đủ.')
            if self.method.get()=='bank_transfer' and not self.paid.get():raise ValueError('Cần xác nhận đã nhận chuyển khoản.')
            self.result={'payment_method':self.method.get(),'payment_status':'paid','cash_received':received,'change':received-self.total,'channel':'pos','payment_reference':self.code};self.destroy()
        except (ValueError, ValidationError) as e:messagebox.showwarning('Thanh toán',str(e),parent=self)
