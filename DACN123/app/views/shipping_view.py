"""Fulfillment queue: only confirmed orders and subsequent shipping states."""
from app.views.online_order_view import OnlineOrderView


class ShippingView(OnlineOrderView):
    workflow = "shipping"
