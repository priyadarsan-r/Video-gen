"""Everyone who appears in a chat or call as a small picture for the phone: the drawn character on a plain painted backdrop."""
import cv2, json, numpy as np
for n in json.load(open('build/ep.json'))['portraits']:
    top, low = ((150, 176, 178), (92, 116, 124)) if n == 'dad' else ((188, 205, 222), (140, 160, 186)); f = cv2.imread(f'build/pic/pic_{n}/0000.png', cv2.IMREAD_UNCHANGED).astype(float); h = f.shape[0]; g = np.linspace(0, 1, h)[:, None, None]; bg = np.float32(top[::-1]) * (1 - g) + np.float32(low[::-1]) * g; m = f[..., 3:] / 255; cv2.imwrite(f'build/pic_{n}.png', cv2.resize(bg * (1 - m) + f[..., :3] * m, (600, 800), interpolation=cv2.INTER_AREA))
