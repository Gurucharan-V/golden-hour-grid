from typing import Any
from geoalchemy2.elements import WKBElement
from geoalchemy2.shape import to_shape
from shapely.geometry import mapping


def wkb_to_geojson(value: Any) -> Any:
    """Convert a GeoAlchemy2 WKBElement to a GeoJSON dict if needed."""
    if isinstance(value, WKBElement):
        return mapping(to_shape(value))
    return value
