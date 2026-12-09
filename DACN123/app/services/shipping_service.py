"""Merchant-configured delivery charges, not live carrier quotations."""
OPTIONS = [
    {'id': 'ghn', 'name': 'Giao Hàng Nhanh', 'fee': 30000, 'eta': 'Dự kiến 2–4 ngày'},
    {'id': 'ghtk', 'name': 'Giao Hàng Tiết Kiệm', 'fee': 25000, 'eta': 'Dự kiến 3–5 ngày'},
    {'id': 'viettel', 'name': 'Viettel Post', 'fee': 35000, 'eta': 'Dự kiến 2–5 ngày'},
]


def get_option(code):
    option = next((o for o in OPTIONS if o['id'] == code), None)
    if not option:
        raise ValueError('Vui lòng chọn đơn vị vận chuyển hợp lệ.')
    return dict(option)
