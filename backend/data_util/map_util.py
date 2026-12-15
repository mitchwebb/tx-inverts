
from backend.constants.map import WEB_MERCATOR_TILE_SIZE


def get_meters_per_pixel(zoom: int) -> float:
    """Derive meters_per_pixel value from our WEB_MERCATOR_TILE_SIZE constant given a zoom level"""
    return WEB_MERCATOR_TILE_SIZE / (2 ** zoom)
