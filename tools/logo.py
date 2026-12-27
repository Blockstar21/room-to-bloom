# The app icons, the title picture and the share picture, all from the logo. python3 tools/logo.py LOGO.jpg [ROOM.jpg]
# The logo comes with round corners on white. The corners are filled with the picture's own soft green, so every phone can cut its own shape.
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); IC = HERE + '/../icons/'; AS = HERE + '/../assets/'
im = Image.open(sys.argv[1]).convert('RGB'); a = np.asarray(im).astype(float); n = a.shape[0]
lab, _ = nd.label(a.min(2) > 226); ids = {lab[0, 0], lab[0, -1], lab[-1, 0], lab[-1, -1]} - {0}; hole = nd.binary_dilation(np.isin(lab, list(ids)), iterations=14); yy, xx = np.mgrid[0:n, 0:n]; edge = np.minimum(np.minimum(xx, n - 1 - xx), np.minimum(yy, n - 1 - yy)); assert hole[n // 2 - 200:n // 2 + 200, n // 2 - 200:n // 2 + 200].sum() == 0
def fill(a, hole): # near pixels first, then softened, so the color runs on without a seam
    ix = nd.distance_transform_edt(hole, return_distances=False, return_indices=True); b = a[tuple(ix)]; s = np.stack([nd.gaussian_filter(b[..., k], 40, mode='nearest') for k in range(3)], -1); d = nd.distance_transform_edt(hole)[..., None]; w = np.clip(d / 40, 0, 1); return np.where(hole[..., None], b * (1 - w) + s * w, a)
full = fill(a, hole); pad = int(n * .14); m = n + 2 * pad; big = np.zeros((m, m, 3)); h2 = np.ones((m, m), bool); big[pad:pad + n, pad:pad + n] = full; h2[pad:pad + n, pad:pad + n] = False; big = fill(big, h2); q = lambda x: Image.fromarray(np.clip(x + .5, 0, 255).astype(np.uint8)); F, B = q(full), q(big); L = Image.LANCZOS
for name, s in (('icon-192', 192), ('icon-512', 512), ('apple-touch-icon', 180), ('favicon', 64)): F.resize((s, s), L).save(IC + name + '.png', optimize=True)
B.resize((512, 512), L).save(IC + 'icon-maskable-512.png', optimize=True); F.resize((720, 720), L).save(AS + 'logo.jpg', quality=88)
if len(sys.argv) > 2:
    r = Image.open(sys.argv[2]).convert('RGB'); k = max(1200 / r.width, 630 / r.height); r = r.resize((round(r.width * k), round(r.height * k)), L); r = r.crop(((r.width - 1200) // 2, (r.height - 630) // 2, (r.width - 1200) // 2 + 1200, (r.height - 630) // 2 + 630)); s = 540; x, y = 48, 45; M = Image.new('L', (s * 3, s * 3), 0); ImageDraw.Draw(M).rounded_rectangle((0, 0, s * 3 - 1, s * 3 - 1), s * 3 * .2, fill=255); M = M.resize((s, s), L); sh = Image.new('L', r.size, 0); sh.paste(M, (x, y + 10)); sh = sh.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .5)); r.paste((30, 44, 42), (0, 0), sh); r.paste(F.resize((s, s), L), (x, y), M); r.save(IC + 'share.jpg', quality=90)
print({f: os.path.getsize(IC + f) // 1024 for f in os.listdir(IC)}, os.path.getsize(AS + 'logo.jpg') // 1024)
