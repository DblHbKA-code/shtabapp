"""Генерирует PNG-иконки PWA в frontend/public (запускать при смене дизайна иконки).

backend\\.venv\\Scripts\\python scripts\\make_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RED = (185, 28, 28)
WHITE = (255, 255, 255)
OUT = Path(__file__).resolve().parent.parent / 'frontend' / 'public'
FONTS = ['C:/Windows/Fonts/arialbd.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']


def font(size: int):
    for path in FONTS:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def icon(size: int, *, maskable: bool = False, radius_part: float = 0.19) -> Image.Image:
    """Красная плашка с белыми буквами «СО». Для maskable - без скругления, буквы в безопасной зоне."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if maskable:
        draw.rectangle([0, 0, size, size], fill=RED)
        text_size = int(size * 0.32)
    else:
        draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * radius_part), fill=RED)
        text_size = int(size * 0.42)
    f = font(text_size)
    box = draw.textbbox((0, 0), 'СО', font=f)
    x = (size - (box[2] - box[0])) / 2 - box[0]
    y = (size - (box[3] - box[1])) / 2 - box[1]
    draw.text((x, y), 'СО', font=f, fill=WHITE)
    return img


def badge(size: int) -> Image.Image:
    """Монохромный значок для строки уведомлений Android: белое на прозрачном."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f = font(int(size * 0.5))
    box = draw.textbbox((0, 0), 'СО', font=f)
    draw.text(((size - (box[2] - box[0])) / 2 - box[0], (size - (box[3] - box[1])) / 2 - box[1]),
              'СО', font=f, fill=WHITE)
    return img


if __name__ == '__main__':
    icon(192).save(OUT / 'pwa-192.png')
    icon(512).save(OUT / 'pwa-512.png')
    icon(512, maskable=True).save(OUT / 'pwa-maskable-512.png')
    icon(180, radius_part=0).convert('RGB').save(OUT / 'apple-touch-icon.png')
    badge(96).save(OUT / 'badge-96.png')
    print('иконки сохранены в', OUT)
