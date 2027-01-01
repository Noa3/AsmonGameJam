"""Guns of the enemy army: siege cannon (ENM-CANNON, siegegun.py) and catwalk turret (ENM-TURRET, vulture.py).

Both aim towards -Y at rest, in the pose of the bind. Bones pitch and recoil point along the barrel (bone Y), so recoil = a move
along bone -Y.

siege_cannon    meshes  body, tyre_l (left wheel), gun, maw (eyes, throat, muzzle, fire door: light this one as the warning)
                hidden until broken  tyre_l_broken, gun_broken, maw_broken (gun and maw break together)
                bones   root > wheel_L, wheel_R (roll about bone Y)
                        root > turret (about Z) > handwheel, rag_1 > rag_2
                        turret > pitch (about X) > recoil (back 0.55 m) > breech_door, lever, socket_muzzle, socket_smoke, socket_breech
                free of collisions (muzzle up = plus, any recoil)  yaw 0 to 30: -12 to +18 degrees, +20 up to 0.50 m of recoil;
                yaw 45: -10 to +15; 60: -5 to +5; 75 to 105, across the wheels: 0 only; towards the trail as in front
catwalk_turret  meshes  body, hood, gun_r, eye (slit, lens, beak: light this one as the warning)
                hidden until broken  hood_broken, gun_r_broken
                bones   root > turret (about Z) > pinion (the other way round, 5 times as fast)
                        turret > pitch (about X, -50 to +45 degrees; above +35 turn tail_chain back by the pitch, so that it hangs) > recoil_L/_R (back 0.16 m) > socket_muzzle_L/_R
                        pitch > head (looks around by 20 degrees) > socket_eye; drum (about bone Y, 30 degrees per shot);
                        wing_L/_R (spread by up to 40 degrees about the barrel axis); tail_chain; socket_smoke
Each has a <name>_lod1 file: one mesh on the same bones.
"""
import siegegun as S
import vulture as T
from aegis.assets import Asset
from gunkit import delivered

SOFT = {"cloth": ["rag_1", "rag_2"]}                       # blended weights are allowed


def _all():
    return ASSETS


ASSETS = {
    "siege_cannon": Asset(parts=S.PARTS, bones=S.BONES, budget=9600, size=(None, None, 4.0), tol=.1, ao=.5, soft=SOFT, custom=delivered(_all)),
    "siege_cannon_lod1": Asset(parts={"cannon_far": S.far}, bones=S.BONES, budget=1900, size=(None, None, 4.0), tol=.1, ao=.5, soft=SOFT, custom=delivered(_all)),
    "catwalk_turret": Asset(parts=T.PARTS, bones=T.BONES, budget=7200, size=(None, None, 2.0), tol=.1, ao=.25, custom=delivered(_all)),
    "catwalk_turret_lod1": Asset(parts={"turret_far": T.far}, bones=T.BONES, budget=1400, size=(None, None, 2.0), tol=.1, ao=.25, custom=delivered(_all)),
}
