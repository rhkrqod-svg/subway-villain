"""대합실·계단·서울 거리·열차 안 부품(GLB)을 만드는 Blender 스크립트.

실행: blender -b -P tools/blender/build_zone_kits.py -- <출력폴더> <샘플수> <hall|stair|street|cabin>
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import *
from mathutils import noise

ZONE = argv[2]; O = {}; PI = math.pi
def reg(m): o = m.done(); O[o.name] = o; return o
def side(sd): return lambda a, b: (min(a * sd, b * sd), max(a * sd, b * sd))

mat('granite', 0x5b6a66, .35, grime=.4, noise=.1); mat('granite2', 0x8b908c, .5, grime=.4, noise=.08); mat('cream', 0xece6d6, .5, grime=.3)
mat('wtile', 0xe6e9e3, .3, grime=.35, noise=.02, tiles=(.3, .15, .004, .5, 0xdde2db, 0xb4bab4)); mat('green', 0x2f8052, .5, grime=.25); mat('bronze', 0x9c8260, .5, .2, grime=.5)
mat('blue_led', 0x3f9fe0, emit=.9); mat('red_led', 0xff4a3a, emit=1.4)


# =============== 대합실 ===============
def hall():
    m = Mod('HWall')                                              # 6m 벽, 앞면이 -z
    m.box(-3, 3, .1, .9, -.02, .1, 'granite', '+z -x +x -y'); m.box(-3, 3, 0, .1, -.035, .1, 'dark', '+z -x +x -y'); m.box(-3, 3, .9, .97, -.045, .1, 'steel', '+z -x +x')
    m.box(-3, 3, .97, 3.3, 0, .1, 'wtile', '+z -x +x -y'); m.box(-3, 3, 2.62, 2.76, -.012, 0, 'green', '+z -x +x'); m.box(-3, 3, 2.79, 2.81, -.012, 0, 'green', '+z -x +x')
    m.box(-3, 3, 3.16, 3.28, -.06, 0, 'panel', '+z -x +x +y')
    for x in (-2.4, -1.2, 0, 1.2, 2.4): m.box(x - .004, x + .004, .1, .9, -.0215, -.02, 'black', '+z')
    reg(m)
    m = Mod('HEnd')
    m.box(-5, 5, .1, .9, -.02, .1, 'granite', '+z -x +x -y'); m.box(-5, 5, 0, .1, -.035, .1, 'dark', '+z -x +x -y'); m.box(-5, 5, .9, .97, -.045, .1, 'steel', '+z -x +x')
    m.box(-5, 5, .97, 3.3, 0, .1, 'wtile', '+z -x +x -y'); m.box(-5, 5, 2.62, 2.76, -.012, 0, 'green', '+z -x +x'); reg(m)

    m = Mod('HCeil'); Y = 3.28                                    # 4m 천장
    for z0, z1 in ((-5, -2.62), (2.62, 5)):
        for i in range(2):
            for j in range(4):
                w = (z1 - z0) / 2
                m.box(-1.9 + j * .95 + .008, -1.9 + (j + 1) * .95 - .008, Y, Y + .04, z0 + i * w + .008, z0 + (i + 1) * w - .008, 'ceil', '+y')
    for sd in (-1, 1):
        f = side(sd)
        m.box(-1.9, 1.9, Y, Y + .04, *f(1.05, 1.98), 'ceil', '+y')
        m.box(-1.9, 1.9, Y - .02, Y + .05, *f(1.98, 2.06), 'steel', '+y'); m.box(-1.9, 1.9, Y - .02, Y + .05, *f(2.54, 2.62), 'steel', '+y')
        m.box(-1.9, 1.9, Y + .05, Y + .06, *f(2.06, 2.54), 'white', '+y'); m.box(-1.7, 1.7, Y + .005, Y + .045, *f(2.2, 2.4), 'light', '+y')
        m.box(-1.9, 1.9, Y - .05, Y + .3, *f(1.0, 1.05), 'panel', '+y'); m.box(*f(1.9, 2), Y - .13, Y + .05, -5, 5, 'panel', '+y')
    m.box(-2, 2, Y + .3, Y + .32, -1.05, 1.05, 'black', '+y')
    m.box(-2, 2, Y + .06, Y + .07, -5, -1.05, 'black', '+y'); m.box(-2, 2, Y + .06, Y + .07, 1.05, 5, 'black', '+y')
    for i in range(11): z = -.9 + i * .18; m.box(-1.9, 1.9, Y - .06, Y + .1, z - .02, z + .02, 'bronze', '+y')
    m.cyl((.95, Y, -3.8), (.95, Y - .02, -3.8), .12, 'white', 16); m.cyl((.95, Y - .02, -3.8), (.95, Y - .024, -3.8), .09, 'dark', 16)
    m.cyl((-.95, Y, 3.8), (-.95, Y - .04, 3.8), .06, 'white', 10); m.cyl((-.95, Y - .04, 3.8), (-.95, Y - .06, 3.8), .02, 'red', 8)
    reg(m)

    m = Mod('HPillar'); r = .3
    m.box(-r - .03, r + .03, 0, .1, -r - .03, r + .03, 'dark', '-y'); m.box(-r, r, .1, .95, -r, r, 'granite', '-y'); m.box(-r - .015, r + .015, .95, 1.0, -r - .015, r + .015, 'steel')
    m.box(-r + .01, r - .01, 1.0, 3.12, -r + .01, r - .01, 'wtile', '-y +y'); m.box(-r - .02, r + .02, 3.12, 3.28, -r - .02, r + .02, 'panel', '+y'); m.box(-r + .005, r - .005, 2.62, 2.76, -r + .005, r - .005, 'green'); reg(m)

    m = Mod('HGate')                                              # 개찰구
    m.box(-.6, .6, 0, .08, -.16, .16, 'dark', '-y'); m.box(-.58, .58, .08, .84, -.13, .13, 'steel', '-y +y'); m.box(-.45, .45, .2, .7, -.135, .135, 'steel2')
    m.box(-.62, .62, .84, .93, -.17, .17, 'panel'); m.box(-.5, .5, .93, .945, -.12, .12, 'dark', '-y')
    for sd in (-1, 1):
        f = side(sd); c = 'green_led' if sd < 0 else 'red_led'
        m.box(*f(.3, .48), .945, .965, -.08, .08, 'blue_led', '-y'); m.box(*f(.58, .585), .45, .62, -.07, .07, c); m.box(*f(.05, .2), .945, .96, -.05, .05, c, '-y')
        m.box(*f(.45, .57), .3, .34, -.137, .137, 'olive'); m.box(-.05, .05, .15, .8, *f(.13, .16), 'dark')
    reg(m)

    m = Mod('HDown')                                              # 타는 곳으로 내려가는 계단 난간
    for z0, z1 in ((-.75, -.63), (.63, .75)):
        zc = (z0 + z1) / 2
        m.box(-1.4, 1.4, 0, .86, z0, z1, 'granite', '-y'); m.box(-1.42, 1.42, .86, .9, z0 - .02, z1 + .02, 'steel'); m.cyl((-1.38, 1.0, zc), (1.38, 1.0, zc), .025, 'steel', 8)
        for x in (-1.3, 0, 1.3): m.cyl((x, .9, zc), (x, 1.0, zc), .015, 'steel', 6, caps=False)
    m.box(-1.4, -1.28, 0, .86, -.63, .63, 'granite', '-y'); m.box(-1.42, -1.26, .86, .9, -.65, .65, 'steel')
    for i in range(6):
        a = -1.28 + i * .43; y = .02 + i * .025
        m.box(a, a + .43, 0, y, -.63, .63, 'granite2', '-y'); m.box(a + .37, a + .43, y, y + .006, -.6, .6, 'yellow', '-y')
    reg(m)

    m = Mod('HStore')                                             # 편의점 (중심 x=28)
    m.box(-6, 6, 2.42, 3.28, -2.55, -2.27, 'cream', '+y'); m.box(-6.02, 6.02, 2.46, 2.95, -2.27, -2.235, 'green'); m.box(-6.02, 6.02, 2.42, 2.46, -2.3, -2.22, 'light'); m.box(-6.02, 6.02, 2.95, 3.0, -2.27, -2.225, 'can4')
    for x in (-6, -2.6, 1.7, 6): m.box(x - .07, x + .07, 0, 2.42, -2.46, -2.24, 'panel', '-y +y'); m.box(x - .075, x + .075, 0, .12, -2.47, -2.23, 'dark', '-y')
    for a, b in ((-5.93, -2.67), (1.77, 5.93)):
        m.box(a, b, 0, .62, -2.42, -2.32, 'green', '-y -x +x'); m.box(a, b, .62, .66, -2.44, -2.3, 'steel', '-x +x'); m.box(a, b, .3, .36, -2.318, -2.315, 'cream', '-x +x'); m.box(a, b, 2.3, 2.42, -2.4, -2.34, 'steel', '-x +x +y')
        n = round((b - a) / 1.1)
        for i in range(1, n): x = a + (b - a) * i / n; m.box(x - .02, x + .02, .66, 2.3, -2.39, -2.35, 'steel', '-y +y')
    for x, c in ((-5.2, 'can2'), (-3.4, 'can0'), (4.9, 'can1')):
        m.box(x - .28, x + .28, 1.25, 1.95, -2.352, -2.345, c); m.box(x - .22, x + .22, 1.6, 1.88, -2.345, -2.342, 'white', '-z'); m.box(x - .22, x + .1, 1.36, 1.42, -2.345, -2.342, 'white', '-z')
    for sd in (-1, 1): f = side(sd); m.box(*f(5.95, 6.05), 0, 2.42, -4.9, -2.46, 'cream', '-y +y'); m.box(*f(5.93, 6.07), 0, .1, -4.9, -2.46, 'dark', '-y')
    m.box(-5.95, 5.95, 0, 2.95, -4.89, -4.87, 'cream', '-z -y'); m.box(-5.95, 5.95, 2.9, 2.95, -4.9, -2.5, 'ceil', '+y')
    for z in (-4.2, -3.2): m.box(-5.4, 5.4, 2.86, 2.9, z - .07, z + .07, 'light', '+y')
    m.box(-5.95, 5.95, 2.25, 2.7, -4.87, -4.8, 'green', '-z'); m.box(-5.95, 5.95, 2.2, 2.25, -4.87, -4.76, 'warm', '-z')
    for sx in (-5, -2, 3, 5):                                     # 진열대 (상품은 게임 쪽 stock)
        m.box(sx - .38, sx + .38, 0, 1.72, -4.8, -4.74, 'steel2', '-y'); m.box(sx - .38, sx + .38, 0, .22, -4.74, -4.14, 'white', '-y'); m.box(sx - .38, sx + .38, 1.72, 1.9, -4.8, -4.62, 'can%d' % (abs(sx) % 5))
        for e in (-.38, .365): m.box(sx + e, sx + e + .015, .22, 1.72, -4.74, -4.3, 'panel', '-y')
        for i in range(3): y = .27 + i * .51; m.box(sx - .365, sx + .365, y, y + .05, -4.74, -4.12, 'white'); m.box(sx - .365, sx + .365, y + .005, y + .045, -4.12, -4.115, 'yellow', '-z')
    for i in range(5):                                            # 냉장고
        a = -1.5 + i * .74; b = a + .74
        m.box(a, b, 0, .2, -4.87, -4.36, 'dark', '-y'); m.box(a, b, 1.95, 2.2, -4.87, -4.36, 'panel'); m.box(a, a + .04, .2, 1.95, -4.87, -4.36, 'dark'); m.box(b - .04, b, .2, 1.95, -4.87, -4.36, 'dark')
        m.box(a + .04, b - .04, .2, 1.95, -4.86, -4.84, 'disp', '-z')
        for r in range(4):
            y = .22 + r * .43; m.box(a + .04, b - .04, y, y + .02, -4.84, -4.42, 'steel')
            for c in range(5): x = a + .11 + c * .13; m.cyl((x, y + .02, -4.5), (x, y + .24, -4.5), .045, 'can%d' % ((i * 2 + r * 3 + c // 2) % 6), 8); m.cyl((x, y + .24, -4.5), (x, y + .31, -4.5), .022, 'white', 6)
        m.box(b - .07, b - .05, .8, 1.4, -4.36, -4.32, 'steel')
    m.box(2.5, 4.3, 0, .84, -3.56, -2.94, 'cream', '-y'); m.box(2.46, 4.34, .84, .9, -3.6, -2.9, 'granite2'); m.box(2.5, 4.3, .3, .44, -2.94, -2.93, 'green', '-z')
    m.box(3.3, 3.7, .9, .94, -3.4, -3.1, 'dark'); m.box(3.32, 3.68, .98, 1.24, -3.26, -3.22, 'dark'); m.box(3.35, 3.65, 1.0, 1.22, -3.264, -3.26, 'blue_led', '+z'); m.box(3.0, 3.12, .9, .98, -3.1, -2.98, 'dark'); m.box(3.02, 3.1, .98, .984, -3.08, -3.0, 'green_led')
    m.box(2.6, 2.95, .9, 1.3, -3.45, -3.05, 'panel'); m.box(2.64, 2.91, .96, 1.24, -3.05, -3.045, 'amber', '-z')
    for r in range(2):
        for c in range(4): m.box(3.82 + c * .12, 3.92 + c * .12, .9 + r * .09, .98 + r * .09, -3.05 - r * .1, -2.97 - r * .1, 'can%d' % ((c + r) % 5))
    reg(m)

    m = Mod('HExit')                                              # 1번 출구 (원점 58.85, 0, -.6)
    for i in range(6): a = -.75 + i * .28; m.box(a, a + .3, .17 * i, .17 * (i + 1), -1.62, 1.62, 'granite2', '-y +x'); m.box(a, a + .05, .17 * (i + 1), .17 * (i + 1) + .005, -1.6, 1.6, 'yellow', '-y')
    for sd in (-1, 1):
        f = side(sd); m.box(-1.08, 1.0, 0, 2.62, *f(1.64, 1.82), 'wtile', '-y'); m.box(-1.1, 1.0, 0, .9, *f(1.63, 1.83), 'granite', '-y'); m.box(-1.12, -1.06, 0, 2.62, *f(1.6, 1.86), 'steel', '-y')
        m.cyl((-.8, .85, sd * 1.52), (.9, 1.88, sd * 1.52), .025, 'steel', 8)
        for x in (-.7, .1, .85): m.cyl((x, .2 + (x + .7) * .55, sd * 1.52), (x, .9 + (x + .7) * .61, sd * 1.52), .015, 'steel', 6, caps=False)
    m.box(-1.1, 1.0, 2.44, 3.28, -1.86, 1.86, 'panel', '+y'); m.box(-.9, .8, 2.4, 2.44, -.1, .1, 'light', '+y'); m.box(.98, 1.0, 1.0, 2.44, -1.64, 1.64, 'granite', '+x')
    m.box(-1.108, -1.1, 2.44, 3.06, -1.7, 1.7, 'dark', '+x'); reg(m)
    m = Mod('HStock')
    m.cyl((0, -.12, 0), (0, .07, 0), .055, 'white', 10); m.cyl((0, .07, 0), (0, .12, 0), .055, 'white', 10, r2=.03); m.box(-.035, .035, -.06, .03, .052, .058, 'cream'); reg(m)

    fl = Mod('fl'); mat('floor', 0xc4c6c0, .4); fl.box(-14, 14, -.02, 0, -5, 5, 'floor'); fl.done()
    C = [dup(O['HCeil'], i * 4, 0, 0) for i in range(-3, 4)]
    for i in (-2, -1, 0, 1, 2): C += [dup(O['HWall'], i * 6, 0, 4.91, 0), dup(O['HWall'], i * 6, 0, -4.91, PI)]
    world((.6, .65, .7), .16)
    build(O, {'hwall': (['HWall', 'HEnd', 'HPillar', 'HGate', 'HDown', 'HExit', 'HStock'], 2048), 'hceil': (['HCeil'], 1024), 'hstore': (['HStore'], 2048)},
          {'HWall': (0, 0, 4.91), 'HEnd': (0, 0, 3), 'HPillar': (0, 0, 3.5), 'HDown': (0, 0, 1.5), 'HGate': (0, 0, 1), 'HExit': (0, 0, -.6), 'HStock': (0, 1.2, 0)}, C, {}, 'hall-kit')


# =============== 1번 출구 계단 ===============
def stair():
    W = 2.3; H = lambda x: min(max((x - 3) / 8, 0), 1) * 3.2 + min(max((x - 13) / 8, 0), 1) * 3.2
    mat('stile', 0xc9d0c5, .35, grime=.45, noise=.05, tiles=(.3, .3, .008, 0, 0xbcc5b9, 0x5b625c)); mat('teal', 0x1f8a84, .4, grime=.3); mat('ptread', 0x7d827f, .7, grime=.5, noise=.1); mat('nose', 0xc4c8c4, .5, grime=.3)
    mat('ad1', 0xf4e9c8, emit=1.0); mat('ad2', 0x8fd0ff, emit=.9); mat('flu', 0xeafff4, emit=16)
    m = Mod('Stair')
    for a, b in ((0, 3), (11, 13), (21, 26)):
        y = H((a + b) / 2)
        m.box(a, b, y - .2, y, -W, W, 'ptread', '-y +x')
        for i in range(1, int((b - a) * 2)): m.box(a + i * .5 - .004, a + i * .5 + .004, y, y + .001, -W, W, 'dark', '-y')
    for x0 in (3, 13):
        for i in range(20):
            y = H(x0) + i * .16 - .08; x = x0 + i * .4
            m.box(x, x + .4, y, y + .16, -W, W, 'ptread', '-y +x'); m.box(x - .012, x + .05, y + .145, y + .165, -W + .3, W - .3, 'nose', '-y')
    for x in (2.6, 12.6, 21.6): m.box(x - .18, x + .18, H(x), H(x) + .012, -W + .3, W - .3, 'yellow', '-y')
    seg = ((0, 3), (3, 11), (11, 13), (13, 21), (21, 26))
    for sd in (-1, 1):
        f = side(sd)
        for a, b in seg:
            h0, h1 = H(a), H(b); top = 3.72 if a < 21 else 3.6
            m.sbox(a, b, h0, h1, -.1, top, *f(W, W + .1), 'stile', '-x +x -y ' + ('+z' if sd > 0 else '-z'))
            m.sbox(a, b, h0, h1, 1.6, 1.86, *f(W - .015, W), 'teal', '-x +x'); m.sbox(a, b, h0, h1, 1.9, 1.93, *f(W - .015, W), 'teal', '-x +x')
            m.sbox(a, b, h0, h1, 0, .22, *f(W - .04, W), 'granite', '-x +x -y')
            for y, r in ((.92, .028), (.68, .02)): m.cyl((a, h0 + y, sd * (W - .16)), (b, h1 + y, sd * (W - .16)), r, 'steel', 8, caps=False)
        for i in range(24): x = 1 + i; m.box(x - .015, x + .015, H(x) + .64, H(x) + .92, *f(W - .17, W - .15), 'steel'); m.box(x - .015, x + .015, H(x) + .66, H(x) + .7, *f(W - .16, W), 'steel')
        for x, c in ((12, 'ad1' if sd > 0 else 'ad2'), (1.5, 'ad2' if sd > 0 else 'ad1')):
            y = H(x) + 2.1
            m.box(x - .62, x + .62, y - .02, y + 1.3, *f(W - .06, W), 'dark'); m.box(x - .56, x + .56, y + .04, y + 1.24, *f(W - .065, W - .06), c)
            m.box(x - .44, x + .2, y + .9, y + 1.08, *f(W - .068, W - .065), 'teal'); m.box(x - .44, x + .44, y + .2, y + .7, *f(W - .068, W - .065), 'can%d' % (0 if sd > 0 else 1))
    for a, b in seg[:4]:
        h0, h1 = H(a), H(b); m.sbox(a, b, h0, h1, 3.7, 3.8, -W, W, 'ceil', '-x +x +y')
        for sd in (-1, 1): m.sbox(a, b, h0, h1, 3.58, 3.7, *side(sd)(W - .14, W), 'panel', '-x +x +y')
        n = 5 if b - a > 4 else 1; k = (h1 - h0) / (b - a); hh = min(.55, (b - a) * .2)
        for i in range(n):
            x = a + (b - a) * (i + .5) / n; q = hh - .04
            m.sbox(x - hh, x + hh, H(x) - k * hh, H(x) + k * hh, 3.62, 3.7, -.16, .16, 'panel', '+y'); m.sbox(x - q, x + q, H(x) - k * q, H(x) + k * q, 3.605, 3.62, -.1, .1, 'flu', '+y')
    m.box(20.9, 21.3, 9.9, 10.4, -W - .1, W + .1, 'panel'); m.box(-.1, 0, 0, 3.8, -W, W, 'stile', '-x -y +y'); m.box(25.9, 26, 6.4, 7.4, -W, W, 'granite', '-y +x'); m.box(25.86, 26.02, 7.4, 7.46, -W, W, 'steel')
    reg(m); lamp(27, 10.4, -.4, (1, .45, .12), 900); world((.2, .3, .6), .12)
    build(O, {'stair': (['Stair'], 2048)}, {}, (), {}, 'stair-kit')


# =============== 밤의 서울 거리 ===============
def street():
    for k, c, c2, c3, t in (('brickA', 0x8a5140, 0x74412f, 0x4d3c34, (.24, .08, .01, .5)), ('tileB', 0x9c9484, 0x8f8878, 0x6a6459, (.2, .1, .006, 0)), ('concC', 0x86888a, 0x7f8183, 0x606264, (1.2, .6, .008, 0)), ('tileD', 0x66707a, 0x5d6771, 0x41484e, (.6, .3, .008, .5))):
        mat(k, c, .8, grime=.5, noise=.09, tiles=(*t, c2, c3))
    mat('shut', 0x8b9296, .5, .2, grime=.55, noise=.1); mat('shut2', 0x6f7f8a, .5, .2, grime=.55, noise=.1); mat('gl', 0x18212b, .15); mat('lit1', 0xffb45e, emit=.75); mat('lit2', 0xb9d2f2, emit=.33)
    mat('frame', 0xb9bdbd, .5, grime=.4); mat('ac', 0xd5d6d0, .6, grime=.5); mat('tank', 0x2f7f9a, .5, grime=.4); mat('rust', 0x7a5a42, .8, grime=.5)
    mat('trunk', 0x5a4636, .9, grime=.5, noise=.2)
    for k, c in (('leafA', 0x8a8f36), ('leafB', 0xb09a35), ('leafC', 0x66772f)): mat(k, c, .9, grime=.75, noise=.25, bevel=0)
    mat('na', 0xffd9a0, emit=6); mat('body', 0xf0f0f0, .25, grime=.35, noise=.01); mat('cglass', 0x1a242e, .1); mat('tire', 0x17191b, .8); mat('hl', 0xfff3cf, emit=1.5); mat('tl', 0xff3a28, emit=1.2)

    def bld(name, H, wall, floors, style, litp):
        """폭 9.9m 건물, 앞면 z=0 (-z 쪽을 봄). 간판과 불 켜진 편의점은 게임에서 붙인다"""
        m = Mod(name); r = random.Random(name)
        m.box(-4.95, 4.95, 3.4, H, 0, 5.9, wall, '-y +y +z'); m.box(-4.95, 4.95, 0, 3.4, .5, 5.9, wall, '-y +y +z -z'); m.box(-4.95, 4.95, H, H + .02, 0, 5.9, 'dark', '-y')
        m.box(-5, 5, H - .1, H + .35, -.08, .1, 'granite2'); m.box(-4.95, 4.95, 3.36, 3.46, -.12, .5, 'granite2'); m.box(-4.6, 4.6, 2.6, 3.32, -.03, .3, 'dark'); m.box(-4.95, 4.95, 2.5, 3.4, 0, .5, wall, '+z +y')
        for x in (-4.95, -.12, 4.71): m.box(x, x + .24, 0, 2.5, 0, .5, wall, '-y +y +z')
        for bay, (a, b) in enumerate(((-4.71, -.12), (.12, 4.71))):
            c = 'shut' if (bay + floors) % 2 else 'shut2'; m.box(a, b, 2.3, 2.5, .1, .4, 'steel2', '+z'); m.box(a, b, 0, .08, .16, .3, 'steel2', '-y +z')
            for i in range(18): y = .08 + i * .1235; m.box(a, b, y + .02, y + .1235, .2, .25, c, '+z -x +x +y'); m.box(a, b, y, y + .02, .222, .25, 'dark', '+z -x +x -y +y')
            m.box((a + b) / 2 - .12, (a + b) / 2 + .12, .12, .18, .17, .2, 'dark')
        fh = (H - 3.6) / floors
        for k in range(floors):
            y0 = 3.6 + k * fh + fh * .22; y1 = y0 + fh * .52
            if style == 'band':
                m.box(-4.4, 4.4, y0, y1, -.02, 0, 'frame', '+z')
                for i in range(6): a = -4.34 + i * 1.455; g = r.random(); m.box(a, a + 1.4, y0 + .05, y1 - .05, -.025, -.02, 'lit1' if g < litp * .6 else 'lit2' if g < litp else 'gl', '+z')
                m.box(-4.95, 4.95, y0 - .22, y0 - .08, -.06, 0, 'granite2', '+z')
            elif style == 'curtain':
                for i in range(8):
                    a = -4.8 + i * 1.2; g = r.random()
                    m.box(a + .03, a + 1.17, y0 - fh * .2, y1 + fh * .2, -.03, 0, 'lit2' if g < litp else 'gl', '+z'); m.box(a - .025, a + .025, y0 - fh * .25, y1 + fh * .25, -.09, 0, 'frame', '+z')
                m.box(-4.95, 4.95, y1 + fh * .2, y1 + fh * .27, -.07, 0, 'frame', '+z')
            else:
                for i in range(4):
                    x = -3.6 + i * 2.4; c = 'lit1' if r.random() < litp else 'gl'; m.box(x - .72, x + .72, y0 - .05, y1 + .05, -.05, 0, 'frame', '+z')
                    for a, b in ((x - .66, x - .02), (x + .02, x + .66)): m.box(a, b, y0, y1, -.054, -.05, c, '+z')
                    m.box(x - .8, x + .8, y0 - .13, y0 - .05, -.14, 0, 'granite2', '+z')
                    if style == 'bal':
                        for q in range(9): m.box(x - .78 + q * .19, x - .76 + q * .19, y0 - .05, y0 + .42, -.3, -.28, 'dark', '-y +y')
                        m.box(x - .8, x + .8, y0 + .42, y0 + .46, -.31, -.27, 'dark'); m.box(x - .8, x + .8, y0 - .1, y0 - .05, -.31, 0, 'dark')
            for x in r.sample([-2.4, 0, 2.4], 2 if style != 'curtain' else 0):     # 실외기
                y = y0 - .1; m.box(x - .36, x + .36, y, y + .5, -.42, -.12, 'ac'); m.cyl((x - .08, y + .25, -.42), (x - .08, y + .25, -.43), .19, 'dark', 12); m.box(x - .3, x + .3, y - .04, y, -.4, 0, 'rust')
        for x in (-4.75, 4.6): m.cyl((x, 0, -.06), (x, H, -.06), .045, 'frame', 7, caps=False)
        m.cyl((3.9, 3.5, -.05), (3.9, H - .3, -.05), .025, 'rust', 6, caps=False)
        if style != 'curtain':                                    # 옥탑방과 물탱크
            m.box(-3.6, -.6, H, H + 2.1, 1.6, 4.4, 'tileB', '-y'); m.box(-3.8, -.4, H + 2.1, H + 2.2, 1.4, 4.6, 'granite2'); m.box(-2.6, -1.5, H + .8, H + 1.6, 1.58, 1.6, 'lit1', '+z'); m.cyl((2.4, H + .5, 2.6), (2.4, H + 1.9, 2.6), .7, 'tank', 14)
            for x, z in ((1.9, 2.1), (2.9, 2.1), (1.9, 3.1), (2.9, 3.1)): m.box(x - .04, x + .04, H, H + .5, z - .04, z + .04, 'dark')
        else: m.box(-1.6, 1.6, H, H + 1.6, 1.5, 4, 'concC', '-y')
        reg(m)
    bld('BldA', 9.6, 'brickA', 2, 'win', .3); bld('BldB', 13.2, 'concC', 3, 'band', .3); bld('BldC', 10.6, 'tileB', 2, 'bal', .35); bld('BldD', 14.6, 'tileD', 3, 'curtain', .28)

    m = Mod('Tree')                                               # 가로수
    m.cyl((0, 0, 0), (.05, 1.6, .02), .17, 'trunk', 9, r2=.12, caps=False); m.cyl((.05, 1.6, .02), (0, 3.2, 0), .12, 'trunk', 8, r2=.05, caps=False)
    for x, y, z in ((.6, 2.8, .25), (-.6, 2.9, -.2), (.1, 2.9, -.5)): m.cyl((.04, 1.8, .01), (x, y, z), .06, 'trunk', 6, r2=.03, caps=False)
    for k, (x, y, z, r) in enumerate(((0, 3.5, 0, .95), (.72, 3.05, .25, .68), (-.7, 3.1, -.2, .72), (.1, 4.25, .05, .68), (.25, 3.2, -.68, .6), (-.25, 3.15, .68, .62))):
        q = bmesh.ops.create_icosphere(m.bm, subdivisions=3, radius=r); mi = m.mi('leaf' + 'ABC'[k % 3])
        for v in q['verts']:
            d = v.co.normalized(); v.co = v.co * (1 + .25 * noise.noise(d * 3.1 + Vector((k * 5, 0, 0))) + .2 * noise.noise(d * 9 + Vector((0, k * 3, 0)))); v.co.z *= .85; v.co += V(x, y, z)
        for f in {f for v in q['verts'] for f in v.link_faces}: f.material_index = mi; f.smooth = False
    m.box(-.55, .55, 0, .025, -.55, .55, 'dark', '-y'); m.box(-.5, .5, .025, .03, -.5, .5, 'rust', '-y'); reg(m)

    m = Mod('Lamp')                                               # 가로등, 팔이 +z로
    m.cyl((0, 0, 0), (0, .5, 0), .13, 'steel2', 12, r2=.1); m.cyl((0, .5, 0), (0, 5.5, 0), .075, 'steel2', 10, r2=.05, caps=False); m.cyl((0, 5.4, 0), (0, 5.72, .7), .045, 'steel2', 8); m.cyl((0, 5.72, .7), (0, 5.66, 1.35), .04, 'steel2', 8)
    m.box(-.14, .14, 5.6, 5.7, 1.2, 1.85, 'steel2'); m.box(-.1, .1, 5.585, 5.6, 1.28, 1.8, 'na', '+y'); m.box(-.09, .09, 1.1, 1.5, -.1, .1, 'ac'); reg(m)

    m = Mod('Canopy')                                             # 1번 출구 캐노피
    m.box(-.1, 3.55, 0, .025, -1.3, 1.3, 'granite2', '-y'); m.box(-.14, -.02, 0, 2.6, -1.4, 1.4, 'panel', '-y'); m.box(-.02, 0, .9, 2.0, -1.0, 1.0, 'disp', '-x')
    for i in range(7): m.box(.2 + i * .42, .25 + i * .42, .025, .035, -1.2, 1.2, 'steel', '-y')
    for z in (-1.4, 1.4):
        m.box(-.2, 3.2, 0, .9, z - .1, z + .1, 'granite', '-y'); m.box(-.22, 3.22, .9, .96, z - .13, z + .13, 'steel'); m.box(-.2, 3.2, .4, .5, z - .105, z + .105, 'olive'); m.box(-.2, 3.7, 2.62, 2.74, z - .07, z + .07, 'steel')
        for x in (-.1, 1.5, 3.1): m.box(x - .06, x + .06, .96, 2.68, z - .06, z + .06, 'steel', '-y')
    for x in (0, .75, 1.5, 2.25, 3.0, 3.6): m.box(x - .04, x + .04, 2.68, 2.78, -1.8, 1.8, 'steel')
    m.box(.3, 3.0, 2.6, 2.66, -.08, .08, 'light', '+y'); m.box(3.62, 3.75, 2.14, 2.74, -1.5, 1.5, 'dark'); reg(m)

    def ext(m, P, w0, w1, k, yk):
        """옆모습 점들을 폭 방향으로 밀어낸다. 폭은 높이에 따라 w0→w1"""
        w = lambda y: w0 + (w1 - w0) * min(max((y - yk[0]) / (yk[1] - yk[0]), 0), 1)
        L = [m.bm.verts.new(V(x, y, -w(y))) for x, y in P]; R = [m.bm.verts.new(V(x, y, w(y))) for x, y in P]; n = len(P); q = m.mi(k); F = [m.bm.faces.new((L[i], L[(i + 1) % n], R[(i + 1) % n], R[i])) for i in range(n)]
        F += [m.bm.faces.new(L[::-1]), m.bm.faces.new(R)]
        for f in F: f.material_index = q; f.smooth = False
        bmesh.ops.recalc_face_normals(m.bm, faces=F)
    m = Mod('CarBody')
    ext(m, [(-1.95, .34), (-1.98, .62), (-1.93, .84), (-1.4, .92), (.75, .94), (1.7, .82), (1.95, .66), (1.96, .36), (1.8, .26), (-1.8, .26)], .84, .78, 'body', (.6, .95))
    ext(m, [(-1.12, 1.43), (.12, 1.44), (.2, 1.49), (-.1, 1.52), (-.95, 1.51), (-1.18, 1.47)], .62, .58, 'body', (1.42, 1.5))
    for sd in (-1, 1):
        for a, b in (((-1.52, .9), (-1.1, 1.46)), ((.82, .9), (.14, 1.46)), ((-.3, .9), (-.32, 1.46))): m.cyl((*a, sd * .765), (*b, sd * .61), .035, 'body', 6, caps=False)
    reg(m)
    m = Mod('CarTrim'); ext(m, [(-1.55, .9), (.85, .9), (.16, 1.45), (-1.12, 1.45)], .755, .6, 'cglass', (.9, 1.45))
    for x in (-1.2, 1.2):
        for sd in (-1, 1): m.cyl((x, .32, sd * .62), (x, .32, sd * .86), .32, 'tire', 18); m.cyl((x, .32, sd * .86), (x, .32, sd * .868), .2, 'steel', 12); m.cyl((x, .32, sd * .868), (x, .32, sd * .874), .06, 'dark', 8)
    for sd in (-1, 1):
        f = side(sd); m.box(1.9, 1.965, .6, .72, *f(.48, .78), 'hl'); m.box(-1.985, -1.93, .66, .8, *f(.45, .78), 'tl')
        m.box(-.95, -.78, .76, .78, *f(.775, .81), 'steel'); m.box(.2, .37, .76, .78, *f(.775, .81), 'steel'); m.box(.62, .8, .93, 1.03, *f(.76, .92), 'dark')
    m.box(1.94, 1.975, .4, .56, -.5, .5, 'dark'); m.box(1.965, 1.985, .42, .5, -.2, .2, 'white'); m.box(-1.995, -1.96, .5, .6, -.22, .22, 'white'); reg(m)

    fl = Mod('fl'); mat('floor', 0x6c7072, .8); fl.box(-60, 60, -.05, -.03, -30, 20, 'floor'); fl.done()
    for x in (-8, 0, 8): lamp(x, 5.4, -4.2, (1, .5, .18), 750, .4)
    lamp(0, 14, -14, (.55, .65, 1), 1500, 3); world((.22, .32, .62), .35)
    build(O, {'bldA': (['BldA', 'BldB'], 2048), 'bldC': (['BldC', 'BldD'], 2048), 'sprop': (['Tree', 'Lamp', 'Canopy', 'CarBody', 'CarTrim'], 1024)},
          {'Tree': (2.5, 0, -7), 'Lamp': (4, 0, -9), 'Canopy': (1, 0, -7), 'CarBody': (0, 0, -8), 'CarTrim': (0, 0, -8)}, (), {'CarBody': ['CarTrim'], 'CarTrim': ['CarBody']}, 'street-kit')


# =============== 열차 안 6m (가운데가 문) ===============
def cabin():
    mat('cwall', 0xe3e5df, .5, grime=.35, noise=.02); mat('cdoor', 0xc3c9cd, .35, .25, grime=.4); mat('seat2', 0x23b487, .8, grime=.45, noise=.08); mat('clight', 0xfbfdff, emit=8); mat('gpanel', 0x9fc4c0, .2); mat('gl2', 0x27333d, .1)
    m = Mod('Cabin'); W = 1.95
    for sd in (-1, 1):
        f = side(sd); Z = lambda a, b: f(W - b, W - a)            # 벽면에서 안쪽으로 잰 거리
        for e in (-1, 1):
            g = side(e)
            m.box(*g(.78, 3), 0, .9, *Z(-.04, .04), 'cwall', '-y -x +x'); m.box(*g(.78, .95), .9, 1.76, *Z(-.04, .04), 'cwall', '-y +y'); m.box(*g(2.93, 3), .9, 1.76, *Z(-.04, .04), 'cwall', '-y +y')
            m.box(*g(.95, 2.93), .9, .95, *Z(-.03, .06), 'rubber'); m.box(*g(.95, 2.93), 1.72, 1.77, *Z(-.03, .06), 'rubber'); m.box(*g(.95, .99), .95, 1.72, *Z(-.03, .055), 'rubber'); m.box(*g(2.89, 2.93), .95, 1.72, *Z(-.03, .055), 'rubber'); m.box(*g(1.92, 1.96), .95, 1.72, *Z(-.03, .05), 'rubber')
            m.box(*g(.79, 3), 1.77, 2.3, *Z(-.04, .04), 'cwall', '-y +y -x +x'); m.box(*g(.79, 3), 2.14, 2.3, *Z(.04, .3), 'cwall', '+y -x +x')
            m.box(*g(.95, 2.93), 1.84, 2.12, *Z(.04, .07), 'steel')   # 광고판
            for k, (a, b) in enumerate(((1.0, 1.9), (1.96, 2.88))):
                m.box(*g(a, b), 1.87, 2.09, *Z(.07, .075), ['can1', 'can2', 'can3', 'can0'][(k + (sd > 0) * 2 + (e > 0)) % 4]); m.box(*g(a + .06, a + .5), 1.98, 2.04, *Z(.075, .078), 'white'); m.box(*g(a + .06, a + .36), 1.92, 1.95, *Z(.075, .078), 'white')
            m.box(*g(.92, 3), 0, .34, *Z(.02, .36), 'steel2', '-y'); m.box(*g(.92, 3), .06, .26, *Z(.36, .365), 'dark'); m.box(*g(.9, 3), .34, .39, *Z(.02, .56), 'steel'); m.box(*g(.92, 3), .44, .9, *Z(.03, .055), 'steel')
            for i in range(5): a = .93 + i * .415; m.box(*g(a + .01, a + .405), .39, .455, *Z(.1, .55), 'seat2'); m.box(*g(a + .01, a + .405), .5, .88, *Z(.05, .115), 'seat2')
            m.box(*g(.875, .895), .46, 1.25, *Z(.08, .56), 'gpanel'); m.box(*g(.87, .9), 1.25, 1.28, *Z(.04, .6), 'steel'); m.box(*g(.87, .9), .3, .46, *Z(.04, .6), 'steel'); m.cyl((e * .885, .3, sd * (W - .58)), (e * .885, 2.3, sd * (W - .58)), .02, 'steel', 8, caps=False)
            for i in range(6):                                    # 손잡이
                x = e * (.3 + i * .5); z = sd * .85
                m.box(x - .011, x + .011, 1.83, 2.03, z - .006, z + .006, 'can5'); m.box(x - .055, x + .055, 1.8, 1.83, z - .012, z + .012, 'can5'); m.box(x - .045, x + .045, 1.7, 1.722, z - .012, z + .012, 'can5')
                for q in (-.052, .034): m.box(x + q, x + q + .018, 1.7, 1.8, z - .012, z + .012, 'can5')
            m.box(*g(.012, .7), 0, .92, *Z(.02, .07), 'cdoor', '-y'); m.box(*g(.012, .7), 1.66, 1.96, *Z(.02, .07), 'cdoor'); m.box(*g(.012, .16), .92, 1.66, *Z(.02, .07), 'cdoor', '-y +y'); m.box(*g(.56, .7), .92, 1.66, *Z(.02, .07), 'cdoor', '-y +y')
            for a, b, c, d in ((.15, .57, .91, .935), (.15, .57, 1.645, 1.67), (.15, .175, .935, 1.645), (.545, .57, .935, 1.645)): m.box(*g(a, b), c, d, *Z(.015, .076), 'rubber')
            m.box(*g(.24, .48), .55, .67, *Z(.07, .073), 'yellow'); m.box(*g(.7, .79), 0, 2.0, *Z(-.04, .09), 'steel', '-y')
        m.box(-.012, .012, 0, 1.96, *Z(.02, .078), 'rubber'); m.box(-.79, .79, 1.96, 2.3, *Z(-.04, .1), 'cwall', '+y'); m.box(-.7, .7, 2.0, 2.05, *Z(.1, .104), 'olive'); m.box(-.5, .5, 2.08, 2.24, *Z(.1, .13), 'dark'); m.box(-.47, .47, 2.1, 2.22, *Z(.13, .133), 'blue_led'); m.box(-.7, .7, 0, .045, *Z(0, .1), 'yellow', '-y')
        m.cyl((-3, 2.04, sd * .85), (3, 2.04, sd * .85), .018, 'steel', 8, caps=False)
        for x in (-2.4, 0, 2.4): m.cyl((x, 2.04, sd * .85), (x, 2.3, sd * .85), .013, 'steel', 6, caps=False)
    m.box(-3, 3, 2.3, 2.33, -1.95, 1.95, 'cwall', '-x +x +y'); m.box(-3, 3, 2.27, 2.3, -.28, .28, 'panel', '-x +x +y')
    for x in (-1.5, 1.5):
        for z in (-.6, .6): m.box(x - 1.3, x + 1.3, 2.285, 2.3, z - .15, z + .15, 'steel', '+y'); m.box(x - 1.27, x + 1.27, 2.28, 2.285, z - .12, z + .12, 'clight', '+y')
    for i in range(24): x = -2.95 + i * .25; m.box(x, x + .1, 2.267, 2.27, -.2, .2, 'dark', '+y')
    reg(m)
    m = Mod('CabinEnd')                                           # 칸 사이 벽, 가운데가 열림
    for sd in (-1, 1):
        f = side(sd); m.box(-.05, .05, 0, 2.3, *f(.62, 1.95), 'cwall', '-y +y'); m.box(-.06, .06, 0, 1.97, *f(.58, .64), 'steel', '-y'); m.box(-.056, .056, .95, 1.75, *f(.85, 1.25), 'rubber'); m.box(-.058, .058, 1.0, 1.7, *f(.9, 1.2), 'gl2')
    m.box(-.09, .09, .5, .98, .7, .84, 'red'); m.box(-.05, .05, 1.95, 2.3, -.62, .62, 'cwall', '+y'); m.box(-.06, .06, 1.93, 1.98, -.64, .64, 'steel'); reg(m)
    fl = Mod('fl'); mat('floor', 0x8d949a, .5); fl.box(-15, 15, -.02, 0, -1.95, 1.95, 'floor'); fl.done()
    bk = Mod('bk'); bk.box(-15, 15, -.5, 3, 2.4, 2.5, 'black'); bk.box(-15, 15, -.5, 3, -2.5, -2.4, 'black'); bk.done()
    C = [dup(O['Cabin'], i * 6, 0, 0) for i in range(-2, 3)]; world((.6, .65, .7), .15)
    build(O, {'cabin': (['Cabin', 'CabinEnd'], 2048)}, {'CabinEnd': (3, 0, 0)}, C, {}, 'cabin-kit')


{'hall': hall, 'stair': stair, 'street': street, 'cabin': cabin}[ZONE]()
