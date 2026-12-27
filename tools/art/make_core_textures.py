"""4막 함교와 자판기에 쓰는 그림을 만든다.
사용: python tools/art/make_core_textures.py <world-atlas/land-50m.json> <저장 폴더>
필요: numpy, pillow. 해안선은 Natural Earth(공개 자료), 나머지는 모두 여기서 계산해 그린다.
"""
import json, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SRC, OUT = sys.argv[1:3]; ONLY = set(sys.argv[3:]); R = np.random.default_rng(7)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(shape, cells, wrap=True):
    """부드러운 격자 잡음 (가로로 이어짐)"""
    h, w = shape; ch, cw = cells; g = R.random((ch + 2, cw + 1)).astype(np.float32); g[:, -1] = g[:, 0]
    y = np.linspace(0, ch, h, endpoint=False, dtype=np.float32); x = np.linspace(0, cw, w, endpoint=False, dtype=np.float32)
    i, j = y.astype(int), x.astype(int); f, k = y - i, x - j; f = f * f * (3 - 2 * f); k = k * k * (3 - 2 * k); f = f[:, None]
    A = g[i][:, j] * (1 - k) + g[i][:, j + 1] * k; B = g[i + 1][:, j] * (1 - k) + g[i + 1][:, j + 1] * k
    return A * (1 - f) + B * f
def fbm(shape, base, oct=6, gain=.55):
    v = 0; a = 1; t = 0
    for o in range(oct): v = v + noise(shape, (base[0] << o, base[1] << o)) * a; t += a; a *= gain
    return v / t
