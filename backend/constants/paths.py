# Paths to various files used by backend

import os
from backend.config import get_settings


settings = get_settings()
BACKEND_ROOT = settings.backend_root

# Path to data folder (used with GBIF imports)
DATA_OUT_PATH = os.path.join(BACKEND_ROOT, 'data')
# Make sure directory exists on startup
os.makedirs(DATA_OUT_PATH, exist_ok=True)


# Make paths to various shapefiles for map layers
SHAPEFILE_DIR = os.path.join(BACKEND_ROOT, 'static', 'shapefiles')

SHAPEFILE_PATHS = {
    'texas':    os.path.join(SHAPEFILE_DIR, 'tx.geojson'),
    'parks':    os.path.join(SHAPEFILE_DIR, 'LWRCRP.gdb'),
    'counties': os.path.join(SHAPEFILE_DIR, 'tx_counties.geojson'),
    # 'eco_l3':   os.path.join(SHAPEFILE_DIR, 'tx_eco_l3.shp'), # These are currently only online (mapbox)
    # 'eco_l4':   os.path.join(SHAPEFILE_DIR, 'tx_eco_l4.shp'), # These are currently only online (mapbox)
}
