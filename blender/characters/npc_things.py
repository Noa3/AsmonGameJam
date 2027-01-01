"""npckit: aprons, tools, things in the hand and brass parts of the body."""
from npc_base import *
from npc_hair import *
from npc_pose import *
from npc_wear import *
from kite_jacket import Cloth


def waistcoat(f, col, ease=.18, off=.011, hem=1.0, lining=None, rows=1, btn=BRASS, neck=.060, rim=None):
    """Sleeveless buttoned waistcoat with a V neck."""
    w = Shell(f, ease, off, hem, [(hem, .0), (1.25, .0), (1.33, .026), (1.40, .047), (1.48, neck)], crease=.7)
    f.add("wear", w.body(col=col, lining=lining or mix(col, "#000000", .35), resp=.35), w.rim(.0045, rim or mix(col, "#000000", .25)))
    f.add("gear", buttons(f, w.cloth, [(x, z) for x in ((0.,) if rows == 1 else (.040, -.040)) for z in np.linspace(hem + .05, 1.235, 4)], .0068, btn))
    return w


def rolled(f, sh, col, glove="#4a3024", kind="fingerless", fore=1.):
    """Shirt sleeves rolled above the elbow, bare forearms, working gloves."""
    f.add("wear", sh.sleeve("shirt", col, end=.47), cuff(f, "roll", col))
    f.add("body", forearm(f, k=fore), hands(f, kind, glove))


def brass_ring(c, o, n, r, t=2.4, glass=None, seg=22):
    """Lens in a brass ring (millimetres), glass: colour or None for an open view."""
    n = unit(A(*n))
    u = unit(np.cross(n, A(0, 0, 1.)))
    w = np.cross(n, u)
    a = np.linspace(0, 2 * np.pi, seg + 1)
    c.rod(A(*o) + np.cos(a)[:, None] * u * r + np.sin(a)[:, None] * w * r, t, "toon_metal", BRASS, 6, ink=.35)
    if glass:
        c.solid([(r, -.8), (r * .7, .8), (0, 1.4)], o, n, "toon_metal", [mix(glass, "#000000", .3), glass, mix(glass, "#ffffff", .4)], 18, ink=0)


def side_hand(p, side, spot, hint, fingers, thumb, curl="relax", **kw):
    """Hand on a place of the own body; x values are given for the left side."""
    m = A(1 if side == "Left" else -1, 1, 1)
    bone, q = spot
    return p.arm(side, p.spot(bone, A(*q) * m), A(*hint) * m, A(*fingers) * m, A(*thumb) * m, curl, **kw)


def relaxed_arm(p, side, out=.29, curl="relax", z=.815, f=.05):
    """Arm hanging beside the body, palm to the thigh."""
    m = A(1 if side == "Left" else -1, 1, 1)
    p.arm(side, p.spot("Hips", A(out, f, z) * m), A(.5, 0, -1) * m, A(.06, -1, .12) * m, A(-.28, .05, 1) * m, curl)


def ribbed_hem(f, sh, col, z=None, width=.040):
    """Waistband of an open jacket."""
    z = z or float(sh.zs[0]) + .018
    a0 = np.degrees(np.arctan2(sh.v[0][0], -sh.v[0][1])) + 2
    a = np.radians(np.linspace(a0, 360 - a0, 15))
    return strap(f, sh.cloth, np.stack([.2 * np.sin(a), -.2 * np.cos(a), 0 * a + z], 1), width, col, n=30, thick=.005, mat="toon_softleather", resp=.3)


