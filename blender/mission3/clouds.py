"""M3-CLOUDS: hulls of the storm clouds, the storm bank and the cloud sea (no image files, no cards).

Run: blender/run.sh blender/build_assets.py -- mission3/clouds

Every file is only the closed hull of a small volume. storm_cloud.gdshader marches the cloud inside it, so nothing has
an edge, and the camera can fly through. game/src/systems/StormSky.gd puts the shaders on, sets the bounds, lets the
pieces drift and makes the far storm (towers, anvil, horizon) as a panorama in the sky.

  cloud_01 .. cloud_05   puffs and heaps, 30 to 130 m
  cloud_06 .. cloud_08   thin veils for the gaps between the platforms, 60 to 160 m
  cloud_wall             storm bank 1400 m wide, 420 m high, for the distance behind the finale (optional)
  cloud_sea              flat box 14 x 14 km that follows the camera; the shader draws the billows
The marched cloud fills 88 percent of the bounds. Material in the files: `cloud`. Origin in the middle.
"""
from aegis.assets import Asset
from common import EL  # sets the module paths


def _hull(x, y, z):
    """Coarse closed ellipsoid of the given size in metres (80 triangles): few inner edges keep the march cheap."""
    def fn(b):
        v, f = EL.ico(2)
        b.add(v * (x / 2, y / 2, z / 2), f, "envelope", smooth=180)
    return fn


def _box(x, y, z):
    def fn(b):
        v = [(i * x / 2, j * y / 2, k * z / 2) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        b.add(v, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]], "envelope", smooth=0)
    return fn


SIZES = {
    "cloud_01": (30, 22, 15), "cloud_02": (48, 34, 24), "cloud_03": (80, 50, 36), "cloud_04": (130, 78, 52),
    "cloud_05": (52, 46, 66), "cloud_06": (60, 26, 9), "cloud_07": (110, 54, 15), "cloud_08": (160, 84, 22),
    "cloud_wall": (1400, 520, 420),
}
ASSETS = {n: Asset(build=_hull(*s), material="cloud", ao=.0) for n, s in SIZES.items()}
ASSETS["cloud_sea"] = Asset(build=_box(14000, 14000, 160), material="cloud", ao=.0)
