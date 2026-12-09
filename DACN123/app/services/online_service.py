"""Shared online order lifecycle. Stock is reserved at checkout."""
from datetime import datetime
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
import secrets
from app.database.connection import get_db
from app.models import product, customer
from app.services import sales_service

STATES = {"pending": "Chờ xác nhận", "confirmed": "Đã xác nhận", "shipping": "Đang giao", "completed": "Hoàn tất", "cancelled": "Đã hủy"}

def place_order(account, payload):
    key = str(account["_id"]) + ":" + str(payload.get("checkout_key") or secrets.token_hex(16))[:100]
    existing = get_db().orders.find_one({"checkout_key": key})
    if existing:
        return existing["order_code"]
    name = str(payload.get("name", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    address = str(payload.get("address", "")).strip()
    address_detail = {}
    shipping = {"id": "legacy", "name": "", "fee": 0, "eta": ""}
    if "address_detail" in payload:
        from app.services.address_service import validate_address
        address_detail = validate_address(payload["address_detail"])
        address = address_detail["formatted"]
    if "shipping_method" in payload:
        from app.services.shipping_service import get_option
        shipping = get_option(payload["shipping_method"])
    method = payload.get("payment_method")
    if not name or len(name)>120 or not phone.isdigit() or not 9<=len(phone)<=12 or not 10<=len(address)<=500:
        raise ValueError("Nhập họ tên, số điện thoại và địa chỉ giao hàng đầy đủ.")
    if method not in ("cod", "bank_transfer"):
        raise ValueError("Phương thức thanh toán không hợp lệ.")
    lines = payload.get("items", [])
    if not isinstance(lines, list) or not 1<=len(lines)<=100:
        raise ValueError("Giỏ hàng không hợp lệ.")
    from app.services import promotion_service
    promos = promotion_service.active()
    cart = sales_service.Cart()
    for line in lines:
        if not isinstance(line, dict) or not isinstance(line.get("product_id"), str):
            raise ValueError("Sản phẩm không hợp lệ.")
        p = product.get(line.get("product_id"))
        if not p or not p.get("is_active") or not p.get("online_enabled", True):
            raise ValueError("Sản phẩm không còn bán.")
        cart.add(promotion_service.price_product(p, promos), line.get("quantity"))
    try:
        return sales_service.checkout(cart, {"name": name, "phone": phone}, channel="online",
            checkout_key=key, customer_id=account["_id"], status="pending", shipping_address=address,
            payment_method=method, payment_demo=(method=="bank_transfer"), payment_status="unpaid", shipping_fee=shipping["fee"],
            address_detail=address_detail, shipping_method=shipping["id"], shipping_eta=shipping["eta"],
            history=[{"status": "pending", "at": datetime.now(), "message": "Khách hàng đặt đơn"}],
            tracking_code="", carrier=shipping["name"], note=str(payload.get("note", ""))[:500])
    except DuplicateKeyError:
        existing = get_db().orders.find_one({"checkout_key": key})
        if existing:
            return existing["order_code"]
        raise


def update_order(order_id, target, paid=False, carrier="", tracking="", note=""):
    db = get_db()
    order = db.orders.find_one({"_id": ObjectId(order_id), "channel": "online"})
    if not order:
        raise ValueError("Không tìm thấy đơn online.")
    current = order["status"]
    allowed = {"pending": ["pending", "confirmed"], "confirmed": ["confirmed", "shipping"], "shipping": ["shipping", "completed"]}
    if target not in allowed.get(current, []):
        raise ValueError("Không thể chuyển trạng thái này.")
    payment = "paid" if paid or order.get("payment_status")=="paid" else "unpaid"
    if target in ("shipping", "completed") and order["payment_method"]=="bank_transfer" and payment!="paid":
        raise ValueError("Cần đối soát chuyển khoản trước khi giao hàng.")
    if target == "completed" and payment != "paid":
        raise ValueError("Xác nhận đã thu tiền trước khi hoàn tất.")
    if target == "shipping" and (not carrier.strip() or not tracking.strip()):
        raise ValueError("Nhập đơn vị vận chuyển và mã vận đơn.")
    changes = {"status": target, "payment_status": payment, "carrier": carrier.strip(), "tracking_code": tracking.strip(), "updated_at": datetime.now(), "admin_note": str(note)[:2000]}
    if target != current:
        stamp = {"confirmed": "confirmed_at", "shipping": "shipped_at", "completed": "delivered_at"}.get(target)
        if stamp:
            changes[stamp] = datetime.now()
    if target == "completed":
        changes["customer_counted"] = True
    result = db.orders.find_one_and_update({"_id": order["_id"], "status": current, "updated_at": order.get("updated_at"), "payment_status": order.get("payment_status")}, {"$set": changes, "$push": {"history": {"status": target, "at": datetime.now(), "message": "Cửa hàng cập nhật đơn", "payment_status": payment}}}, return_document=ReturnDocument.AFTER)
    if not result:
        raise ValueError("Đơn vừa thay đổi. Hãy tải lại.")
    if target == "completed":
        customer.upsert_on_checkout(order["customer"]["name"], order["customer"]["phone"], order["total"])
    return result

def cancel_online(order_id):
    db = get_db()
    order = db.orders.find_one_and_update({"_id": ObjectId(order_id), "channel": "online", "status": {"$in": ["pending", "confirmed"]}}, {"$set": {"status": "cancelled", "cancelled_at": datetime.now()}, "$push": {"history": {"status": "cancelled", "at": datetime.now(), "message": "Đơn đã được hủy"}}}, return_document=ReturnDocument.AFTER)
    if not order:
        raise ValueError("Chỉ hủy được đơn online chưa giao và chưa hủy.")
    for item in order["items"]:
        product.increase_stock(item["product_id"], item["quantity"])
    if order.get("payment_status") == "paid":
        db.orders.update_one({"_id": order["_id"]}, {"$set": {"payment_status": "refund_pending"}})
    return order
