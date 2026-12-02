"""Fake Swiggy data for MockSwiggyClient, written in Swiggy's raw format (rupees, camelCase).

Fictional restaurants around Koramangala, Bengaluru. Deliberately includes the awkward cases
real Swiggy has: a closed restaurant, out-of-stock dishes, a dish whose veg flag is missing
(unknown), and allergens mentioned only in free-text descriptions (Swiggy has no allergen,
Jain or halal fields).

Keys starting with "mock" are mock-only settings that real Swiggy does not send.
"""

from typing import Any

ADDRESSES: list[dict[str, Any]] = [
    {
        "id": "addr_home",
        "addressLine": "12, 5th Cross, Koramangala, Bengaluru",
        "addressCategory": "Home",
        "phoneNumber": "0000000000",
    },
    {
        "id": "addr_work",
        "addressLine": "3rd Floor, 80 Feet Road, Indiranagar, Bengaluru",
        "addressCategory": "Work",
        "phoneNumber": "0000000000",
    },
]
DEFAULT_ADDRESS_ID = "addr_home"

RESTAURANTS: list[dict[str, Any]] = [
    {
        "id": "r_biryani",
        "name": "Biryani Point",
        "cuisines": ["Biryani", "Mughlai"],
        "avgRating": 4.3,
        "areaName": "Koramangala",
        "distanceKm": 2.1,
        "deliveryTimeMinutes": 35,
        "veg": False,
        "availabilityStatus": "OPEN",
        "mockDeliveryFee": 40,
        "categories": [
            {
                "title": "Biryani",
                "items": [
                    {
                        "id": "bp_chicken_biryani",
                        "name": "Chicken dum biryani",
                        "price": 300,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Serves 1. Basmati, chicken",
                    },
                    {
                        "id": "bp_mutton_biryani",
                        "name": "Mutton biryani",
                        "price": 420,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Serves 1",
                    },
                    {
                        "id": "bp_egg_biryani",
                        "name": "Egg biryani",
                        "price": 260,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Serves 1. Two boiled eggs",
                    },
                    {
                        "id": "bp_veg_biryani",
                        "name": "Veg biryani",
                        "price": 240,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Serves 1. Mixed vegetables",
                    },
                    {
                        "id": "bp_paneer_biryani",
                        "name": "Paneer biryani",
                        "price": 280,
                        "isVeg": True,
                        "inStock": 0,
                        "description": "Serves 1. Contains milk",
                    },
                ],
            },
            {
                "title": "Sides",
                "items": [
                    {
                        "id": "bp_raita",
                        "name": "Raita",
                        "price": 60,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Curd with onion. Contains milk",
                    },
                    {
                        "id": "bp_salan",
                        "name": "Mirchi ka salan",
                        "price": 80,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Chilli curry. Contains peanuts and sesame",
                    },
                    {
                        "id": "bp_chicken_65",
                        "name": "Chicken 65",
                        "price": 260,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Spicy fried chicken starter",
                    },
                ],
            },
            {
                "title": "Desserts",
                "items": [
                    {
                        "id": "bp_double_ka_meetha",
                        "name": "Double ka meetha",
                        "price": 120,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Bread pudding. Contains milk, cashew",
                    },
                ],
            },
        ],
    },
    {
        "id": "r_dosa",
        "name": "Dosa Corner",
        "cuisines": ["South Indian"],
        "avgRating": 4.5,
        "areaName": "Koramangala",
        "distanceKm": 1.4,
        "deliveryTimeMinutes": 28,
        "veg": True,
        "availabilityStatus": "OPEN",
        "mockDeliveryFee": 30,
        "categories": [
            {
                "title": "Dosa",
                "items": [
                    {
                        "id": "dc_plain_dosa",
                        "name": "Plain dosa",
                        "price": 90,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Crisp rice crepe. No onion, no garlic",
                    },
                    {
                        "id": "dc_masala_dosa",
                        "name": "Masala dosa",
                        "price": 120,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "With potato and onion masala",
                    },
                    {
                        "id": "dc_ghee_roast",
                        "name": "Ghee roast dosa",
                        "price": 140,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Roasted in ghee. Contains milk",
                    },
                ],
            },
            {
                "title": "Idli & Vada",
                "items": [
                    {
                        "id": "dc_idli",
                        "name": "Idli sambar (2 pcs)",
                        "price": 80,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Steamed rice cakes with sambar",
                    },
                    {
                        "id": "dc_vada",
                        "name": "Medu vada (2 pcs)",
                        "price": 70,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Fried lentil doughnuts",
                    },
                ],
            },
            {
                "title": "Rice & Sweets",
                "items": [
                    {
                        "id": "dc_curd_rice",
                        "name": "Curd rice",
                        "price": 110,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains milk",
                    },
                    {
                        "id": "dc_rava_kesari",
                        "name": "Rava kesari",
                        "price": 90,
                        "isVeg": True,
                        "inStock": 0,
                        "description": "Semolina sweet. Contains cashew, ghee",
                    },
                    {
                        "id": "dc_filter_coffee",
                        "name": "Filter coffee",
                        "price": 50,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains milk",
                    },
                ],
            },
        ],
    },
    {
        "id": "r_punjabi",
        "name": "Punjabi Tadka",
        "cuisines": ["North Indian", "Punjabi"],
        "avgRating": 4.1,
        "areaName": "HSR Layout",
        "distanceKm": 3.2,
        "deliveryTimeMinutes": 40,
        "veg": False,
        "availabilityStatus": "OPEN",
        "mockDeliveryFee": 45,
        "categories": [
            {
                "title": "Curries",
                "items": [
                    {
                        "id": "pt_paneer_butter",
                        "name": "Paneer butter masala",
                        "price": 280,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Cream and cashew gravy",
                    },
                    {
                        "id": "pt_dal_tadka",
                        "name": "Dal tadka",
                        "price": 180,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Yellow dal, garlic tempering",
                    },
                    {
                        "id": "pt_jain_dal",
                        "name": "Jain dal",
                        "price": 190,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Jain: no onion, no garlic, no root vegetables",
                    },
                    {
                        "id": "pt_butter_chicken",
                        "name": "Butter chicken",
                        "price": 340,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Contains milk, cashew",
                    },
                ],
            },
            {
                "title": "Breads & Rice",
                "items": [
                    {
                        "id": "pt_roti",
                        "name": "Tandoori roti",
                        "price": 25,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Whole wheat",
                    },
                    {
                        "id": "pt_naan",
                        "name": "Butter naan",
                        "price": 50,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains milk, gluten",
                    },
                    {
                        "id": "pt_jeera_rice",
                        "name": "Jeera rice",
                        "price": 150,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Basmati with cumin",
                    },
                ],
            },
        ],
    },
    {
        "id": "r_momo",
        "name": "Momo Station",
        "cuisines": ["Tibetan", "Chinese"],
        "avgRating": 4.2,
        "areaName": "Koramangala",
        "distanceKm": 1.8,
        "deliveryTimeMinutes": 30,
        "veg": False,
        "availabilityStatus": "OPEN",
        "mockDeliveryFee": 35,
        "categories": [
            {
                "title": "Momos",
                "items": [
                    {
                        "id": "ms_veg_momo",
                        "name": "Veg steamed momos (8 pcs)",
                        "price": 140,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Cabbage, carrot, onion",
                    },
                    {
                        "id": "ms_paneer_momo",
                        "name": "Paneer momos (8 pcs)",
                        "price": 160,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains milk",
                    },
                    {
                        "id": "ms_chicken_momo",
                        "name": "Chicken steamed momos (8 pcs)",
                        "price": 170,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Minced chicken",
                    },
                    {
                        "id": "ms_chicken_fried_momo",
                        "name": "Chicken fried momos (8 pcs)",
                        "price": 190,
                        "isVeg": False,
                        "inStock": 1,
                        "description": "Deep fried",
                    },
                ],
            },
            {
                "title": "Noodles",
                "items": [
                    # No isVeg on purpose: Swiggy sometimes omits it. Must be treated as UNKNOWN.
                    {
                        "id": "ms_schezwan_noodles",
                        "name": "Schezwan noodles",
                        "price": 180,
                        "inStock": 1,
                        "description": "Spicy. Contains soy, gluten",
                    },
                ],
            },
        ],
    },
    {
        "id": "r_chaat",
        "name": "Mumbai Chaat House",
        "cuisines": ["Street Food", "Chaat"],
        "avgRating": 4.4,
        "areaName": "Koramangala",
        "distanceKm": 2.6,
        "deliveryTimeMinutes": 25,
        "veg": True,
        "availabilityStatus": "OPEN",
        "mockDeliveryFee": 30,
        "categories": [
            {
                "title": "Pav",
                "items": [
                    {
                        "id": "mc_pav_bhaji",
                        "name": "Pav bhaji",
                        "price": 150,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "With butter. Contains milk",
                    },
                    {
                        "id": "mc_jain_pav_bhaji",
                        "name": "Jain pav bhaji",
                        "price": 160,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Jain: no onion, no garlic, no potato",
                    },
                    {
                        "id": "mc_vada_pav",
                        "name": "Vada pav",
                        "price": 50,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Potato fritter in a bun",
                    },
                ],
            },
            {
                "title": "Chaat",
                "items": [
                    {
                        "id": "mc_sev_puri",
                        "name": "Sev puri",
                        "price": 90,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains peanuts",
                    },
                    {
                        "id": "mc_pani_puri",
                        "name": "Pani puri",
                        "price": 70,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Spicy mint water",
                    },
                ],
            },
        ],
    },
    {
        "id": "r_pizza",
        "name": "Pizza Hub",
        "cuisines": ["Pizza", "Italian"],
        "avgRating": 3.9,
        "areaName": "Koramangala",
        "distanceKm": 1.2,
        "deliveryTimeMinutes": 30,
        "veg": False,
        "availabilityStatus": "CLOSED",
        "nextOpenTime": "11:00 AM",
        "mockDeliveryFee": 30,
        "categories": [
            {
                "title": "Pizza",
                "items": [
                    {
                        "id": "ph_margherita",
                        "name": "Margherita pizza",
                        "price": 250,
                        "isVeg": True,
                        "inStock": 1,
                        "description": "Contains milk, gluten",
                    },
                ],
            },
        ],
    },
]

# Mock coupon rules. Real Swiggy decides these server-side; fetch_food_coupons only returns
# COD-valid coupons, so all of these are COD-valid.
COUPONS: dict[str, dict[str, Any]] = {
    "PARTY100": {
        "title": "₹100 off",
        "description": "On orders above ₹500",
        "mockMinOrder": 500,
        "mockDiscount": 100,
    },
    "SAVE50": {
        "title": "₹50 off",
        "description": "On orders above ₹299",
        "mockMinOrder": 299,
        "mockDiscount": 50,
    },
}