def apron(f, C, col, z1=.52, trim=LEATHER_LT, w=58, mat="toon_drape", plate=False, rag=None):
    """Leather apron: bib with straps crossing on the back, skirt with long folds, pockets, stitched border.

    plate: riveted brass plate on the bib. rag: colour of a cloth hanging from the belt.
    """
    dk = mix(col, "#000000", .22)
    sk = skirt(f, 1.07, z1, -w, w, .035, .022, col=col, lining=mix(col, "#000000", .35), mat="toon_drape", cols=15, rows=8, sym=False, soft=False, wave=.007, nw=2.6, hem=[(-w, .07), (-w * .5, 0), (w * .5, 0), (w, .07)], trim=trim, resp=.55)
    f.add("wear", sk)
    f.add("wear", patch(f, C, [(-.086, 1.330), (-.100, 1.22), (-.135, 1.07)], [(.086, 1.330), (.100, 1.22), (.135, 1.07)], 9, 9, lift=.003, thick=.004, col=col, mat=mat, resp=.2, trim=trim))
    S_ = Cloth([sk[0]])
    for x0, x1 in ((-.118, -.028), (.028, .118)):         # pockets on the skirt, with flap and stud
        f.add("wear", patch(f, S_, [(x0, .935), (x0 - .004, .800)], [(x1, .935), (x1 + .004, .800)], 5, 5, lift=.002, thick=.005, col=dk, mat=mat, resp=.1, trim=trim))
        f.add("wear", patch(f, S_, [(x0 - .004, .948), (x0 - .002, .905)], [(x1 + .004, .948), (x1 + .002, .905)], 3, 5, lift=.008, thick=.004, col=col, mat=mat, resp=.1))
        f.add("gear", buttons(f, S_, [((x0 + x1) / 2, .916)], .0070, lift=.013))
    if plate:
        f.add("gear", patch(f, C, [(-.060, 1.300), (-.070, 1.215), (-.045, 1.165)], [(.060, 1.300), (.070, 1.215), (.045, 1.165)], 7, 7, lift=.008, thick=.004, col=BRASS_DK, mat="toon_metal", resp=1, swell=.004))
        f.add("gear", buttons(f, C, [(.050, 1.290), (.060, 1.222), (.038, 1.176)], .0055, IRON, lift=.013, sym=True))
    else:
        f.add("wear", patch(f, C, [(-.055, 1.245), (-.055, 1.165)], [(.030, 1.245), (.030, 1.165)], 4, 5, lift=.008, thick=.003, col=dk, mat=mat, resp=.1, trim=trim))
        for x in (.020, .005):                           # pencil and rule in the pocket
            h, n = C.hit(A(x, -1, 1.25), A(0, 1, 0))
            v, q = tube(np.array([h + n * .013 - A(0, 0, .03), h + n * .013 + A(.002, 0, .032 + x)]), .0038, 6, (1, 0, 0))
            f.add("gear", orient(piece(v, q, "toon_metal" if x < .01 else "toon_softleather", BRASS if x < .01 else "#c98a2e", C.weights(h), ink=.5, resp=.8)))
    f.add("wear", strap(f, C, [(.074, -.13, 1.315), (.092, -.07, 1.42), (.086, .03, 1.45), (.045, .12, 1.34), (-.02, .13, 1.22), (-.08, .13, 1.10)], .020, dk, lift=.004, sym=True, n=18))
    f.add("gear", buttons(f, C, [(.074, 1.312)], .0085, lift=.008, sym=True))
    if rag:
        a = np.radians(np.linspace(24, 46, 5))
        rows = [np.stack([(.200 + .012 * np.sin(k * 9 + i) + .018 * i) * np.sin(a), -(.168 + .012 * np.sin(k * 7 + i) + .016 * i) * np.cos(a) - .012, 1.055 - .052 * i - .02 * np.cos(a * 9)], 1) for i, k in enumerate(np.linspace(0, 1, 6))]
        v = np.concatenate(rows)
        n = unit(v * A(1, 1, 0))
        vv = np.concatenate([v + n * .006, v])
        g = grid_faces(5, 6)
        rim = list(range(5)) + [j * 5 + 4 for j in range(1, 6)] + [25 + i for i in range(3, -1, -1)] + [j * 5 for j in range(4, 0, -1)]
        W = f.rig.one("Hips") * .6 + f.rig.one("LeftUpperLeg") * .4
        f.add("wear", orient(piece(vv, g + [tuple(i + 30 for i in q[::-1]) for q in g] + [(rim[i], rim[i] + 30, rim[(i + 1) % len(rim)] + 30, rim[(i + 1) % len(rim)]) for i in range(len(rim))], "toon_drape", rag, W, ink=.9, resp=.6,
                                     uv=np.concatenate([hang_uv(v[:, 0], v[:, 2])] * 2))))
    return Cloth([C.src, sk[0]])


def belt_tools(f, C, col, z, side=1):
    """Belt with two pouches, hammer and spanner in loops."""
    b, at = belt(f, C, z, .038, col, a_b=180, lift=.003)
    f.add("gear", b, hang(f, at, 88 * side, (.060, .074, .034), LEATHER_LT if col != LEATHER_LT else LEATHER), hang(f, at, -74 * side, (.050, .062, .030), OXBLOOD))
    for deg, L, head in ((118 * side, .20, "hammer"), (-104 * side, .17, "spanner")):
        o, n, w = at(deg, .010)
        n = unit(n * A(1, 1, 0))
        up, sd = A(0, 0, 1), np.cross(A(0, 0, 1), n)
        q = lambda a, b_, c_=0.: o + up * a + sd * b_ + n * c_
        v, g = tube(np.array([q(.05, 0), q(-L * .5, .004), q(-L, .008)]), [.0070, .0065, .0085], 7, n)
        f.add("gear", orient(piece(v, g, "toon_leather" if head == "hammer" else "toon_metal", "#b07a48" if head == "hammer" else STEEL, w, ink=.6, resp=.8)))
        if head == "hammer":
            v, g = lathe([(0, -.045), (.013, -.045), (.014, -.018), (.010, -.012), (.011, .014), (.004, .046), (0, .046)], 8, frame(q(.058, 0), sd))
        else:
            v, g = lathe([(.008, -.006), (.018, -.006), (.019, 0), (.018, .006), (.008, .006)], 10, frame(q(.060, 0), n))
        f.add("gear", orient(piece(v, g, "toon_metal", IRON if head == "hammer" else STEEL, w, ink=.7, resp=1)))
        v, g = tube(np.array([q(-.012, a * .016, .006 - abs(a) * .008) for a in (-1, -.5, 0, .5, 1)]), .0045, 6, up)
        f.add("gear", orient(piece(v, g, "toon_leather", col, w, ink=.5, resp=.8)))


