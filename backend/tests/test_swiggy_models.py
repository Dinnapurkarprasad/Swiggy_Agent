"""Swiggy payload models parse real-shaped payloads (shapes from the Food MCP reference docs)."""

import pytest
from pydantic import ValidationError

from app.swiggy.models import (
    AddressBook,
    Cart,
    CartItemInput,
    Coupon,
    MenuItem,
    MenuSearch,
    PlacedOrder,
    RestaurantMenu,
    RestaurantSearch,
)


@pytest.mark.parametrize(
    ("rupees", "paise"),
    [(640, 64000), (640.5, 64050), ("640.50", 64050), ("₹1,240", 124000), (0, 0)],
)
def test_money_becomes_integer_paise(rupees: object, paise: int) -> None:
    item = MenuItem.model_validate({"id": "m1", "name": "Dosa", "price": rupees})
    assert item.price_paise == paise


def test_addresses_drop_phone_number_and_read_default() -> None:
    book = AddressBook.model_validate(
        {
            "addresses": [
                {
                    "id": "addr_1",
                    "addressLine": "12 MG Road",
                    "phoneNumber": "9999999999",
                    "addressCategory": "Home",
                }
            ],
            "pagination": {
                "page": 1,
                "pageSize": 10,
                "total": 1,
                "totalPages": 1,
                "hasMore": False,
            },
            "resolution": {
                "defaultAddressId": "addr_1",
                "resolutionSource": "ranked_saved_address",
                "needsUserClarification": False,
                "candidateAddressIds": ["addr_1"],
            },
        }
    )
    assert book.addresses[0].address_line == "12 MG Road"
    assert book.resolution.default_address_id == "addr_1"
    assert "phone" not in book.addresses[0].model_dump_json().lower()


def test_restaurant_is_open_only_when_marked_open() -> None:
    search = RestaurantSearch.model_validate(
        {
            "restaurants": [
                {
                    "id": "r1",
                    "name": "A",
                    "cuisines": ["Biryani"],
                    "availabilityStatus": "OPEN",
                    "deliveryTimeMinutes": 32,
                    "distanceKm": 2.4,
                },
                {"id": "r2", "name": "B", "cuisines": [], "availabilityStatus": "CLOSED"},
                {"id": "r3", "name": "C", "cuisines": []},
            ],
            "dishes": [],
            "query": "biryani",
        }
    )
    assert [r.is_open for r in search.restaurants] == [True, False, False]
    assert search.restaurants[0].delivery_time_minutes == 32


def test_menu_flattens_subcategories_and_tags_items() -> None:
    menu = RestaurantMenu.model_validate(
        {
            "restaurant": {"id": "r1", "name": "Dosa Corner", "isOpen": True, "deliveryTime": 30},
            "categories": [
                {
                    "title": "Dosa",
                    "items": [
                        {"id": "m1", "name": "Plain dosa", "price": 90, "inStock": 1, "isVeg": True}
                    ],
                },
                {
                    "title": "Mains",
                    "subcategories": [
                        {
                            "title": "Rice",
                            "items": [
                                {"id": "m2", "name": "Curd rice", "price": 120, "inStock": 0}
                            ],
                        },
                    ],
                },
            ],
            "totalCategories": 2,
            "page": 1,
            "pageSize": 8,
            "hasMore": False,
        }
    )
    items = menu.items
    assert [i.id for i in items] == ["m1", "m2"]
    assert items[0].category == "Dosa"
    assert items[0].restaurant_id == "r1"
    assert items[0].in_stock is True
    assert items[1].in_stock is False
    assert items[1].is_veg is None  # not stated = unknown, not "veg"


def test_search_menu_reads_menu_item_id() -> None:
    result = MenuSearch.model_validate(
        {
            "items": [
                {
                    "menu_item_id": "m9",
                    "name": "Paneer tikka",
                    "price": 260,
                    "isVeg": True,
                    "inStock": 1,
                    "restaurant_id": "r5",
                    "restaurant_name": "Tandoor",
                }
            ],
            "query": "paneer",
            "totalItems": 1,
            "hasMore": False,
        }
    )
    assert result.items[0].id == "m9"
    assert result.items[0].restaurant_id == "r5"


def test_cart_pricing_and_unapplied_coupon() -> None:
    cart = Cart.model_validate(
        {
            "cart_id": "c1",
            "restaurant": {"id": "r1", "name": "Dosa Corner"},
            "items": [
                {
                    "menu_item_id": "m1",
                    "name": "Plain dosa",
                    "quantity": 3,
                    "is_veg": "true",
                    "subtotal": 270,
                    "total": 270,
                    "final_price": 90,
                }
            ],
            "pricing": {
                "item_total": 270,
                "delivery_charge": 40,
                "taxes_and_charges": 18.5,
                "to_pay": 328.5,
            },
            # Auto-suggested, not applied: discount 0.
            "offers": {"coupon_applied": "PARTY100", "coupon_discount": 0},
        }
    )
    assert cart.pricing.to_pay_paise == 32850
    assert cart.items[0].total_paise == 27000
    assert cart.items[0].is_veg is True
    assert cart.coupon_is_applied is False


def test_apply_coupon_response_uses_other_field_names() -> None:
    cart = Cart.model_validate(
        {
            "cart_id": "c1",
            "pricing": {
                "item_total": 900,
                "delivery_fee": 40,
                "packaging_fee": 20,
                "taxes": 45,
                "coupon_discount": 100,
                "to_pay": 905,
            },
            "offers": {"coupon_applied": "PARTY100", "coupon_discount": 100},
        }
    )
    assert cart.pricing.delivery_paise == 4000
    assert cart.pricing.taxes_paise == 4500
    assert cart.coupon_is_applied is True


def test_coupon_code_comes_from_id() -> None:
    coupon = Coupon.model_validate({"id": "PARTY100", "applicable": True, "title": "₹100 off"})
    assert coupon.code == "PARTY100"


def test_cod_order_placed() -> None:
    order = PlacedOrder.model_validate(
        {
            "orderId": "o1",
            "status": "CONFIRMED",
            "normalizedStatus": "success",
            "items": [],
            "restaurantName": "Dosa Corner",
            "restaurantAddress": None,
            "totalAmount": "640",
            "estimatedDelivery": "32 mins",
            "deliveryAddress": "12 MG Road",
        }
    )
    assert order.order_id == "o1"
    assert order.total_paise == 64000


def test_cart_item_input_rejects_zero_quantity() -> None:
    with pytest.raises(ValidationError):
        CartItemInput(menu_item_id="m1", quantity=0)
