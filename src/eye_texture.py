"""Paints the big hazel animated-film eye used by every character: assets/tex/eyes_toon.png"""
import cv2, numpy as np
S = 1024; k = S / 600; Y, X = np.mgrid[0:S, 0:S].astype('f4'); im = np.full((S, S, 4), 255, 'f4'); im[..., :3] = (226, 232, 236); rng = np.random.default_rng(1); st = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
for cx, cy in ((425, 178), (175, 426)):
    dx, dy = X - cx * k, Y - cy * k; d = np.hypot(dx, dy) / k; n = cv2.GaussianBlur(rng.random((1, 721)).astype('f4'), (0, 0), 1.6)[0]; n = (n - n.min()) / (n.max() - n.min()); f = n[((np.arctan2(dy, dx) + np.pi) / 6.2832 * 720).astype(int).clip(0, 720)]
    R, P = 84, 36; t = np.clip((d - P) / (R - P), 0, 1); low = np.clip(.5 + dy / k / R * .6, 0, 1)      # light pools at the bottom of the iris
    br = (.34 + .62 * (1 - abs(t - .45) * 1.5).clip(0, 1) * (.55 + .75 * low)) * (.8 + .4 * f) * (1 - .8 * st(.78, 1, t)); c = np.stack([br * .13, br * .42, br * .86], -1) * 293
    m = (1 - st(R - 2.5, R + 2.5, d))[..., None]; p = (1 - st(P - 3, P + 3, d))[..., None]; im[..., :3] = im[..., :3] * (1 - m) + c * m; im[..., :3] = im[..., :3] * (1 - p) + np.array([9, 7, 8]) * p
im[..., 3] = np.where(np.hypot(X / k - 560.5, Y / k - 560.5) < 44, 0, 255); cv2.imwrite('assets/tex/eyes_toon.png', im.clip(0, 255).astype('u1'))