# ------------------------------------------------------------------ on the body
def dial(f, M, r, W, mesh="gear", hands_=(20, 130), face=IVORY, ticks=12):
    """Clock or gauge in a brass case, M: +Z out of the dial."""
    for prof, mat, c in (([(r, -.006), (r * 1.10, 0), (r * 1.10, .008), (r, .012), (r * .90, .010), (r * .89, .005)], "toon_metal", BRASS), ([(r * .90, .006), (0, .006)], "toon_eye", face)):
        v, q = lathe(prof, 24, M)
        f.add(mesh, piece(v, q, mat, c, W, ink=.7 if mat != "toon_eye" else 0, resp=1 if mat != "toon_eye" else .1, smooth=40))
    for i in range(ticks):
        k = np.radians(i * 360 / ticks)
        L = r * (.20 if i % 3 == 0 else .12)
        v, q = prism([(-r * .025, 0), (r * .025, 0), (r * .03, L), (-r * .03, L)], .0006, M @ frame((np.sin(k) * (r * .82 - L), np.cos(k) * (r * .82 - L), .0064), (0, 0, 1), (np.sin(k), np.cos(k), 0)))
        f.add(mesh, piece(v, q, "toon_eye", "#2b2a30" if i % 3 else OXBLOOD, W, ink=0, resp=.1, ao=1))
    for deg, L in zip(hands_, (.72, .48)):
        k = np.radians(deg)
        v, q = prism([(-r * .05, -r * .15), (r * .05, -r * .15), (r * .02, r * L), (-r * .02, r * L)], .0012, M @ frame((0, 0, .0082), (0, 0, 1), (np.sin(k), np.cos(k), 0)))
        f.add(mesh, piece(v, q, "toon_eye", "#1f1c24", W, ink=0, resp=.1, ao=1))


def chronometer(f, C, at, r=.046):
    """Ship's chronometer on a chain from the collar."""
    h, n = C.hit(A(at[0], -1, at[1]), A(0, 1, 0))
    n = unit(n * A(1, 1, .3))
    W = C.weights(h)
    M = frame(h + n * .012, n)
    dial(f, M, r, W)
    f.add("gear", piece(*lathe([(.006, 0), (.010, .004), (.010, .012), (.006, .016), (0, .016)], 10, frame(h + n * .010 + A(0, 0, r * 1.06), (0, 0, 1))), "toon_metal", BRASS_DK, W, ink=.5, resp=1))
    for s_ in (1, -1):
        P, N_ = lay(C, [(.004 * s_ + at[0], -.15, at[1] + r * 1.25), (.040 * s_, -.13, at[1] + .09), (.068 * s_, -.10, 1.43)], 12, .004)
        v, q = tube(P, .0030 * (1 + .35 * (np.arange(12) % 2)), 5, N_)
        f.add("gear", orient(piece(v, q, "toon_metal", BRASS, np.repeat(C.weights(P), 5, 0), ink=.4, resp=1)))


def telescope_eye(c, side=1):
    """Three-draw brass telescope instead of an eye, on a leather strap."""
    eye_patch(c, side, "#33241f", metal=BRASS_DK)
    F = c.F
    p0 = F.skin(np.array([F.EYE_X]), np.array([0.]))[0] * A(side, 1, 1)
    n = (.16 * side, 1, -.02)
    c.solid([(20, 4), (21.5, 9), (21.5, 20), (18, 22), (18, 23), (19.5, 25), (19.5, 36), (16, 38), (16, 39), (17.5, 41), (17.5, 52), (15, 54), (13.5, 52), (13.2, 47)], p0, n, "toon_metal", [BRASS_DK, BRASS, BRASS, BRASS_DK, BRASS_DK, BRASS, BRASS, BRASS_DK, BRASS_DK,
            BRASS, BRASS, BRASS, BRASS_DK, BRASS_DK], 18, smooth=40)
    c.solid([(13.3, 47.5), (8, 49), (0, 50)], p0, n, "toon_eye", ["#123c44", "#2f8f96", "#a8f0e6"], 18, ink=0, resp=.9)
    c.solid([(5, 0), (5, 5), (0, 6)], p0 + A(side * 22, 14, 0), (side, 0, 0), "toon_metal", STEEL, 8)


