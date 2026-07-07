from math import radians, cos, sin, asin, sqrt


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points in kilometers."""
    lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    earth_radius_km = 6371
    return earth_radius_km * c


def is_within_geo_fence(
    current_lat: float,
    current_lng: float,
    target_lat: float,
    target_lng: float,
    radius_meters: float = 100,
) -> bool:
    distance_km = haversine_distance_km(current_lat, current_lng, target_lat, target_lng)
    return (distance_km * 1000) <= radius_meters