def lerp(a, b, t): return a + (np.asarray(b, np.float32) - a) * t[..., None]
def save(n, a, q=82, **k):
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im.save(os.path.join(OUT, n), quality=q, method=6, **k); print(n, im.size, os.path.getsize(os.path.join(OUT, n)) // 1024, 'KB')
def want(n): return not ONLY or n in ONLY

if want('earth'):
    T = json.load(open(SRC)); sc, tr = T['transform']['scale'], T['transform']['translate']; arcs = []
    for a in T['arcs']:
        p = np.cumsum(np.array(a), 0) * sc + tr; arcs.append(p)
    W, H = 4096, 2048; im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    def ring(r):
        P = []
        for i in r: q = arcs[i] if i >= 0 else arcs[~i][::-1]; P.extend(q[1:] if P else q)
        Q = [P[0]]; o = 0  # 날짜 변경선을 넘는 곳은 이어서 편다
        for a, b in zip(P, P[1:]): o += -360 if b[0] - a[0] > 180 else 360 if b[0] - a[0] < -180 else 0; Q.append((b[0] + o, b[1]))
        if abs(o) > 180: Q += [(Q[-1][0], -91), (Q[0][0], -91)]
        return [((x + 180) / 360 * W, (90 - y) / 180 * H) for x, y in Q]
    def draw(p, v):
        for k in (-W, 0, W): d.polygon([(x + k, y) for x, y in p], fill=v)
    for g in T['objects']['land']['geometries']:
        for poly in (g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]):
            draw(ring(poly[0]), 255)
            for h in poly[1:]: draw(ring(h), 0)
    W, H = 2048, 1024; blur = lambda r: np.asarray(im.filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.LANCZOS), np.float32) / 255
    L = blur(1); near = blur(26); lat = np.linspace(90, -90, H, dtype=np.float32)[:, None] * np.ones((1, W), np.float32); al = abs(lat)
    n = fbm((H, W), (6, 12)); n2 = fbm((H, W), (14, 28)); lon = np.linspace(-180, 180, W, dtype=np.float32)[None] * np.ones((H, 1), np.float32)
    sea = np.zeros((H, W, 3), np.float32) + np.array([.012, .055, .17]); sea = lerp(sea, [.03, .19, .36], np.clip(near * 1.5, 0, 1) ** 1.3); sea *= (.86 + .28 * n)[..., None]
    dry = np.exp(-((al - 24) / 11) ** 2) * sm(.36, .6, n2 + .12); cold = sm(50, 66, al + (n - .5) * 16); ice = sm(66, 76, al + (n - .5) * 14)
    # 사막은 북아프리카, 아라비아, 중앙아시아, 호주 쪽에 모은다
    box = lambda x0, x1, y0, y1, s=6: sm(x0 - s, x0 + s, lon) * sm(x1 + s, x1 - s, lon) * sm(y0 - s, y0 + s, lat) * sm(y1 + s, y1 - s, lat)
    des = np.clip(box(-14, 56, 16, 32) + box(56, 108, 36, 46) * .8 + box(118, 142, -30, -20) + box(-116, -102, 26, 38) * .6 + box(14, 24, -28, -20) * .7, 0, 1); des = np.clip(des * (.55 + n2 * .9), 0, 1)
    land = np.zeros((H, W, 3), np.float32) + np.array([.10, .22, .085]); land = lerp(land, [.24, .28, .13], sm(.45, .72, n)); land = lerp(land, [.055, .16, .06], np.exp(-(al / 13) ** 2) * .9)
    land = lerp(land, [.62, .47, .28], np.clip(des + dry * .12, 0, 1)); land = lerp(land, [.30, .32, .26], cold * .8); land = lerp(land, [.88, .92, .96], np.maximum(ice, sm(.8, .95, near) * box(-58, -22, 62, 84)))
    gx = np.roll(n2, 2, 1) - np.roll(n2, -2, 1) + np.roll(n2, 2, 0) - np.roll(n2, -2, 0); land *= (1 + np.clip(gx * 5, -.35, .35))[..., None]
    c = sea + (land - sea) * L[..., None]; c = lerp(c, [.86, .91, .95], sm(75, 84, al + (n2 - .5) * 10) * (1 - L * .2) * (lat > 0))
    # 구름: 잡음을 비틀어 소용돌이와 띠를 만든다
    q = fbm((H, W), (5, 9), 7, .6); wx = (fbm((H, W), (4, 8), 4) - .5) * 240; wy = (fbm((H, W), (4, 8), 4) - .5) * 130; Y, X = np.mgrid[0:H, 0:W]; q = q[np.clip(Y + wy, 0, H - 1).astype(int), (X + wx).astype(int) % W]
    band = .06 * np.cos(np.radians(lat * 6)) + .05 * np.exp(-((al - 52) / 12) ** 2); cl = sm(.52, .8, q + band) * .9
    sh = np.roll(np.roll(cl, 5, 1), 4, 0); c *= (1 - .45 * sh * (1 - cl))[..., None]; c = lerp(c, [.95, .97, 1.], cl); save('core-earth.webp', np.clip(c, 0, 1) ** .72, 80)
    # 밤 불빛: 해안과 온대 땅에 도시를 뿌린다
    lights = np.zeros((H, W), np.float32); pw = L * (1 - des) * (1 - cold) * sm(62, 50, al) * (.25 + near) * (n2 > .5); pw *= .35 + 2.2 * (box(66, 92, 8, 30) + box(104, 142, 22, 42) + box(-8, 40, 38, 56) + box(-96, -70, 28, 46)); p = (pw / pw.sum()).ravel()
    for i in R.choice(H * W, 5200, p=p, replace=False): lights[i // W, i % W] += R.random() ** 3 * 5 + .5
    for (x, y, v) in ((126.98, 37.55, 46), (129.07, 35.17, 16), (139.7, 35.7, 40), (135.5, 34.7, 24), (116.4, 39.9, 26), (121.4, 31.2, 30), (114.1, 22.4, 24)): lights[int((90 - y) / 180 * H), int((x + 180) / 360 * W)] += v
    Z = Image.fromarray(np.clip(lights * 26, 0, 255).astype(np.uint8)); a = np.asarray(Z.filter(ImageFilter.GaussianBlur(.8)), np.float32) + np.asarray(Image.fromarray(np.clip(lights * 60, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.6)), np.float32) * 1.6
    a = np.clip(a / 150, 0, 1) * (1 - cl * .7); save('core-lights.webp', np.stack([a, a * .78, a * .45], -1), 74)

if want('floor'):
    N = 4096; RR = 24.6; y, x = np.mgrid[0:N, 0:N].astype(np.float32); x = (x + .5) / N * 2 - 1; y = (y + .5) / N * 2 - 1; x *= RR; y *= RR; r = np.hypot(x, y); a = (np.arctan2(y, x) / (2 * np.pi)) % 1
    E = [0, 2.3, 5.2, 8.4, 12, 16, 20.2, 24.6]; C = [1, 8, 16, 16, 24, 32, 40]; H1 = R.random(4096).astype(np.float32); H2 = R.random(4096).astype(np.float32)
    k = np.clip(np.digitize(r, E) - 1, 0, 6); e0 = np.take(E, k).astype(np.float32); e1 = np.take(E, k + 1).astype(np.float32); cn = np.take(C, k); u = a * cn; ci = u.astype(np.int32); fu = u - ci; idd = (k * 97 + ci * 13) % 4096
    arc = 2 * np.pi * r / cn; da = np.minimum(fu, 1 - fu) * arc; da[k == 0] = 9; dr = np.minimum(r - e0, e1 - r); dr[k == 0] = (e1 - r)[k == 0]; d = np.minimum(da, dr); kind = H1[idd]; glass = ((kind < .45) & (k >= 3) & (k <= 5)) | ((k == 2) & (ci % 4 != 1)) | (k <= 1)
    # 큰 판 안을 다시 나눈다
    sub = (kind > .58) & (k >= 1); v = (r - e0) / (e1 - e0); u2 = fu * np.where(kind > .8, 3, 2); v2 = v * 2; f2 = np.minimum(np.minimum(u2 % 1, 1 - u2 % 1) * arc / 2.5, np.minimum(v2 % 1, 1 - v2 % 1) * (e1 - e0) / 2); d2 = np.where(sub, f2, 9); si = (idd + u2.astype(np.int32) * 5 + v2.astype(np.int32) * 11) % 4096
    n = np.asarray(Image.fromarray((fbm((1024, 1024), (8, 8), 6) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255; g = R.normal(0, 1, (N, N)).astype(np.float32); st = np.asarray(Image.fromarray(np.clip(g * 40 + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255
    b = .20 + .075 * H2[idd] + np.where(sub, .05 * (H2[si] - .5), 0) + (n - .5) * .13 + (st - .5) * .16; c = np.stack([b * .92, b * .90, b * 1.16], -1)
    edge = sm(.10, .05, d) * sm(.028, .045, d); wear = sm(.5, .66, n) * sm(.2, .04, d); c += (edge * .17 + wear * .09)[..., None]; c *= (1 - .78 * sm(.034, .018, d))[..., None]; c *= (1 - .6 * sm(.022, .01, d2))[..., None]; c += (sm(.055, .03, d2) * sm(.018, .028, d2) * .07)[..., None]
    # 나사
    pr = np.minimum(abs(np.minimum(fu, 1 - fu) * arc - .2), 9); q = np.hypot(np.minimum(fu, 1 - fu) * arc - .2, dr - .2); bolt = sm(.055, .04, q) * (k > 0) * ~glass; c = c * (1 - .5 * sm(.075, .055, q) * (k > 0) * ~glass)[..., None] + (bolt * .16)[..., None]
    al = np.ones((N, N), np.float32); gi = sm(.16, .2, d) * glass; al -= gi * .84; fr = sm(.2, .165, d) * sm(.1, .13, d) * glass; c += (fr * .12)[..., None]; streak = sm(.46, .5, (x * .7 + y * .7 + 40) * .32 % 1) * sm(.6, .55, (x * .7 + y * .7 + 40) * .32 % 1); c = np.where(gi[..., None] > .5, np.stack([.32 + streak * .4, .42 + streak * .4, .62 + streak * .35], -1), c); al += gi * streak * .1
    # 가장자리에서 기어드는 살
    rn = abs(n * 2 - 1); vein = sm(.07, .0, rn) ; cr = np.clip(sm(15.5, 23.5, r + (n - .5) * 13), 0, 1); fl = np.stack([.30 + .16 * n, .07 + .05 * n, .17 + .08 * n], -1); fl += (vein * .16)[..., None] * np.array([1, .25, .5]); m = np.clip(cr * 1.25 - .12, 0, 1) * sm(.28, .5, n + cr * .3); c = c * (1 - m[..., None]) + fl * m[..., None]; al = np.maximum(al, m); c *= (1 - .3 * sm(20, 24.6, r))[..., None]
    A = np.concatenate([np.clip(c, 0, 1), al[..., None]], -1); im = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS); save('core-floor.webp', im, 80, alpha_quality=80)
    # 빛나는 이음새
    s = np.zeros((N, N), np.float32); line = lambda q, w: sm(w, w * .35, q) + .35 * sm(w * 5, 0, q) ** 2
    for q in (8.4, 16.0, 2.3): s = np.maximum(s, line(abs(r - q), .055))
    sp = abs((a * 16 + .0) % 1 - .5); sp = (.5 - sp) * 2 * np.pi * r / 16; s = np.maximum(s, line(sp, .045) * ((r > 8.4) & (r < 16)) * (np.floor(a * 16 + .5) % 2 == 0)); s = np.maximum(s, line(abs(abs(y) - 5.9), .04) * (abs(x) < 21) * .8)
    s *= (1 - m); im = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).convert('RGB'); save('core-floor-e.webp', im, 72)

F = lambda z: ImageFont.truetype('C:/Windows/Fonts/consola.ttf', z)
if want('wall'):
    S = 2; W, H = 1024 * S, 512 * S; im = Image.new('RGB', (W, H), (20, 16, 30)); d = ImageDraw.Draw(im); q = lambda *v: [int(i * S) for i in v]; rr = R.random
    for i in range(8):
        x = i * 128; c = 24 + int(rr() * 14); d.rounded_rectangle(q(x + 3, 70, x + 125, 470), 8 * S, fill=(c + 6, c, c + 20), outline=(c + 40, c + 34, c + 62), width=2 * S); d.line(q(x + 8, 74, x + 120, 74), fill=(c + 70, c + 62, c + 96), width=S)
        for (a, b) in ((10, 82), (118, 82), (10, 458), (118, 458)): d.ellipse(q(x + a - 3, b - 3, x + a + 3, b + 3), fill=(90, 82, 110), outline=(12, 10, 18))
    for (x, y, w, h, c) in ((18, 120, 220, 128, (90, 200, 255)), (398, 104, 226, 168, (200, 130, 255)), (782, 128, 218, 116, (255, 90, 130))):
        d.rounded_rectangle(q(x - 9, y - 9, x + w + 9, y + h + 9), 10 * S, fill=(9, 8, 14), outline=(98, 88, 124), width=3 * S); d.rectangle(q(x, y, x + w, y + h), fill=tuple(v // 9 for v in c))
        for j in range(0, h, 12): d.line(q(x, y + j, x + w, y + j), fill=tuple(v // 6 for v in c), width=1)
        if x < 200:
            P = [(x + t, y + h / 2 + 34 * np.sin(t * .11) * np.exp(-((t - 110) / 60) ** 2) + 8 * np.sin(t * .4)) for t in range(0, w, 2)]; d.line([(a * S, b * S) for a, b in P], fill=c, width=3 * S)
        elif x < 700:
            for t in (62, 44, 26, 8): d.ellipse(q(x + w / 2 - t, y + h / 2 - t, x + w / 2 + t, y + h / 2 + t), outline=c, width=2 * S)
            d.line(q(x + 20, y + h / 2, x + w - 20, y + h / 2), fill=c, width=S); d.line(q(x + w / 2, y + 12, x + w / 2, y + h - 12), fill=c, width=S); d.pieslice(q(x + w / 2 - 62, y + h / 2 - 62, x + w / 2 + 62, y + h / 2 + 62), 290, 330, fill=tuple(int(v * .55) for v in c))
        else:
            for t in range(12): b = 14 + rr() * 74; d.rectangle(q(x + 12 + t * 17, y + h - 10 - b, x + 23 + t * 17, y + h - 10), fill=c)
    for i in range(3):
        x = 256 + i * 384 if i < 2 else 660
        for j in range(5):
            for t in range(4): c = [(255, 90, 120), (120, 220, 255), (190, 130, 255), (50, 44, 66)][int(rr() * 4)]; d.rounded_rectangle(q(x + 14 + t * 26, 130 + j * 22, x + 32 + t * 26, 144 + j * 22), 3 * S, fill=c)
    for (y, t, c) in ((318, 22, (64, 54, 84)), (352, 14, (92, 40, 66)), (384, 26, (50, 44, 70))):
        for k in range(t * S): v = np.sin((k + .5) / (t * S) * np.pi); d.line([(0, y * S + k), (W, y * S + k)], fill=tuple(int(q0 * (.35 + 1.1 * v)) for q0 in c))
        for x in range(40, 1024, 128): d.rectangle(q(x, y - 3, x + 12, y + t + 3), fill=(38, 34, 52), outline=(110, 100, 136), width=S)
    for x in range(0, 1024, 128):
        for j in range(6): d.rounded_rectangle(q(x + 30, 424 + j * 7, x + 98, 427 + j * 7), 1, fill=(8, 7, 12))
    d.rectangle(q(0, 52, 1024, 60), fill=(150, 96, 255)); d.rectangle(q(0, 0, 1024, 48), fill=(26, 22, 38))
    A = np.asarray(im.resize((1024, 512), Image.LANCZOS), np.float32) / 255; n = fbm((512, 1024), (4, 8), 6); br = A.max(-1, keepdims=True); A = A * (.72 + .5 * n)[..., None]; yy = np.linspace(0, 1, 512)[:, None, None]; A = np.where(br > .5, A, A * (1.12 - .55 * yy ** 2)); vein = sm(.045, 0, abs(n * 2 - 1)) * sm(.5, 1, yy[..., 0]); A = lerp(A.astype(np.float32), [.34, .06, .16], vein * .8)
    G = np.asarray(Image.fromarray((np.where(br > .5, A, 0) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255; save('core-wall.webp', A + G * .7, 80)

if want('vend'):
    # 왼쪽 절반: 자판기 등판, 오른쪽 절반: 옆면. 흰색에 가까운 곳은 게임에서 기계 색으로 물든다
    kf = lambda z: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', z); S = 2; im = Image.new('RGB', (1024, 1024), (196, 196, 196)); d = ImageDraw.Draw(im); w = 512
    d.rounded_rectangle((14, 14, w - 14, 1010), 14, fill=(184, 184, 184), outline=(120, 120, 120), width=5); d.rectangle((42, 60, w - 42, 420), fill=(44, 46, 48), outline=(92, 94, 96), width=6)
    for y in range(84, 408, 20): d.rounded_rectangle((62, y, w - 62, y + 9), 4, fill=(14, 15, 16)); d.line((62, y + 11, w - 62, y + 11), fill=(86, 88, 90), width=2)
    d.rounded_rectangle((42, 452, w - 42, 760), 8, fill=(164, 164, 164), outline=(108, 108, 108), width=5)
    for (x, y) in ((60, 470), (w - 60, 470), (60, 742), (w - 60, 742), (32, 32), (w - 32, 32), (32, 992), (w - 32, 992)): d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(120, 122, 124), outline=(60, 60, 60)); d.line((x - 5, y - 3, x + 5, y + 3), fill=(50, 50, 50), width=2)
    d.rectangle((84, 500, 262, 610), fill=(240, 196, 30)); d.polygon([(118, 590), (150, 520), (182, 590)], outline=(20, 20, 20), width=7); d.text((144, 540), '!', font=kf(38), fill=(20, 20, 20)); d.text((192, 524), '감전\n주의', font=kf(27), fill=(20, 20, 20), spacing=2)
    d.rectangle((286, 500, 428, 610), fill=(236, 236, 230)); [d.line((298, 518 + i * 15, 298 + (116 if i % 3 else 78), 518 + i * 15), fill=(96, 98, 100), width=4) for i in range(6)]
    d.text((86, 640), '점검 문의 역무실', font=kf(30), fill=(70, 72, 74)); d.rounded_rectangle((60, 820, 170, 930), 8, fill=(38, 40, 42), outline=(90, 92, 94), width=4); d.ellipse((92, 852, 138, 898), fill=(12, 12, 13)); d.line((115, 875, 115, 1024), fill=(16, 16, 17), width=16)
    # 옆면: 음료 광고
    d.rounded_rectangle((w + 14, 14, 1010, 1010), 14, fill=(206, 206, 206), outline=(130, 130, 130), width=5); d.rectangle((w + 38, 60, 986, 900), fill=(236, 238, 240)); d.polygon([(w + 38, 620), (986, 380), (986, 900), (w + 38, 900)], fill=(150, 152, 156))
    d.rounded_rectangle((w + 176, 300, w + 336, 700), 26, fill=(250, 250, 250), outline=(60, 62, 66), width=6); d.rectangle((w + 179, 400, w + 333, 570), fill=(86, 88, 94)); d.text((w + 256, 484), '7호선\n사이다', font=kf(42), fill=(255, 255, 255), anchor='mm', align='center'); d.ellipse((w + 186, 290, w + 326, 322), fill=(206, 208, 212), outline=(90, 92, 96), width=4)
    for _ in range(46): x, y, s = w + 66 + R.random() * 390, 200 + R.random() * 640, 4 + R.random() * 12; d.ellipse((x - s, y - s, x + s, y + s), outline=(255, 255, 255), width=3)
    d.text((w + 256, 160), '시원한 한 캔', font=kf(62), fill=(48, 50, 56), anchor='mm'); d.text((w + 256, 950), '1,200원', font=kf(44), fill=(70, 72, 76), anchor='mm')
    A = np.asarray(im, np.float32) / 255; n = fbm((1024, 1024), (4, 4), 6); yy = np.linspace(0, 1, 1024)[:, None]; A = A * (.84 + .3 * n)[..., None] * (1 - .3 * sm(.8, 1, yy) * n)[..., None]
    for _ in range(26): x, y, l = int(R.random() * 1000), int(300 + R.random() * 640), int(20 + R.random() * 90); A[y:y + 2, x:x + l] *= .72
    save('vend-body.webp', A, 80)
