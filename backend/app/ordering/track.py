"""Order tracking: one polling round over the placed orders.

The track_orders node calls poll_orders() once per graph step and loops back to itself,
sleeping between rounds. Swiggy asks for track_* polling no faster than every 10 seconds
(docs: /docs/operate/rate-limits), so MIN_POLL_INTERVAL_S is the default.
"""

from app.ordering.schema import TrackingUpdate
from app.swiggy.client import SwiggyClient, SwiggyToolError

MIN_POLL_INTERVAL_S = 10.0


async def poll_orders(
    swiggy: SwiggyClient, order_ids: list[str], previous: dict[str, TrackingUpdate]
) -> dict[str, TrackingUpdate]:
    """Latest status per order. Finished orders aren't polled again; a failed poll keeps the
    last known status."""
    latest = dict(previous)
    for order_id in order_ids:
        if order_id in latest and latest[order_id].finished:
            continue
        try:
            updates = await swiggy.track_food_order(order_id)
        except SwiggyToolError:
            continue
        for u in updates:
            if u.order_id == order_id:
                latest[order_id] = TrackingUpdate(
                    order_id=u.order_id,
                    status=u.order_status,
                    title=u.title,
                    subtitle=u.subtitle,
                    eta_text=u.eta_text,
                )
    return latest
