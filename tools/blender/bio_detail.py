"""맵마다 블렌더에서만 더하는 디테일. build_bio_kits.py가 부른다.
<맵>_skip(m): 게임에서 온 도형 중 새로 만들 것  /  <맵>(g): 더할 것. g['B'] 상자, g['C'] 원통  /  <맵>_lights: (자리, 색, 세기, 크기)
"""
import math, random
R = random.Random(11); PI = math.pi

# ---------- 심야버스 ----------
SEAT = [(2.1, 1), (3.5, 1), (4.9, 1), (8.6, 1), (10, 1), (11.4, 1), (2.1, -1), (3.5, -1), (4.9, -1), (6.3, -1), (7.7, -1), (9.1, -1), (10.5, -1), (11.9, -1)]
def bus_skip(m):
    d = m['dim']; x, y, z = m['ctr']; near = any(abs(x - a) < .5 and z * s > 0 for a, s in SEAT)
    return near and abs(abs(z) - 1.42) < .1 and x < 13 and y < 1.3
bus_lights = [((x, 2.62, z), (.93, 1, .9), 9, .3) for x in (2, 5, 8, 11, 14) for z in (-.62, .62)]
def bus(g):
    B, C = g['B'], g['C']
    for x, s in SEAT:
        z = s * 1.42; c = 0x2f6b56 if int(x * 10) % 3 else 0x6d7d22
        B(.5, .13, .74, x, .47, z, c, 'fabric', bev=.05); B(.13, .74, .72, x - .27, .86, z, c, 'fabric', rot=(0, 0, .1), bev=.055); B(.1, .2, .5, x - .33, 1.27, z, c, 'fabric', rot=(0, 0, .1), bev=.045)
        B(.15, .7, .76, x - .32, .82, z, 0x23282a, 'gloss', rot=(0, 0, .1), bev=.03); B(.54, .06, .78, x, .385, z, 0x23282a, 'gloss', bev=.02)
        C((x - .36, 1.36, z - .24), (x - .36, 1.36, z + .24), .022, 0xd6a81f, 'gloss'); [C((x - .36, 1.36, z + e * .24), (x - .3, 1.2, z + e * .24), .02, 0xd6a81f, 'gloss') for e in (-1, 1)]
        C((x + .02, .02, z - s * .1), (x + .02, .36, z - s * .1), .05, 0x8a9298, 'steel'); B(.3, .03, .4, x, .02, z - s * .1, 0x5a6066, 'steel')
        B(.44, .05, .06, x - .02, .72, z - s * .36, 0x2b312e, 'gloss', bev=.02)
    for s in (-1, 1):
        B(16, .24, .5, 8, 2.6, s * 1.72, 0xc6cbbe, 'gloss', rot=(s * .5, 0, 0), bev=.03)       # 천장 모서리 송풍 덕트
        for i in range(15): x = 1 + i; B(.34, .02, .12, x, 2.5, s * 1.55, 0x22282a, 'metal', rot=(s * .5, 0, 0)); C((x + .4, 2.52, s * 1.55), (x + .4, 2.47, s * 1.53), .045, 0x3a4144, 'gloss')
        B(16, .16, .14, 8, .1, s * 1.84, 0x565d58, 'steel'); [B(.03, .1, .02, .2 + i * .12, .11, s * 1.765, 0x15191a, 'metal') for i in range(130)]
        B(16, .06, .05, 8, 1.09, s * 1.87, 0x1a1f1f, 'gloss', bev=.012); B(16, .06, .05, 8, 2.26, s * 1.87, 0x1a1f1f, 'gloss', bev=.012)
        for i in range(8): x = 1 + i * 2; B(.05, 1.1, .04, x, 1.68, s * 1.88, 0x2b312e, 'gloss'); B(.9, .025, .03, x + .5, 1.9, s * 1.89, 0x3a4144, 'steel')
        for i in range(9): C((i * 1.9 + .4, 2.2, s * .86), (i * 1.9 + .4, 2.68, s * .86), .014, 0xd6a81f, 'gloss')
    for i in range(16): B(.018, .012, 3.0, i + .5, 2.715, 0, 0x5a625c, 'metal')
    B(.9, .1, .7, 6.8, 2.68, 0, 0xaab0a4, 'gloss', bev=.03); [B(.74, .02, .03, 6.8, 2.625, -.24 + i * .08, 0x2a3032, 'metal') for i in range(7)]
    B(.34, .9, .3, 13.35, .45, 1.2, 0x3a4a6a, 'gloss', bev=.03); B(.26, .16, .24, 13.35, .98, 1.2, 0x15181a, 'gloss', bev=.03); B(.18, .1, .01, 13.35, 1.0, 1.075, 0x4adf8a, 'emit3')
    for x in (6.75, 14.1): B(1.3, .02, .1, x, .012, 1.72, 0xd6a81f, 'gloss')

