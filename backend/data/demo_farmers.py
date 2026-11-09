DEMO_FARMERS = [
    {
        "phone_number": "+919876543210",
        "name": "Ram Prasad",
        "district": "Hardoi",
        "crop": "wheat",
        "growth_stage": "tillering",
        "farm_size_acres": 5.0,
        "latitude": 27.39,
        "longitude": 80.13,
    },
    {
        "phone_number": "+919876543211",
        "name": "Suresh Kumar",
        "district": "Sitapur",
        "crop": "wheat",
        "growth_stage": "flowering",
        "farm_size_acres": 8.0,
        "latitude": 27.57,
        "longitude": 80.68,
    },
    {
        "phone_number": "+919876543212",
        "name": "Mahesh Yadav",
        "district": "Barabanki",
        "crop": "wheat",
        "growth_stage": "jointing",
        "farm_size_acres": 3.5,
        "latitude": 26.94,
        "longitude": 81.19,
    },
]


def load_demo_farmers():
    from backend.services.storage_service import upsert_farmer
    for farmer in DEMO_FARMERS:
        upsert_farmer(
            phone_number=farmer["phone_number"],
            name=farmer["name"],
            district=farmer["district"],
            crop=farmer["crop"],
            growth_stage=farmer["growth_stage"],
            farm_size_acres=farmer.get("farm_size_acres", 0),
            latitude=farmer.get("latitude", 0),
            longitude=farmer.get("longitude", 0),
        )
    print(f"[Demo] Loaded {len(DEMO_FARMERS)} demo farmers into database.")


if __name__ == "__main__":
    load_demo_farmers()