def lens_crane(c, side=1, z=72):
    """Magnifier rig: leather band round the head, jointed brass arm, three lenses: one before the eye, two swung up."""
    F = c.F
    az = np.linspace(-180, 180, 37)
    P = c.at(az, z - 34 * sstep(30, 150, np.abs(az)), -5.)
    N = c.normal(P)
    v, f = strip(F.world(P), .011, np.stack([N[:, 0], -N[:, 1], N[:, 2]], 1), 0, .004)
    c.put(orient(piece(v, f, "toon_leather", LEATHER_DK, c.fig.rig.one("Head"), ink=.7, resp=.8, smooth=40)), "gear")
    h = c.at(np.array([58. * side]), np.array([z - 8.]), 2.)[0]
    c.solid([(13, -4), (14, 0), (14, 8), (9, 11), (0, 12)], h, (side, .55, .1), "toon_metal", BRASS, 14)
    e = F.skin(np.array([F.EYE_X]), np.array([0.]))[0] * A(side, 1, 1)
    j = A(74 * side, 104, 26)
    c.rod([h + A(8 * side, 6, 0), A(88 * side, 74, 46), j], 3.2, "toon_metal", BRASS, 7, n=7)
    c.solid([(6, -5), (6, 5), (0, 7)], j, (side, 0, 0), "toon_metal", STEEL, 10)
    o1 = e + A(0, 26, 0)
    c.rod([j, o1 + A(25 * side, 0, 2)], 2.4, "toon_metal", BRASS, 6)
    brass_ring(c, o1, (0, 1, 0), 24, 3.0)
    t = np.radians([118, 130, 142, 154])
    v = np.array([o1 + A(np.cos(q) * 24 * k, 1, np.sin(q) * 24 * k) for k in (.66, .86) for q in t])
    g = piece(F.world(v), grid_faces(4, 2), "toon_eye", "#ffffff", c.fig.rig.one("Head"), ink=0, ao=1, resp=.6)
    if face_normals(g["v"], g["f"]).sum(0)[1] > 0:
        K.flip(g)
    c.put(g, "gear")
    for o, n, r, gl in ((e + A(16 * side, 44, 52), (.1 * side, .55, .85), 20, "#4f9a8a"), (e + A(44 * side, 34, 40), (.75 * side, .6, .35), 16, "#b0702c")):
        c.rod([j, o - unit(A(*n)) * 2], 2.0, "toon_metal", BRASS_DK, 6)
        brass_ring(c, o, n, r, 2.6, gl, 18)


def spanner_pin(c, o, d, L, col=STEEL):
    """Spanner stuck through a bun: shaft, ring end, open end (millimetres)."""
    o, d = A(*o), unit(A(*d))
    a, b = o - d * L / 2, o + d * L / 2
    c.rod([a, b], 4.6, "toon_metal", col, 7)
    u = unit(np.cross(d, A(0, 1, 0)))
    t = np.linspace(0, 2 * np.pi, 13)
    c.rod(a - d * 11 + np.cos(t)[:, None] * d * 11 + np.sin(t)[:, None] * u * 11, 4.4, "toon_metal", col, 7)
    for s_ in (1, -1):
        c.rod([b - d * 2, b + d * 6 + u * 11 * s_, b + d * 20 + u * 10 * s_], [5, 5.5, 4], "toon_metal", col, 7)


def ear_cups(c, col="#4a3328", cup=BRASS):
    """Padded brass cups against engine noise, sprung band over the head."""
    for s_ in (1, -1):
        p0 = A(88 * s_, -8, -4)
        c.solid([(34, 0), (38, 5), (37, 13), (28, 16)], p0, (s_, .05, 0), "toon_leather", col, 20, oval=(.92, 1.08))
        c.solid([(33, 12), (34, 18), (30, 27), (16, 31), (15, 34), (0, 35)], p0, (s_, .05, 0), "toon_metal", [cup, cup, cup, BRASS_DK, cup, cup], 20, oval=(.92, 1.08))
    P = [(104 * np.sin(q) * (1.02 if abs(q) > 1 else 1), -8, 30 + 146 * np.cos(q)) for q in np.linspace(-1.50, 1.50, 13)]
    for d in (-8, 8):
        c.rod(np.array(P) + A(0, d, 0), 3.2, "toon_metal", STEEL, 6, n=20)


