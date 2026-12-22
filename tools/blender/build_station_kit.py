"""승강장 부품(GLB)을 만드는 Blender 스크립트.

실행: blender -b -P tools/blender/build_station_kit.py -- <출력폴더> [샘플수]
좌표는 게임과 같게 적는다(x 길이, y 높이, z 폭). 조명은 Cycles로 질감에 구워 넣는다.
부품: PsdDoor PsdFixed Train Ceil Bench Vend VendFront Bin Fire
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import *

# ---------- 스크린도어 한 칸 (2.4m, 승강장 쪽이 -z) ----------
def psd(name, door):
    m = Mod(name)
    m.box(-1.27, -1.13, 0, 2.25, -.1, .09, 'steel', '-y +y')
    m.box(-1.215, -1.185, .1, 2.2, -.108, -.1, 'dark', '+z')
    m.box(-1.2, 1.2, 0, .035, -.14, .1, 'steel2', '-y -x +x'); m.box(-1.2, 1.2, -.06, -.02, .1, .56, 'rubber', '-y -x +x')
    m.box(-1.2, 1.2, 2.25, 2.78, -.17, .1, 'panel', '+y -x +x')                      # 헤더
    m.box(-1.2, 1.2, 2.27, 2.35, -.178, -.17, 'olive', '+z -x +x')
    m.box(-1.2, 1.2, 2.735, 2.75, -.174, -.17, 'dark', '+z -x +x')
    m.box(-1.2, 1.2, 2.78, 3.32, -.07, .1, 'steel2', '+y -y -x +x')
    m.box(-1.204, -1.196, 2.35, 2.735, -.1735, -.17, 'dark', '+z')
    for x in (-.4, .4): m.box(x - .005, x + .005, 2.8, 3.3, -.073, -.07, 'dark', '+z')
    if door:
        m.box(-.42, .42, 2.43, 2.66, -.18, -.17, 'dark', '+z'); m.box(-.38, .1, 2.5, 2.59, -.183, -.18, 'amber', '+z'); m.box(.2, .32, 2.5, 2.59, -.183, -.18, 'green_led', '+z')
        for sd in (-1, 1):
            f = lambda a, b: (min(a * sd, b * sd), max(a * sd, b * sd))
            m.box(*f(.012, .07), .05, 2.2, -.065, .03, 'steel'); m.box(*f(.98, 1.04), .05, 2.2, -.065, .03, 'steel')
            m.box(*f(.07, .98), 2.12, 2.2, -.06, .03, 'steel', '-x +x'); m.box(*f(.07, .98), .05, .32, -.06, .03, 'steel', '-x +x')
            m.box(*f(.12, .93), .11, .26, -.064, -.06, 'steel2', '+z')
            m.box(*f(.095, .125), .95, 1.35, -.095, -.065, 'dark')                      # 손잡이
            m.box(*f(.3, .75), 1.44, 1.52, -.05, -.035, 'yellow'); 
            m.box(*f(1.04, 1.13), .03, 2.25, -.05, .03, 'steel2', '-x +x' if False else '')
        m.box(-.012, .012, .05, 2.2, -.05, .02, 'rubber')
    else:
        for a, b in ((-1.13, -1.07), (1.07, 1.13)): m.box(a, b, .03, 2.25, -.06, .03, 'steel')
        m.box(-1.07, 1.07, 2.17, 2.25, -.06, .03, 'steel', '-x +x'); m.box(-1.07, 1.07, .03, .5, -.06, .03, 'panel', '-x +x')
        m.box(-1.07, 1.07, .5, .54, -.075, .03, 'steel', '-x +x'); m.box(-1.0, 1.0, .1, .16, -.064, -.06, 'olive', '+z')
        m.box(-.02, .02, .54, 2.17, -.055, .03, 'steel'); m.box(-1.02, -.07, 1.46, 1.5, -.05, -.035, 'yellow'); m.box(.07, 1.02, 1.46, 1.5, -.05, -.035, 'yellow')
    return m.done()

# ---------- 열차 옆면 4.8m (문 1개 + 창 2개, 안쪽까지) ----------
def train():
    m = Mod('Train'); H = 2.95
    for sd in (-1, 1):
        f = lambda a, b: (min(a * sd, b * sd), max(a * sd, b * sd))
        m.box(*f(.72, 2.4), -.1, .92, 0, .07, 'steel', '-y'); m.box(*f(.72, 2.4), 1.88, H, 0, .07, 'steel', '+y')
        m.box(*f(.72, .98), .92, 1.88, 0, .07, 'steel', '-y +y'); m.box(*f(2.12, 2.4), .92, 1.88, 0, .07, 'steel', '-y +y')
        m.box(*f(.72, 2.4), .66, .82, -.006, 0, 'olive', '+z'); m.box(*f(.72, 2.4), 2.12, 2.17, -.006, 0, 'olive', '+z')
        for y in (.18, .3): m.box(*f(.74, 2.4), y, y + .02, -.008, 0, 'steel2', '+z')
        for a, b, c, d in ((.96, 2.14, .9, .93), (.96, 2.14, 1.87, 1.9)): m.box(*f(a, b), c, d, -.008, .075, 'rubber')
        for a, b in ((.96, .99), (2.11, 2.14)): m.box(*f(a, b), .93, 1.87, -.008, .075, 'rubber')
        # 문짝
        m.box(*f(.01, .7), 0, .85, .035, .075, 'panel', '-y'); m.box(*f(.01, .7), 1.8, 2.05, .035, .075, 'panel', '+y')
        m.box(*f(.01, .14), .85, 1.8, .035, .075, 'panel', '-y +y'); m.box(*f(.57, .7), .85, 1.8, .035, .075, 'panel', '-y +y')
        for a, b, c, d in ((.13, .58, .84, .86), (.13, .58, 1.79, 1.81), (.13, .15, .86, 1.79), (.56, .58, .86, 1.79)): m.box(*f(a, b), c, d, .028, .078, 'rubber')
        m.box(*f(.7, .73), 0, 2.08, -.004, .08, 'rubber', '-y')
        # 안쪽: 의자, 봉, 손잡이
        m.box(*f(.85, 2.4), .36, .46, 2.15, 2.66, 'seat'); m.box(*f(.85, 2.4), .46, .95, 2.58, 2.68, 'seat', '-y +z')
        m.box(*f(.85, 2.4), .0, .36, 2.35, 2.68, 'steel2', '+y +z -y')
        m.box(*f(.9, 2.2), 1.05, 1.8, 2.684, 2.7, 'black', '+z'); m.box(*f(.85, 2.4), 1.93, 1.97, 2.35, 2.6, 'steel')
        m.cyl((sd * .82, 0, 2.2), (sd * .82, 2.25, 2.2), .018, 'steel', 6, caps=False); m.cyl((sd * .82, .3, .35), (sd * .82, 2.25, .35), .018, 'steel', 6, caps=False)
        for zz in (.8, 1.9):
            m.cyl((min(0, sd * 2.4), 2.05, zz), (max(0, sd * 2.4), 2.05, zz), .014, 'steel', 6, caps=False)
            for x in (.5, 1.1, 1.7, 2.25): m.box(sd * x - .012, sd * x + .012, 1.86, 2.05, zz - .008, zz + .008, 'white'); m.box(sd * x - .05, sd * x + .05, 1.76, 1.86, zz - .012, zz + .012, 'white')
        m.box(*f(.85, 2.35), 2.02, 2.24, 2.64, 2.69, 'can%d' % (1 if sd > 0 else 3), '+z')
    m.box(-.73, .73, 2.05, 2.08, -.004, .08, 'rubber'); m.box(-.72, .72, 2.08, H, 0, .07, 'steel', '-y +y -x +x'); m.box(-.012, .012, 0, 2.05, .03, .08, 'rubber', '-y')
    m.box(-.09, .09, 2.13, 2.19, -.02, 0, 'amber', '+z')
    m.box(-2.4, 2.4, H, 3.12, .06, .3, 'steel2', '-x +x +z'); m.box(-2.4, 2.4, -.35, -.1, .1, .3, 'dark', '-x +x -y +z')
    m.box(-2.4, 2.4, -.04, 0, .07, 2.7, 'tfloor', '-x +x -y +z -z'); m.box(-2.4, 2.4, 0, 2.3, 2.69, 2.72, 'panel', '-x +x +y -y +z')
    m.box(-2.4, 2.4, 2.3, 2.34, .07, 2.7, 'white', '-x +x +y +z -z'); m.box(-2.4, 2.4, 2.27, 2.3, 1.25, 1.5, 'warm', '-x +x +y')
    return m.done()

# ---------- 천장 4m (폭 10m) ----------
def ceil():
    m = Mod('Ceil'); Y = 3.3; g = .012
    def strip(z0, z1, k):
        w = (z1 - z0) / k
        for i in range(k): m.box(-2, 2, Y, Y + .05, z0 + i * w + g, z0 + (i + 1) * w - g, 'ceil', '-x +x +y')
    strip(-5, -2.85, 4); strip(-2.35, -1.0, 3); strip(.8, 1.95, 2); strip(2.45, 5, 5)
    m.box(-2, 2, Y + .05, Y + .06, -5, -1.0, 'black', '-x +x +y'); m.box(-2, 2, Y + .05, Y + .06, .8, 5, 'black', '-x +x +y')
    for x in (-1, 1): 
        for a, b in ((-5, -2.85), (-2.35, -1.0), (.8, 1.95), (2.45, 5)): m.box(x - .006, x + .006, Y - .002, Y, a, b, 'dark', '+y')
    for zc in (-2.6, 2.2):                                                          # 매입 조명
        m.box(-2, 2, Y - .015, Y + .05, zc - .25, zc - .2, 'steel', '-x +x +y'); m.box(-2, 2, Y - .015, Y + .05, zc + .2, zc + .25, 'steel', '-x +x +y')
        m.box(-2, 2, Y + .045, Y + .05, zc - .2, zc + .2, 'white', '-x +x +y'); m.box(-1.55, 1.55, Y + .0, Y + .04, zc - .12, zc + .12, 'light', '+y')
    a, b, T = -1.0, .8, 4.05                                                         # 열린 천장: 배관
    m.box(-2, 2, T, T + .02, a, b, 'black', '-x +x +y')
    m.box(-2, 2, Y - .02, T, a - .03, a, 'steel2', '-x +x +y'); m.box(-2, 2, Y - .02, T, b, b + .03, 'steel2', '-x +x +y')
    m.cyl((-2, 3.72, -.55), (2, 3.72, -.55), .24, 'duct', 14, caps=False)
    for x in (-1.9, -.65, .65): m.cyl((x, 3.72, -.55), (x + .06, 3.72, -.55), .262, 'steel2', 14, caps=True)
    m.cyl((-2, 3.58, .02), (2, 3.58, .02), .05, 'red', 8, caps=False); m.cyl((-2, 3.62, .2), (2, 3.62, .2), .035, 'steel', 8, caps=False)
    m.box(-2, 2, 3.6, 3.62, .36, .7, 'steel2', '-x +x'); m.box(-2, 2, 3.62, 3.7, .36, .375, 'steel2', '-x +x'); m.box(-2, 2, 3.62, 3.7, .685, .7, 'steel2', '-x +x')
    for z, c in ((.43, 'rubber'), (.5, 'olive'), (.57, 'rubber'), (.63, 'dark')): m.cyl((-2, 3.645, z), (2, 3.645, z), .024, c, 6, caps=False)
    for x in (-1.3, 1.3): m.box(x - .04, x + .04, 3.34, 3.42, a, b, 'dark', '-z +z')
    for x in (-.02,): m.cyl((x, 3.58, .02), (x, 3.36, .02), .018, 'red', 6); m.cyl((x, 3.36, .02), (x, 3.345, .02), .05, 'steel', 8)
    m.cyl((0, Y, -1.65), (0, Y - .018, -1.65), .13, 'white', 16); m.cyl((0, Y - .018, -1.65), (0, Y - .022, -1.65), .1, 'dark', 16)   # 스피커
    m.cyl((1.2, Y, 3.6), (1.2, Y - .05, 3.6), .09, 'white', 14); m.cyl((1.2, Y - .05, 3.6), (1.2, Y - .1, 3.6), .065, 'black', 12, r2=.03)  # CCTV
    return m.done()

# ---------- 소품 ----------
def bench():
    m = Mod('Bench')
    for i in range(4): m.box(-1.1, 1.1, .44, .475, -.25 + i * .125, -.25 + i * .125 + .108, 'wood')
    for i in range(3): m.box(-1.1, 1.1, .6 + i * .15, .6 + i * .15 + .125, .27 + i * .012, .3 + i * .012, 'wood')
    for x in (-.95, 0, .95):
        m.box(x - .03, x + .03, .4, .44, -.24, .3, 'steel2'); m.box(x - .03, x + .03, .4, 1.02, .3, .34, 'steel2')
    for x in (-.95, .95):
        m.box(x - .035, x + .035, .03, .4, -.06, .02, 'steel2'); m.box(x - .05, x + .05, 0, .03, -.24, .28, 'dark')
    for x in (-1.06, -.36, .36, 1.06): m.box(x - .018, x + .018, .475, .68, -.2, -.17, 'steel'); m.box(x - .022, x + .022, .68, .71, -.22, .29, 'steel')
    return m.done()
def vend():
    m = Mod('Vend'); h = .975; F = -.35
    m.box(-.525, .525, -h + .07, h, -.28, .35, 'white', '-z'); m.box(-.5, .5, -h, -h + .07, -.3, .33, 'dark')
    m.box(-.525, -.46, -h + .07, h, F, -.28, 'white', '+z'); m.box(.46, .525, -h + .07, h, F, -.28, 'white', '+z')
    m.box(-.46, .46, h - .16, h, F, -.28, 'white', '+z -x +x'); m.box(-.46, .46, -h + .07, -h + .16, F, -.28, 'white', '+z -x +x')
    m.box(-.46, .46, -h + .16, h - .16, -.29, -.28, 'dark', '+z')
    for y in (-.4, -.32, -.24): m.box(-.527, -.525, y, y + .03, -.1, .2, 'dark', '+x'); m.box(.525, .527, y, y + .03, -.1, .2, 'dark', '-x')
    return m.done()
def vendfront():
    m = Mod('VendFront'); h = .975
    m.box(-.45, .45, -.02, .8, -.30, -.292, 'disp', '+z')
    for r in range(3):
        y = .53 - r * .26
        m.box(-.45, .45, y - .035, y - .005, -.35, -.3, 'steel', '+z')
        for c in range(7):
            x = -.375 + c * .125; k = 'can%d' % ((c * 5 + r * 2) % 6)
            m.cyl((x, y - .005, -.325), (x, y + .15, -.325), .036, k, 10); m.cyl((x, y + .15, -.325), (x, y + .175, -.325), .028, 'steel', 8)
            m.box(x - .03, x + .03, y - .03, y - .012, -.353, -.35, 'green_led' if (c + r) % 4 else 'can0', '+z')
    m.box(-.46, .46, -.09, -.02, -.352, -.29, 'steel2'); m.box(-.46, .46, -.81, -.09, -.345, -.29, 'panel', '+z')
    m.box(-.4, .1, -.72, -.5, -.35, -.345, 'steel2', '+z'); m.box(-.37, .07, -.69, -.53, -.353, -.35, 'black', '+z')
    m.box(.2, .4, -.36, -.16, -.352, -.345, 'dark', '+z'); m.box(.22, .38, -.24, -.18, -.355, -.352, 'amber', '+z'); m.box(.28, .32, -.33, -.27, -.356, -.352, 'steel', '+z')
    m.box(.2, .4, -.7, -.55, -.35, -.345, 'steel2', '+z'); m.box(.23, .37, -.68, -.58, -.353, -.35, 'black', '+z'); m.box(-.4, .1, -.36, -.18, -.349, -.345, 'can1', '+z')
    return m.done()
def bin_():
    m = Mod('Bin')
    m.cyl((0, -.4, 0), (0, -.35, 0), .2, 'dark', 20); m.cyl((0, -.35, 0), (0, .25, 0), .2, 'steel', 20, r2=.22, caps=False)
    m.cyl((0, .25, 0), (0, .29, 0), .232, 'steel2', 20); m.cyl((0, .29, 0), (0, .4, 0), .222, 'steel', 20, r2=.13, caps=True)
    m.cyl((0, .4, 0), (0, .405, 0), .1, 'black', 16); m.cyl((0, .02, 0), (0, .09, 0), .2145, 'olive', 20, r2=.217, caps=False)
    return m.done()
def fire():
    m = Mod('Fire')
    m.box(-.17, .17, -.31, .31, -.07, .09, 'red'); m.box(-.14, .14, -.28, .12, -.078, -.07, 'white', '+z'); m.box(-.115, .115, -.255, .095, -.082, -.078, 'black', '+z')
    m.cyl((0, -.23, -.09), (0, .0, -.09), .055, 'red', 12); m.cyl((0, .0, -.09), (0, .03, -.09), .055, 'red', 12, r2=.02); m.box(-.03, .05, .03, .055, -.105, -.08, 'dark'); m.box(-.056, .056, -.15, -.09, -.147, -.143, 'white', '+z')
    m.cyl((0, .21, -.07), (0, .21, -.095), .05, 'white', 14); m.cyl((0, .21, -.095), (0, .21, -.105), .032, 'red', 12); m.box(.09, .13, .19, .23, -.08, -.07, 'green_led', '+z')
    return m.done()

O = {'PsdDoor': psd('PsdDoor', True), 'PsdFixed': psd('PsdFixed', False), 'Train': train(), 'Ceil': ceil(),
     'Bench': bench(), 'Vend': vend(), 'VendFront': vendfront(), 'Bin': bin_(), 'Fire': fire()}

# ---------- 굽기용 승강장 ----------
fl = Mod('floor_ctx'); mat('floor', 0xaeb1ac, .5); fl.box(-14, 14, -.02, 0, -5, 5, 'floor'); fl.done()
bk = Mod('tun_ctx'); bk.box(-14, 14, -.5, 4, 8.6, 8.7, 'black'); bk.box(-14, 14, -.5, 4, -8.7, -8.6, 'black'); bk.done()
C = []
for sd in (1, -1):
    r = 0 if sd > 0 else math.pi
    C += [dup(O['PsdDoor' if i % 2 == 0 else 'PsdFixed'], i * 2.4, 0, sd * 5, r) for i in range(-4, 5)] + [dup(O['Train'], i * 4.8, 0, sd * 5.6, r) for i in range(-2, 3)]
C += [dup(O['Ceil'], i * 4, 0, 0) for i in range(-3, 4)]
world((.55, .62, .7), .22)
build(O, {'psd': (['PsdDoor', 'PsdFixed'], 1024), 'train': (['Train'], 2048), 'ceil': (['Ceil'], 1024), 'props': (['Bench', 'Vend', 'VendFront', 'Bin', 'Fire'], 1024)},
      {'PsdDoor': (0, 0, 5), 'PsdFixed': (2.4, 0, 5), 'Train': (0, 0, 5.6), 'Bench': (0, 0, 1.1), 'Vend': (0, .98, 1.1), 'VendFront': (0, .98, 1.1), 'Bin': (0, .4, 1.1), 'Fire': (1.2, .95, 4.83)},
      C, {'Vend': ['VendFront'], 'VendFront': ['Vend']}, 'station-kit')