# ---------- 한강 다리 ----------
def bridge(g):
    B, C = g['B'], g['C']; ST, S2 = 0x4d5a40, 0x5f6d4d
    for x in range(-22, 88, 12):
        for s in (-1, 1):
            z = s * 6.25; f = -s
            for o in (-.24, .24): B(.07, 8, .52, x + o, 3.9, z, ST, 'steel')                      # H형 기둥의 날개
            for y in (.7, 7.3):
                B(1.5, 1.2, .05, x, y, z + f * .28, S2, 'steel')
                for i in range(5):
                    for j in range(4): B(.06, .06, .04, x - .56 + i * .28, y - .42 + j * .28, z + f * .315, 0x3a4432, 'steel', bev=.012)
            B(.9, .9, .05, x + 6, 4.0, z + f * .2, S2, 'steel'); [B(.06, .06, .04, x + 6 + a * .3, 4 + b * .3, z + f * .235, 0x3a4432, 'steel') for a in (-1, 0, 1) for b in (-1, 0, 1)]
            for i in range(9): B(.5, .035, .03, x, 1.6 + i * .6, z + f * .24, S2, 'steel', rot=(0, 0, .6 if i % 2 else -.6))
        for o in (-.2, .2): B(.44, .05, 12.9, x, 7.7 + o * 1.25, 0, S2, 'steel')
    for x in range(2, 88, 12):
        for s in (-1, 1): B(.6, .12, .34, x, 6.98, s * 5.6, 0x2a302c, 'steel', bev=.03); C((x, 7.05, s * 5.6), (x, 7.6, s * 6.0), .04, 0x2a302c, 'steel')
    for s in (-1, 1):
        C((-30, .62, s * 5.6), (106, .62, s * 5.6), .05, 0x7a4a2a, 'steel'); C((-30, .5, s * 5.6), (106, .5, s * 5.6), .035, 0x6a7078, 'steel')
        for x in range(-28, 106, 4): B(.12, .3, .1, x, .55, s * 5.62, 0x3a4144, 'steel')
        for x in range(-26, 104, 8): B(.7, .02, .24, x, .125, s * 4.55, 0x1a1e20, 'steel'); B(.03, .03, 1.7, x + 4, .125, s * 5.2, 0x2a2c2a, 'conc')
        for x in range(-20, 100, 10): B(.5, .22, .03, x, 1.02, s * 5.66, 0xb8951f, 'metal'); B(.22, .16, .035, x, 1.02, s * 5.66, 0xa8322a, 'gloss')
    B(4.1, .5, 40.2, 99.8, 17.1, 0, 0x2a3431, 'conc'); [B(.3, 16, .5, 97.5, 8, -18 + i * 6, 0x24302c, 'conc') for i in range(7) if abs(-18 + i * 6) > 3]