def brass_leg(f, side=-1):
    """Home-made lower leg of brass: thigh cup, knee ball, turned shin, shoe plate. Cuts the trouser leg above the knee."""
    for p in f.kit.meshes["npc_wear"]:
        z, x = p["v"][:, 2], p["v"][:, 0] * side
        p["f"] = [q for q in p["f"] if not ((z[list(q)] < .545).all() and (x[list(q)] > .01).all())]
    put = lambda prof, mat, col, **k: f.add("gear", half(round_leg(f, prof, mat, col, **k), side))
    put([(.052, .485), (.066, .500), (.074, .545), (.079, .590), (.075, .592), (.066, .55)], "toon_metal", [BRASS_DK, BRASS, BRASS, BRASS, BRASS_DK, BRASS_DK], c=(.0885, -.002), squash=1.0, bone="LeftUpperLeg", smooth=40)
    put([(.0, .455), (.030, .462), (.040, .485), (.042, .50), (.034, .525), (0, .535)], "toon_metal", STEEL, c=(.0885, -.002), squash=1.0, segs=14)
    put([(.012, .470), (.030, .455), (.046, .430), (.049, .395), (.040, .330), (.030, .250), (.026, .190), (.030, .165), (.030, .150), (.018, .140)], "toon_metal", [BRASS_DK, BRASS, BRASS, BRASS, BRASS, BRASS, BRASS_DK, BRASS, BRASS, BRASS_DK],
        c=(.092, -.012), squash=1.1, segs=16, smooth=40)
    put([(.026, .150), (.030, .128), (.026, .105), (.0, .095)], "toon_metal", STEEL, c=(.094, -.018), squash=1.0, segs=12, bone="LeftFoot")
    for a, r in ((.050, .0055), (-.045, .0048)):           # pistons before and behind the shin
        v, q = tube(np.array([fw(.092, -.012 + a * .9, .415), fw(.093, -.014 + a * .75, .15)]), [r, r * .7], 7, (1, 0, 0))
        f.add("gear", half(both(orient(piece(v, q, "toon_metal", STEEL, f.rig.one("LeftLowerLeg"), ink=.6, resp=1)), f.rig), side))
    for p in boots(f, LEATHER, straps=0, cap=True):
        q = half(p, side)
        z = q["v"][:, 2]
        q["f"] = [k for k in q["f"] if (z[list(k)] < .105).all()]
        if q["f"] and q["mat"] == "toon_leather" and z.max() > .06:
            q["mat"] = "toon_metal"
            q["col"][:] = rgb(BRASS_DK)
            q["resp"][:] = 1
        if q["f"]:
            f.add("body", q)


def quilt(f, C, col):
    """Stitched lines of a padded jacket."""
    for x in (.030, .085, .125):
        f.add("gear", strap(f, C, [(x, -.15, 1.36 - x * .15), (x * 1.02, -.15, 1.22), (x * .98, -.14, 1.07)], .0028, col, n=10, thick=.0008, sym=True, mat="toon_softleather", resp=.1))


def harness(f, C, col=LEATHER_DK):
    """Flight harness: two verticals over the shoulders, chest strap, brass ring, clips."""
    f.add("gear", strap(f, C, [(.060, -.16, 1.06), (.072, -.16, 1.22), (.088, -.12, 1.36), (.096, -.03, 1.45), (.080, .08, 1.42), (.040, .13, 1.24), (.050, .13, 1.06)], .026, col, sym=True, n=26, lift=.002))
    f.add("gear", strap(f, C, [(-.125, -.12, 1.205), (-.06, -.17, 1.215), (.06, -.17, 1.215), (.125, -.12, 1.205)], .024, col, n=16, lift=.004))
    h, n = C.hit(A(0, -1, 1.215), A(0, 1, 0))
    f.add("gear", orient(piece(*lathe([(.019, .004), (.026, .005), (.028, .010), (.026, .014), (.019, .014), (.017, .009), (.019, .004)], 18, frame(h, n)), "toon_metal", BRASS, C.weights(h), ink=.6, resp=1)))
    for z in (1.30, 1.12):
        h, n = C.hit(A(.078, -1, z), A(0, 1, 0))
        w = C.weights(h)
        for q in KB.buckle_at(f.rig, frame(h + n * .006, n), .036, .030, BRASS, lambda v, w=w: np.repeat(w, len(v), 0), bar=.004, depth=.004):
            f.add("gear", both(q, f.rig))


