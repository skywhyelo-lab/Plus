# Снимки Pulse -> картинки сайта. Исходники снимает сам Pulse, втрое крупнее обычного окна:
#   $env:PULSE_SHOT_SCALE=3; <Pulse>\scripts\shot_theme.ps1 -Theme new -Plan "Checkup:0,Optimization:0,Cs2Graphics:0,Dashboard:0,Misc:0,Checkup:0" -Out <папка>
#   python tools/shots.py <папка>
# Для телефона — не уменьшенное окно (текст не прочитать), а вырезанная из него часть.
import glob, os, sys
from PIL import Image, ImageFilter

src, out = sys.argv[1], os.path.join(os.path.dirname(__file__), '..', 'assets', 'images', 'app')
FRAME = (8, 1, 3500, 2076)  # окно без прозрачной рамки Windows
WIDE = {'home': 'Dashboard', 'check': 'Checkup', 'opt': 'Optimization', 'cs2': 'Cs2Graphics'}
PHONE = {'home': ('Dashboard', (2369, 150, 3467, 1722)), 'check': ('Misc', (221, 318, 1850, 1419)), 'opt': ('Optimization', (1121, 378, 2567, 1950))}

def load(page): return Image.open(sorted(glob.glob(os.path.join(src, f'*-{page}-0.png')))[-1]).convert('RGB')
def save(img, name, q):
    path = os.path.join(out, name)
    img.save(path, 'WEBP', quality=q, method=6, use_sharp_yuv=True)
    print(name, img.size, os.path.getsize(path) // 1024, 'КБ')

for name, page in WIDE.items():
    img = load(page).crop(FRAME)
    save(img, f'{name}-3x.webp', 88)
    for width, tail, q in ((2400, '-2x', 90), (1560, '', 95)):
        small = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
        save(small.filter(ImageFilter.UnsharpMask(0.6, 45, 0)), f'{name}{tail}.webp', q)
for name, (page, box) in PHONE.items():
    save(load(page).crop(box), f'{name}-phone.webp', 88)