bridge_lights = [((94, 3.2, 0), (.6, 1, .85), 260, .6)] + [((x, 6.7, s * 5.2), (1, .5, .18), 90, .3) for x in range(2, 88, 12) for s in (-1, 1) if not ((x // 12) % 3 == 1 and s > 0)]

# ---------- 폐쇄 병동 ----------
lab_lights = [((x, 3.05, 0), (.82, 1, .9), 70, .7) for x in range(3, 62, 6) if (x // 6) % 3 != 2] + [((x, 2.5, s * 3.9), (1, .16, .12), 9, .15) for i, (x, s) in enumerate((5 + i * 5, 1 if i % 2 else -1) for i in range(10)) if i % 3 == 2]
lab_lights += [((x, 1.5, s * 3.5), (1, .16, .1), 16, .4) for x in (49, 53, 57) for s in (-1, 1)]
def lab_skip(m): return m['hex'] == '7b857d'
def lab(g):
    B, C = g['B'], g['C']
    i = 0
    for x in range(0, 62):                                                                       # 천장 타일과 뜯긴 곳
        for k in range(8):
            z = -3.78 + k * 1.08; i += 1; gone = R.random() < .045; lamp = abs(z) < .6 and (x % 6) in (2, 3, 4)
            if lamp: continue
            if gone: C((x + .5, 3.32, z), (x + .5 + R.uniform(-.2, .2), 2.6 + R.random() * .3, z + .1), .016, 0x15181a, 'gloss', 6); continue
            tilt = R.uniform(-.25, .25) if R.random() < .03 else 0; B(.97, .03, 1.05, x + .5, 3.28 - abs(tilt) * .3, z, 0xa2ada2 if R.random() < .85 else 0x7a7a62, 'plaster', rot=(tilt, 0, 0))
    B(62, .06, 8.7, 31, 3.62, 0, 0x15191a, 'metal')
    for s in (-1, 1):
        C((0, 3.08, s * 3.95), (62, 3.08, s * 3.95), .085, 0x8a4038, 'steel', 12); C((0, 3.12, s * 3.68), (62, 3.12, s * 3.68), .05, 0x4a6a72, 'steel', 10)
        for x in range(1, 62, 3): B(.06, .3, .5, x, 3.14, s * 3.86, 0x5a6066, 'steel')
        for x in range(6, 62, 12): C((x + .4, 3.1, s * 4.02), (x + .4, 0, s * 4.12), .045, 0x4a6a72, 'steel'); B(.22, .3, .12, x + .4, 1.5, s * 4.12, 0x5a6066, 'steel', bev=.02)
        B(62, .14, .06, 31, .07, s * 4.19, 0x2b332f, 'gloss'); B(62, .13, .05, 31, .86, s * 4.16, 0x7a5a3a, 'wood', bev=.018); [B(.05, .1, .08, x, .86, s * 4.19, 0x9ba3a9, 'steel') for x in range(1, 62, 2)]
    for i in range(10):
        x = 5 + i * 5; s = 1 if i % 2 else -1; z = s * 4.12
        C((x + .48, .98, z - s * .06), (x + .48, 1.22, z - s * .06), .018, 0xc9ced2, 'steel'); B(1.2, .3, .02, x, .25, z - s * .02, 0x9ba3a9, 'steel'); B(.5, .02, .02, x, 1.6, z - s * .035, 0x2b332f, 'metal'); B(.02, .6, .02, x, 1.6, z - s * .035, 0x2b332f, 'metal')
        for o in (-.84, .84): B(.1, 2.42, .16, x + o, 1.2, s * 4.18, 0x3a4440, 'steel', bev=.02)
        B(1.78, .1, .16, x, 2.4, s * 4.18, 0x3a4440, 'steel', bev=.02)
    for x, s in ((15, -1), (34.5, 1), (52, -1)): B(.9, .5, .04, x, 2.45, s * 4.19, 0x9ba3a9, 'steel'); [B(.8, .03, .03, x, 2.28 + k * .07, s * 4.155, 0x2a3032, 'steel', rot=(.5, 0, 0)) for k in range(6)]
    for k in range(70): x, z = R.uniform(1, 60), R.choice((-1, 1)) * R.uniform(1.5, 3.9); B(.21, .004, .15, x, .016, z, 0xd8dccf, 'plaster', rot=(0, R.random() * 6, 0))
    for x, z, r in ((12, 3.3, .3), (26, -3.4, -.2), (39.5, -3.3, .1)):                             # 의료 카트
        c, s_ = math.cos(r), math.sin(r)
        for y in (.25, .85): B(.8, .04, .5, x, y, z, 0xb4babf, 'steel', rot=(0, r, 0))
        for a in (-.36, .36):
            for b in (-.21, .21): C((x + a * c + b * s_, .03, z - a * s_ + b * c), (x + a * c + b * s_, 1.0, z - a * s_ + b * c), .015, 0xb4babf, 'steel', 6)
        for k in range(5): C((x + R.uniform(-.3, .3), .87, z + R.uniform(-.15, .15)), (x + R.uniform(-.3, .3), .87 + R.uniform(.1, .22), z), .035, R.choice((0x7a3028, 0xd8c890, 0x3a7a8a)), 'gloss', 8)

# ---------- 무너진 거리 ----------
def ruin_skip(m): return m.get('map') or m['hex'] == '1a1816'
WALL = ('4b4a48', '5a524a', '444a4e', '55463e')
ruin_lights = []
def ruin(g):
    B, C = g['B'], g['C']; n = 0
    for m in g['SRC']:
        if m['k'] != 'bake': continue
        if m['hex'] in WALL and m['dim'][1] > 6:
            w, h, _ = m['dim']; x, y, z = m['ctr']; s = 1 if z > 0 else -1; F = z - s * 2.5; f = -s; n += 1; brick = m['hex'] in ('5a524a', '55463e'); cols = max(3, int(w / 2.1)); rows = int((h - 3.4) / 2.3)
            B(w, .34, .34, x, 3.42, F + f * .12, 0x6a655c, 'conc', bev=.03); B(w + .1, .4, .5, x, h - .1, F + f * .1, 0x5a5650, 'conc', bev=.05)
            for o in (-w / 2 + .18, w / 2 - .18): B(.36, h - .3, .22, x + o, h / 2, F + f * .06, 0x5e5850, 'conc', bev=.03)
            for r in range(rows):
                yy = 4.7 + r * 2.3
                if r and not brick: B(w, .16, .2, x, yy - 1.12, F + f * .06, 0x5a554c, 'conc', bev=.02)
                for c in range(cols):
                    xx = x - w / 2 + (c + .5) * w / cols; k = R.random(); W, H = w / cols * .62, 1.35; fire = k < .13; hole = .13 <= k < .2
                    B(W, H, .05, xx, yy, F + f * .02, 0xff7a22 if fire else 0x0a0d12, 'emit2.2' if fire else 'gloss')
                    if fire: ruin_lights.append(((xx, yy - .2, F + f * .7), (1, .42, .1), 130, .4)); B(W * 1.1, 1.0, .02, xx, yy + 1.15, F + f * .02, 0x0a0807, 'conc')
                    if hole:
                        for q in range(9): a = q * .7; B(R.uniform(.2, .45), R.uniform(.2, .4), .24, xx + math.cos(a) * W * .62, yy + math.sin(a) * H * .62, F + f * .06, 0x4a4540, 'rock', rot=(a, a, a))
                        continue
                    for o in (-1, 1): B(.09, H + .1, .16, xx + o * W / 2, yy, F + f * .08, 0x8a867c if brick else 0x3a3e40, 'conc' if brick else 'steel')
                    B(W + .3, .12, .3, xx, yy - H / 2, F + f * .13, 0x7a746a, 'conc', bev=.02); B(W + .16, .12, .18, xx, yy + H / 2, F + f * .08, 0x7a746a, 'conc')
                    if fire: B(.07, H, .09, xx, yy, F + f * .07, 0x0c0a08, 'conc'); B(W, .07, .09, xx, yy + .2, F + f * .07, 0x0c0a08, 'conc'); B(W * .45, H * .5, .03, xx + W * .25, yy - H * .25, F + f * .06, 0x0c0a08, 'conc', rot=(0, 0, .3))
                    if not fire: B(.05, H, .07, xx, yy, F + f * .06, 0x4a4e50, 'steel'); B(W, .05, .07, xx, yy + .1, F + f * .06, 0x4a4e50, 'steel')
                    if k > .86:                                                                       # 난간
                        B(W + .5, .1, .75, xx, yy - H / 2 - .1, F + f * .42, 0x6a655c, 'conc', bev=.02); B(W + .5, .05, .05, xx, yy - .02, F + f * .77, 0x3a2c24, 'steel'); [B(.035, .62, .035, xx - W / 2 - .2 + q * (W + .4) / 7, yy - .33, F + f * .77, 0x3a2c24, 'steel') for q in range(8)]
                    elif k > .74:                                                                     # 실외기
                        B(.8, .58, .34, xx + .1, yy - H / 2 - .42, F + f * .26, 0xa8a89c, 'metal', bev=.03); C((xx - .02, yy - H / 2 - .42, F + f * .43), (xx - .02, yy - H / 2 - .42, F + f * .45), .21, 0x1a1e20, 'metal', 14); C((xx + .45, yy - H / 2 - .3, F + f * .1), (xx + .45, 3.6, F + f * .1), .025, 0x8a8a80, 'gloss', 6)
                    elif k > .64 and not fire: [B(W * 1.15, .2, .05, xx, yy - .4 + q * .36, F + f * .17, 0x6a4a2c, 'wood', rot=(0, 0, R.uniform(-.2, .2))) for q in range(3)]
            C((x + w / 2 - .55, 0, F + f * .14), (x + w / 2 - .55, h, F + f * .14), .07, 0x4a4038, 'steel')
        elif m['hex'] == '1a1816':                                                                # 셔터: 골이 진 철판, 몇 개는 찌그러짐
            w = m['dim'][0]; x, y, z = m['ctr']; s = 1 if z > 0 else -1; f = -s; k = R.random(); lo = 0 if k < .7 else R.uniform(.5, 1.1); c = R.choice((0x7a8482, 0x86705a, 0x5e7480, 0x767a72, 0x4a6a5e))
            B(w, 2.4, .02, x, 1.2, z + s * .02, 0x07080a, 'conc')
            for q in range(int((2.4 - lo) / .11)): yy = 2.36 - q * .11; B(w - .1, .085, .06, x, yy, z + f * (.06 + (.05 * math.sin(q * .5) if .3 < k < .5 else 0)), c, 'steel', rot=(.35, 0, 0))
            for o in (-w / 2, w / 2): B(.14, 2.5, .2, x + o, 1.25, z + f * .06, 0x3a3c3c, 'steel')
            B(w + .3, .18, .5, x, 2.52, z + f * .2, 0x3e403e, 'steel', bev=.03)
    for s in (-1, 1):
        for x in range(-24, 100, 9): B(1.1, .02, .3, x, .03, s * 5.3, 0x15181a, 'steel')
        for x in range(-28, 122, 1): B(.02, .012, 3.4, x, .026, s * 6.9, 0x2a2826, 'conc')
        for z in (5.8, 6.6, 7.4, 8.2): B(160, .012, .02, 45, .026, s * z, 0x2a2826, 'conc')
        for x in (-14, 6, 26, 47, 68, 88):                                                       # 가로등, 몇 개는 꺾임
            b = x in (26, 68); C((x, 0, s * 5.7), (x + (1.2 if b else 0), 5.2, s * 5.7), .09, 0x3a4044, 'steel', 8, .06); C((x + (1.2 if b else 0), 5.2, s * 5.7), (x + (1.9 if b else 0), 5.0 if b else 5.5, s * 4.5), .05, 0x3a4044, 'steel', 6); B(.5, .1, .24, x + (1.9 if b else 0), 4.95 if b else 5.46, s * 4.4, 0x2a2e30, 'steel', bev=.03)
            if not b: ruin_lights.append(((x, 5.2, s * 4.4), (1, .72, .45), 190, .3))

# ---------- 어린이대공원 ----------
LEAF = ('2f4a2a', '3d5a2c', '4a5a34', '3a2c20')
def park_skip(m): return m['hex'] in LEAF
def park(g):
    B, C = g['B'], g['C']
    for s in (-1, 1):
        x = -20
        while x < 128:                                                                           # 화단 울타리와 돌 경계
            if not any(abs(x - a) < 4.6 and s == b for a, b in ((10, -1), (17, 1), (26, -1), (34, 1), (44, -1), (56, 1))) and abs(x - 90) > 2.4 and abs(x - 83) > 5:
                w = R.uniform(1.6, 2.6); B(w, R.uniform(.55, .85), .7, x + w / 2, .3, s * 7.3, R.choice((0x2c4a26, 0x35552a, 0x3f5a2e)), 'grass', bev=.2); x += w + .1
            else: x += 1
        for i in range(74): B(.9, .3, .22, -20 + i * 2 + (s > 0), .16, s * 6.5, R.choice((0x7a766c, 0x8a867c, 0x6a665e)), 'rock', bev=.05)
        for x in (3, 21, 39, 50, 64, 75, 95, 104):                                               # 벤치
            z = s * 5.75
            for k in range(4): B(1.7, .045, .11, x, .47, z - .19 + k * .13, 0x7a5030, 'wood', bev=.012)
            for k in range(3): B(1.7, .11, .04, x, .64 + k * .15, z + s * .27, 0x7a5030, 'wood', bev=.012)
            for o in (-.7, .7): B(.07, .47, .5, x + o, .24, z, 0x2c3034, 'steel'); B(.06, .6, .06, x + o, .72, z + s * .3, 0x2c3034, 'steel')
    for x in range(4, 112, 11):
        for s in (-1, 1):
            if (x + s * 3) % 4 == 3: continue                                                      # 가로등이 없는 자리
            C((x, 0, s * 6.35), (x, .5, s * 6.35), .14, 0x2c3034, 'steel', 8, .07); C((x, 3.75, s * 6.1), (x, 4.0, s * 6.1), .2, 0x2c3034, 'steel', 10, .1)
    for z in (-6.6, 6.6): B(2.5, .5, 2.3, -1.4, .25, z, 0x8a867c, 'conc', bev=.06); B(2.5, .4, 2.3, -1.4, 6.9, z, 0xb89a5a, 'plaster', bev=.08)
    for z in (-5.9, 5.9): B(1.2, .5, 1.2, 70, .25, z, 0x8a867c, 'conc', bev=.05); B(1.15, .3, 1.15, 70, 5.4, z, 0xc04a7a, 'plaster', bev=.05); [B(.92, .22, .92, 70, 1 + k * 1.1, z, 0xf0e6d0, 'plaster') for k in range(4)]
park_lights = [((x, 3.6, s * 5.9), (1, .74, .62), 60, .3) for x in range(4, 112, 11) for s in (-1, 1) if (x + s * 3) % 4 != 3] + [((74 + i * 5, 5, 0), c, 70, 1.) for i, c in enumerate([(1, .8, .4), (1, .45, .6), (.5, .8, 1), (1, .8, .4), (1, .45, .6), (.5, .8, 1), (1, .8, .4)])]

# ---------- 남산타워 ----------
def tower_skip(m): return m['hex'] in ('223420', '2a3c26')
def tower(g):
    B, C = g['B'], g['C']; X = 73.5
    for s in (-1, 1):
        for x in (9, 18, 45, 55):
            z = s * 5.6
            for k in range(4): B(1.7, .045, .11, x, .47, z - .19 + k * .13, 0x7a5030, 'wood', bev=.012)
            for k in range(3): B(1.7, .11, .04, x, .64 + k * .15, z + s * .27, 0x7a5030, 'wood', bev=.012)
            for o in (-.7, .7): B(.07, .47, .5, x + o, .24, z, 0x2c3238, 'steel')
        for i in range(44): B(1.5, .16, .34, -7 + i * 1.8, .1, s * 6.0, 0x8a8f92 if i % 2 else 0x7a7f82, 'conc', bev=.03)
        for x in range(5, 62, 9): C((x, 0, s * 6.1), (x, .5, s * 6.1), .13, 0x2c3238, 'steel', 8, .07); C((x, 3.5, s * 6.0), (x, 3.78, s * 6.0), .2, 0x2c3238, 'steel', 10, .08)
    for k in range(16): a = k / 16 * 2 * PI; C((X + math.cos(a) * 3.08, 4.6, math.sin(a) * 3.08), (X + math.cos(a) * 2.32, 33.4, math.sin(a) * 2.32), .1, 0x9aa0a6, 'conc', 6)
    for i in range(13): z = -6 + i; B(.22, 4.6, .16, X - 1.64, 2.3, z, 0x5a6068, 'steel')
    B(.5, .4, 13.4, X - 1.7, 4.75, 0, 0x8a9096, 'conc', bev=.05)
    for k in range(3): B(1.4 - k * .4, .16, 9 - k, X - 2.6 + k * .3, .08 + k * .16, 0, 0x8a8f92, 'conc', bev=.03)
tower_lights = [((x, 3.4, s * 5.8), (.72, .84, 1), 70, .3) for x in range(5, 62, 9) for s in (-1, 1)] + [((70.5, 2.6, z), (1, .82, .5), 70, .5) for z in (-4.4, 4.4)] + [((66, 1, 0), (.7, .8, 1), 90, 1.), ((68, .5, 5), (.6, .75, 1), 900, .5), ((68, .5, -5), (.6, .75, 1), 900, .5)]