def pair_suit(f, col, sg):
    """Flying suit of the siblings. sg: shoulder that carries the half of the shared cape."""
    f.add("wear", trousers(f, CHARCOAL, loose=1.03, pads=True))
    f.add("body", boots(f, "#4a3024", straps=1), hands(f, "fingerless", "#3a2a24"))
    sh = Shell(f, .18, .008, .99, crease=.7)
    f.add("wear", sh.body(col=IVORY, resp=.5), sh.sleeve("coat", IVORY), sh.collar(STAND, col=OXBLOOD))
    C = sh.cloth
    f.add("wear", patch(f, C, [(-.045, 1.405), (-.085, 1.30), (-.060, 1.17), (-.050, 1.06)], [(.045, 1.405), (.085, 1.30), (.060, 1.17), (.050, 1.06)], 12, 7, thick=.003, col=OXBLOOD, trim=BRASS))
    f.add("gear", buttons(f, C, [(.058, z) for z in (1.33, 1.265, 1.20, 1.135)], .0066, lift=.005, sym=True))
    f.add("wear", cuff(f, "deep", OXBLOOD, side=sg))
    f.add("gear", arm_tube(f, [(.60, .046), (.605, .062), (.63, .064), (.76, .060), (.885, .052), (.90, .050), (.905, .036)], "toon_metal", [BRASS_DK, BRASS, BRASS, BRASS, BRASS, BRASS_DK, BRASS_DK], 16, side=-sg, smooth=40),
          [arm_tube(f, [(t - .008, r), (t, r + .004), (t + .008, r)], "toon_metal", STEEL, 16, side=-sg, ink=.4) for t, r in ((.66, .0630), (.84, .0560))])
    b, at = belt(f, C, 1.045, .040, LEATHER_DK, tilt=.012 * sg, a_b=0, size=1.5)
    f.add("gear", b, hang(f, at, -78 * sg, (.056, .068, .030), LEATHER), hang(f, at, -112 * sg, (.046, .058, .028), OXBLOOD))
    f.add("wear", skirt(f, 1.03, .86, 30, 176, .015, .012, col=IVORY, lining=OXBLOOD, cols=12, rows=5, hem=[(30, .05), (90, .02), (176, 0)], soft=False, wave=.004))
    a = (26, 180) if sg > 0 else (180, 334)
    f.add("wear", cape(f, .60, a[0], col, OXBLOOD, trim=BRASS, cols=16, flare=1.0, a1=a[1], sym=False, short=[(26, .34), (60, .10), (110, 0), (180, -.04)], wide=1.10))
    h, n = C.hit(A(.100 * sg, -1, 1.385), A(0, 1, 0))
    dial(f, frame(h + n * .020, unit(n + A(0, 0, .2))), .030, C.weights(h), face=OXBLOOD, ticks=8, hands_=())


def hawser(f, C=None, col="#cdb583", n=4):
    """Coil of rope carried from the left shoulder to the right hip."""
    C = C or f.cloth
    for i in range(n):
        d = .020 * (i - (n - 1) / 2)
        pts = [(.118 - d * .5, .00, 1.47), (.085 - d, -.13, 1.38), (.01 - d, -.17, 1.25), (-.10 - d * .6, -.15, 1.13 - d), (-.175, -.05, 1.06 - 1.4 * d), (-.165, .06, 1.06 - 1.4 * d), (-.08 - d, .13, 1.14 - d), (.02 - d, .14, 1.27), (.09 - d, .10, 1.39)]
        P, N_ = lay(C, pts + pts[:1], 46, .012 + .012 * (i % 2))
        P[-1] = P[0]
        rr = .0115 * (1 + .10 * (np.arange(46) % 2))
        v, q = tube(P, rr, 7, N_, caps=False, twist=.0)
        f.add("gear", orient(piece(v, q, "toon_softleather", mix(col, "#8a7448", np.tile([0, 1, 0, 0, 1, 0, 1], 46) * (np.repeat(np.arange(46), 7) % 2)), np.repeat(C.weights(P), 7, 0), ink=.8, resp=.1)))


def keg(f, side=1):
    """Oil keg on the shoulder."""
    b = f.b
    M = np.eye(4)
    M[:3, :3] = np.diag([1 / b.chest[0], 1 / b.chest[1], 1.])
    M[:3, 3] = A(.285 * side / b.chest[0], -.02, 1.605)
    w = f.rig.one("UpperChest")
    lie = frame((0, 0, 0), (0, -1, .08))
    prof = curve([(-.24, .118), (-.12, .142), (0, .150), (.12, .142), (.24, .118)])
    z = np.linspace(-.24, .24, 9)
    v, q = lathe([(.0, -.222), (.104, -.222), (.106, -.24)] + [(float(prof(k)), k) for k in z] + [(.106, .24), (.104, .222), (0, .222)], 20, lie)
    f.add("gear", orient(piece(place(v, M), q, "toon_softleather", "#9a6a3e", w, ink=1, resp=.1, smooth=40, uv=np.stack([v[:, 0], v[:, 1]], 1))))
    for k in (-.205, -.10, .10, .205):
        r = float(prof(k))
        v, q = lathe([(r - .002, k - .016), (r + .005, k - .014), (r + .005, k + .014), (r - .002, k + .016)], 20, lie)
        f.add("gear", orient(piece(place(v, M), q, "toon_metal", IRON, w, ink=.5, resp=1, smooth=40)))
    v, q = lathe([(.022, .220), (.022, .250), (.014, .256), (0, .256)], 10, lie)
    f.add("gear", orient(piece(place(v, M), q, "toon_metal", BRASS, w, ink=.6, resp=1)))


