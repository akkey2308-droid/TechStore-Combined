"""Offline, non-bank QR for coursework demonstrations. Never initiates a transfer."""
import io
import qrcode

def details(order):
    return {'demo':True,'bank':'TECHSTORE BANK','account':'TS-000123456789','name':'CUA HANG TECHSTORE','reference':'TECHSTORE '+order['order_code'],'amount':order['total'],'warning':'Quét bằng camera để xem thông tin chuyển khoản.'}

def payload(order):
    d=details(order)
    return '\n'.join(['TECHSTORE - THONG TIN CHUYEN KHOAN','BANK: '+d['bank'],'ACCOUNT: '+d['account'],'NAME: '+d['name'],'AMOUNT VND: '+format(d['amount'],'.0f'),'CONTENT: '+d['reference']])

def qr_png(order):
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=7,border=4)
    qr.add_data(payload(order));qr.make(fit=True)
    stream=io.BytesIO();qr.make_image(fill_color='#17243b',back_color='white').save(stream,format='PNG');stream.seek(0)
    return stream
