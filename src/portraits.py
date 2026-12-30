"""Dad and Leo as small pictures for the phone: the drawn character on a plain painted backdrop."""
import cv2, numpy as np
for a, o, top, low in (('dad', 'dad', (150, 176, 178), (92, 116, 124)), ('leo_pic', 'leo', (188, 205, 222), (140, 160, 186))):
    f = cv2.imread(f'build/pic/{a}/0000.png', cv2.IMREAD_UNCHANGED).astype(float); h = f.shape[0]; g = np.linspace(0, 1, h)[:, None, None]; bg = np.float32(top[::-1]) * (1 - g) + np.float32(low[::-1]) * g; m = f[..., 3:] / 255; cv2.imwrite(f'build/{o}.png', cv2.resize(bg * (1 - m) + f[..., :3] * m, (600, 800), interpolation=cv2.INTER_AREA))