# ------------------------------------------------------------------ in the hand
def pole(t, h, top, r=.0135, col="#8a5c36", mat="toon_softleather"):
    """Shaft from the floor (h below the hand) to `top` above it."""
    t.turned([(0, -h), (r, -h), (r * 1.05, 0), (r * .95, top), (0, top)], mat, col, 10, resp=.2)
    t.turned([(0, -h - .004), (r * 1.25, -h), (r * 1.3, -h + .09), (r * 1.1, -h + .095)], "toon_metal", IRON, 10)
    t.turned([(r * 1.25, -.07), (r * 1.35, -.065), (r * 1.35, .065), (r * 1.25, .07)], "toon_leather", OXBLOOD, 10, resp=.7)


def banner(t, z, L, w, cols, sg=1):
    """Strip of striped cloth tied to a pole, hanging and blown to the side."""
    n, m = 17, 5
    s = np.linspace(0, 1, n)
    rows = []
    for k in np.linspace(0, 1, m):
        x = -.02 - .03 * np.sin(s * 7 + k) * s
        y = sg * (.012 + L * s * .62 + .02 * np.sin(s * 5))
        zz = z - w * k * (1 - .25 * s) - L * .55 * s ** 1.5 - .02 * np.sin(s * 9 + 1)
        rows.append(np.stack([x, y, zz], 1))
    v = np.stack(rows, 1).reshape(-1, 3)
    c = np.array([rgb(cols[(i // 2) % 2]) for i in range(n) for _ in range(m)])
    f = grid_faces(m, n)
    d = A(.004, 0, 0)
    vv = np.concatenate([v + d, v - d])
    k = len(v)
    rim = [i for i in range(m)] + [j * m + m - 1 for j in range(1, n)] + [(n - 1) * m + i for i in range(m - 2, -1, -1)] + [j * m for j in range(n - 2, 0, -1)]
    t.put(vv, f + [tuple(i + k for i in q[::-1]) for q in f] + [(rim[i], rim[i] + k, rim[(i + 1) % len(rim)] + k, rim[(i + 1) % len(rim)]) for i in range(len(rim))], "toon_softleather", np.concatenate([c, c]), resp=.3)
    t.turned([(.016, z - w * .9), (.022, z - w * .8), (.022, z - .01), (.016, z)], "toon_softleather", cols[0], 9, resp=.2)


def pike(f, side, h):
    """Boarding pike: long blade, hook, collar, and a strip of striped scarf."""
    t = Prop(f, side)
    pole(t, h, .86)
    t.turned([(.014, .80), (.024, .82), (.026, .86), (.016, .89), (.012, .91)], "toon_metal", BRASS, 10)
    t.plate([(-.010, 0), (.010, 0), (.032, .07), (.024, .17), (0, .30), (-.024, .17), (-.032, .07)], .012, "toon_metal", STEEL, (0, 0, .90), (1, 0, 0), bevel=.004, smooth=20)
    t.plate([(0, .015), (.055, .030), (.085, .0), (.088, -.045), (.066, -.018), (.040, -.006), (0, -.015)], .010, "toon_metal", STEEL, (0, 0, .85), (1, 0, 0), bevel=.002, smooth=20)
    banner(t, .77, .46, .11, ("#b5392f", IVORY), 1)


def big_spanner(f, side):
    """Spanner as long as an arm, carried on the shoulder."""
    t = Prop(f, side, turn=80)
    t.plate([(-.016, -.22), (.016, -.22), (.013, .46), (-.013, .46)], .016, "toon_metal", STEEL, (0, 0, 0), (0, 1, 0), bevel=.004)
    t.plate([(-.018, .44), (.018, .44), (.060, .50), (.066, .56), (.046, .63), (.026, .625), (.030, .56), (0, .535), (-.030, .56), (-.026, .625), (-.046, .63), (-.066, .56), (-.060, .50)], .030, "toon_metal", STEEL, (0, 0, 0), (0, 1, 0), bevel=.004, smooth=30)
    t.turned([(.020, -.012), (.036, -.012), (.038, 0), (.036, .012), (.020, .012), (.018, 0), (.020, -.012)], "toon_metal", STEEL, 14, (0, 0, -.245), (0, 1, 0))
    t.turned([(.019, -.11), (.022, -.10), (.022, .10), (.019, .11)], "toon_leather", OXBLOOD, 10)


def valve(f, side):
    """Hand wheel of a steam valve with a gauge, just repaired."""
    t = Prop(f, side, shift=.03)
    k = np.linspace(0, 2 * np.pi, 23)
    o = A(.075, 0, .0)
    t.rod(o + np.stack([.085 * np.cos(k), 0 * k, .085 * np.sin(k)], 1), .0105, "toon_metal", "#a8342f", 7)
    for q in np.radians([30, 150, 270]):
        t.rod([o, o + A(np.cos(q), 0, np.sin(q)) * .083], .0068, "toon_metal", "#a8342f", 6)
    t.turned([(.020, -.02), (.022, 0), (.020, .03), (.013, .035), (.013, .07), (.026, .072), (.028, .10), (.020, .11), (0, .11)], "toon_metal", BRASS, 12, tuple(o), (0, 1, 0))


def signal_pistol(f, side):
    """Flared brass signal pistol."""
    t = Prop(f, side)
    t.plate([(-.018, -.075), (.014, -.085), (.022, -.02), (.030, .045), (-.022, .050), (-.014, 0)], .026, "toon_softleather", "#7a4a2c", (0, 0, 0), (0, 1, 0), bevel=.005, resp=.2)
    t.turned([(0, -.05), (.018, -.05), (.021, -.03), (.019, .03), (.017, .10), (.020, .17), (.032, .215), (.034, .222), (.029, .222), (.016, .17), (0, .16)], "toon_metal", [BRASS] * 8 + [BRASS_DK, "#3a2812", "#3a2812"], 16, (.02, 0, .062), (1, 0, .08))
    t.turned([(.0205, -.008), (.024, 0), (.0205, .008)], "toon_metal", STEEL, 14, (.10, 0, .068), (1, 0, .08))
    t.rod([(.045, 0, .02), (.068, 0, .0), (.060, 0, -.028), (.022, 0, -.030)], .0032, "toon_metal", BRASS, n=9)
    t.plate([(-.006, 0), (.008, 0), (.000, .030), (-.016, .034)], .008, "toon_metal", STEEL, (-.022, 0, .075), (0, 1, 0), bevel=.001)


def paddle(f, side):
    """Signal paddle: brass rim, oxblood field with an ivory bar."""
    t = Prop(f, side)
    t.turned([(0, -.085), (.014, -.085), (.016, 0), (.012, .10), (.010, .17), (0, .17)], "toon_softleather", "#8a5c36", 9, resp=.2)
    o = (0, 0, .285)
    t.turned([(.118, -.010), (.128, -.010), (.131, 0), (.128, .010), (.118, .010)], "toon_metal", BRASS, 24, o, (1, 0, 0))
    t.turned([(0, -.005), (.119, -.005), (.119, .005), (0, .005)], "toon_softleather", "#a8342f", 24, o, (1, 0, 0), ink=.3, resp=.1)
    t.plate([(-.112, -.026), (.112, -.026), (.112, .026), (-.112, .026)], .014, "toon_softleather", IVORY, o, (1, 0, 0), bevel=.001, ink=.2, resp=.1)


def boathook(f, side, h):
    t = Prop(f, side)
    h = h / f.b.hand
    pole(t, h, .82)
    t.turned([(.014, .78), (.019, .79), (.019, .88), (.012, .90), (.008, .98), (0, 1.02)], "toon_metal", IRON, 10)
    t.rod([(0, 0, .86), (0, .035, .90), (0, .075, .89), (0, .090, .85), (0, .075, .81)], .0075, "toon_metal", IRON, n=10)


def lantern_pole(f, side, h):
    """Pole with a swan neck and a hanging oil lantern."""
    t = Prop(f, side)
    h = h / f.b.hand
    pole(t, h, .78)
    t.rod([(0, 0, .74), (0, 0, .90), (.02, -.06, .985), (.03, -.15, .97), (.03, -.185, .90)], .008, "toon_metal", IRON, n=16)
    o = A(.03, -.185, .775)
    t.turned([(0, .118), (.010, .116), (.016, .100), (.052, .075), (.056, .066), (.050, .064)], "toon_metal", BRASS, 12, o)
    t.turned([(.034, -.058), (.044, -.05), (.046, .05), (.036, .066)], "toon_eye", ["#ffb648", "#ffd98a", "#ffe9b8", "#ffc768"], 12, o, ink=0)
    t.turned([(.030, -.062), (.055, -.060), (.058, -.072), (.052, -.088), (0, -.090)], "toon_metal", BRASS, 12, o)
    for q in np.radians([45, 135, 225, 315]):
        t.rod([o + A(np.cos(q) * .050, np.sin(q) * .050, -.062), o + A(np.cos(q) * .050, np.sin(q) * .050, .068)], .0036, "toon_metal", BRASS_DK, 5)
