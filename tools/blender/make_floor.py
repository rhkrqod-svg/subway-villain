"""승강장 바닥 타일(2.4m)과 점자블록(0.4m) 질감 생성. 실행: python tools/blender/make_floor.py <출력폴더>"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
out = sys.argv[1]; r = np.random.default_rng(7); N = 1024
def blur(a, s):  # 이어 붙여도 티 나지 않는 흐림
    k = np.fft.fftfreq(a.shape[0])[:, None] ** 2 + np.fft.fftfreq(a.shape[1])[None] ** 2
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * k)))
def nz(s): a = blur(r.standard_normal((N, N)), s); return a / a.std()
v = 190 + nz(1.1) * 5 + nz(3) * 3 + nz(60) * 3
c = N // 4
for i in range(4):
    for j in range(4): v[i * c:(i + 1) * c, j * c:(j + 1) * c] += r.uniform(-7, 7)
sp = r.random((N, N)); v[sp > .985] -= 38; v[sp < .012] += 26; v = blur(v, .6)
y, x = np.mgrid[:N, :N]; d = np.minimum(np.minimum(x % c, c - 1 - x % c), np.minimum(y % c, c - 1 - y % c))
v = np.where(d < 2, 112, np.where(d == 2, v * .86, np.where(d == 3, v * 1.05, v)))
img = np.stack([v * .985, v, v * .985], -1).clip(0, 255).astype('uint8'); Image.fromarray(img).save(os.path.join(out, 'floor.webp'), quality=80)
M = 256; y, x = np.mgrid[:M, :M]; col = np.ones((M, M, 3)) * [238, 190, 28]; s = M / 6
dx = (x % s - s / 2) / (s * .34); dy = (y % s - s / 2) / (s * .34); q = np.hypot(dx, dy)
h = np.where(q < .7, 1.07, np.where(q < 1, 1 + (-dx - dy) * .26, 1.0)); sh = np.hypot(dx - .22, dy - .22); h = np.where((q >= 1) & (sh < 1.12), .72, h)
e = np.minimum(np.minimum(x, M - 1 - x), np.minimum(y, M - 1 - y)); h = np.where(e < 2, .6, h)
Image.fromarray((col * h[..., None] + r.normal(0, 3, (M, M, 1))).clip(0, 255).astype('uint8')).save(os.path.join(out, 'tactile.webp'), quality=82)
# 거리: 어긋나게 깐 보도블록(1.6m)과 아스팔트(4m)
N = 512; v = 150 + nz(1.2) * 7 + nz(40) * 5; y, x = np.mgrid[:N, :N]; h, w = N // 8, N // 4; row = y // h; xx = (x + (row % 2) * w // 2) % N
idx = (row * 7 + (xx // w) * 13) % 32; v = v + r.uniform(-15, 15, 32)[idx]; d = np.minimum(np.minimum(xx % w, w - 1 - xx % w), np.minimum(y % h, h - 1 - y % h))
v = np.where(d < 2, 62, np.where(d < 4, v * .82, v)); red = r.random(32)[idx] < .16
img = np.stack([v * np.where(red, 1.12, .98), v * np.where(red, .82, 1), v * np.where(red, .74, 1.02)], -1).clip(0, 255).astype('uint8'); Image.fromarray(img).save(os.path.join(out, 'pave.webp'), quality=78)
v = 74 + nz(.8) * 11 + nz(30) * 5; v[r.random((N, N)) > .985] += 42
Image.fromarray(np.stack([v, v * 1.01, v * 1.06], -1).clip(0, 255).astype('uint8')).save(os.path.join(out, 'road.webp'), quality=70)
