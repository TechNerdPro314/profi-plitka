import io
import math
import random
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

from apps.catalog.models import (
    Attribute,
    Brand,
    Category,
    Product,
    ProductAttributeValue,
    ProductImage,
)


# ---------------------------------------------------------------------------
# ГЕНЕРАТОРЫ ТЕКСТУР ПЛИТКИ (PIL) — под чёрно-белую тему и 3D-дизайнер
# ---------------------------------------------------------------------------

def _clamp(v):
    return max(0, min(255, int(v)))


def _to_bytes(img, quality=88):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def _make_tile_marble(seed=1, base=235, vein=(90, 90, 90), dark=False, orientation="diag"):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (base, base, base))
    draw = ImageDraw.Draw(img)

    # Плавный фон
    for y in range(0, size, 4):
        shade = _clamp(base + rnd.randint(-8, 8))
        draw.rectangle([0, y, size, y + 4], fill=(shade, shade, shade))

    # Вены
    for _ in range(14):
        x0 = rnd.randint(-100, size + 100)
        y0 = rnd.randint(-100, size + 100)
        length = rnd.randint(120, 340)
        angle = math.radians(rnd.choice([25, 35, 45, 135, 145]) if orientation == "diag" else rnd.randint(0, 180))
        pts = [(x0, y0)]
        cx, cy = x0, y0
        for step in range(12):
            cx += math.cos(angle) * (length / 12) + rnd.randint(-14, 14)
            cy += math.sin(angle) * (length / 12) + rnd.randint(-14, 14)
            pts.append((cx, cy))
        v = _clamp(vein[0] + rnd.randint(-25, 25))
        width = rnd.randint(1, 4)
        draw.line(pts, fill=(v, v, v), width=width)

    # Мягкие разводы
    for _ in range(10):
        x = rnd.randint(0, size)
        y = rnd.randint(0, size)
        r = rnd.randint(40, 110)
        v = _clamp(base + rnd.randint(-22, 22))
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(v, v, v))

    img = img.filter(ImageFilter.GaussianBlur(radius=3))
    img = ImageEnhance.Contrast(img).enhance(1.15)
    return img


def _make_tile_concrete(seed=2, base=185, dark=False):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (base, base, base))
    draw = ImageDraw.Draw(img)

    # Пятна
    for _ in range(90):
        x = rnd.randint(0, size)
        y = rnd.randint(0, size)
        r = rnd.randint(18, 85)
        delta = rnd.randint(-26, 26)
        v = _clamp(base + delta)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(v, v, v))

    img = img.filter(ImageFilter.GaussianBlur(radius=6))

    # Зерно
    px = img.load()
    for y in range(size):
        for x in range(size):
            if rnd.random() < 0.28:
                r, g, b = px[x, y]
                d = rnd.randint(-14, 14)
                px[x, y] = (_clamp(r + d), _clamp(g + d), _clamp(b + d))

    # Лёгкие прожилки
    draw = ImageDraw.Draw(img)
    for _ in range(5):
        x = rnd.randint(0, size)
        pts = [(x, 0)]
        for y in range(0, size + 32, 32):
            x += rnd.randint(-10, 10)
            pts.append((x, y))
        v = _clamp(base - 55)
        draw.line(pts, fill=(v, v, v), width=2)

    return img.filter(ImageFilter.GaussianBlur(radius=1))


def _make_tile_slate(seed=3, base=65):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (base, base, base))
    draw = ImageDraw.Draw(img)

    y = 0
    while y < size:
        h = rnd.randint(14, 46)
        v = _clamp(base + rnd.randint(-24, 26))
        draw.rectangle([0, y, size, y + h], fill=(v, v, v))
        # блики скола
        if rnd.random() < 0.7:
            yx = rnd.randint(0, size)
            draw.line([(yx, y), (min(size, yx + rnd.randint(60, 220)), y)], fill=(_clamp(v + 45),) * 3, width=2)
        y += h

    img = img.filter(ImageFilter.GaussianBlur(radius=1))
    px = img.load()
    for yy in range(size):
        for xx in range(size):
            if rnd.random() < 0.2:
                r, g, b = px[xx, yy]
                d = rnd.randint(-16, 16)
                px[xx, yy] = (_clamp(r + d), _clamp(g + d), _clamp(b + d))
    return img


def _make_tile_terrazzo(seed=4, base=232, chips_dark=True):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (base, base, base))
    draw = ImageDraw.Draw(img)

    palette = [35, 70, 110, 155, 190, 225, 248] if chips_dark else [180, 200, 220, 240]
    for _ in range(210):
        cx = rnd.randint(0, size)
        cy = rnd.randint(0, size)
        sides = rnd.randint(3, 6)
        rad = rnd.randint(6, 26)
        pts = []
        rot = rnd.uniform(0, math.pi * 2)
        for s in range(sides):
            a = rot + s * (2 * math.pi / sides) + rnd.uniform(-0.35, 0.35)
            rr = rad * rnd.uniform(0.6, 1.25)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        v = rnd.choice(palette)
        draw.polygon(pts, fill=(v, v, v))

    # тонкая сетка шва
    draw.rectangle([0, 0, size - 1, size - 1], outline=(150, 150, 150), width=4)
    return img


def _make_tile_subway(seed=5, base=238, grout=165, staggered=True):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (grout, grout, grout))
    draw = ImageDraw.Draw(img)

    rows = 8
    cols = 4
    cell_w = size / cols
    cell_h = size / rows
    gap = 5

    for r in range(rows):
        offset = (cell_w / 2) if (staggered and r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cell_w + offset + gap
            y0 = r * cell_h + gap
            x1 = (c + 1) * cell_w + offset - gap
            y1 = (r + 1) * cell_h - gap
            v = _clamp(base + rnd.randint(-12, 12))
            draw.rounded_rectangle([x0, y0, x1, y1], radius=3, fill=(v, v, v))
            # блик
            draw.line([(x0 + 4, y0 + 4), (x1 - 4, y0 + 4)], fill=(_clamp(v + 12),) * 3, width=2)

    return img


def _make_tile_mosaic(seed=6, base=215, count=10):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (140, 140, 140))
    draw = ImageDraw.Draw(img)
    cell = size / count
    gap = 4

    for r in range(count):
        for c in range(count):
            x0 = c * cell + gap
            y0 = r * cell + gap
            x1 = (c + 1) * cell - gap
            y1 = (r + 1) * cell - gap
            v = _clamp(base + rnd.randint(-55, 40))
            draw.rectangle([x0, y0, x1, y1], fill=(v, v, v))
    return img


def _make_tile_wood(seed=7, base=188):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (base, base, base))
    draw = ImageDraw.Draw(img)

    planks = 4
    pw = size / planks
    for i in range(planks):
        x0 = int(i * pw)
        x1 = int((i + 1) * pw)
        pv = _clamp(base + rnd.randint(-16, 16))
        draw.rectangle([x0, 0, x1, size], fill=(pv, pv, pv))
        # волокна
        for _ in range(28):
            gx = rnd.randint(x0 + 4, x1 - 4)
            pts = [(gx, 0)]
            for y in range(0, size + 32, 32):
                pts.append((gx + rnd.randint(-5, 5), y))
            gv = _clamp(pv + rnd.randint(-30, 18))
            draw.line(pts, fill=(gv, gv, gv), width=rnd.randint(1, 2))
        # стык доски
        draw.line([(x1, 0), (x1, size)], fill=(90, 90, 90), width=3)

    return img.filter(ImageFilter.GaussianBlur(radius=0.6))


def _make_tile_checker(seed=8, c1=245, c2=35, cells=4):
    size = 512
    img = Image.new("RGB", (size, size), (c1, c1, c1))
    draw = ImageDraw.Draw(img)
    step = size / cells
    for r in range(cells):
        for c in range(cells):
            if (r + c) % 2 == 1:
                draw.rectangle(
                    [int(c * step), int(r * step), int((c + 1) * step), int((r + 1) * step)],
                    fill=(c2, c2, c2),
                )
    return img


def _make_tile_stripes(seed=9, c1=225, c2=95, stripes=8, vertical=False):
    size = 512
    img = Image.new("RGB", (size, size), (c1, c1, c1))
    draw = ImageDraw.Draw(img)
    step = size / stripes
    for i in range(stripes):
        if i % 2 == 1:
            a = int(i * step)
            b = int((i + 1) * step)
            if vertical:
                draw.rectangle([a, 0, b, size], fill=(c2, c2, c2))
            else:
                draw.rectangle([0, a, size, b], fill=(c2, c2, c2))
    return img.filter(ImageFilter.GaussianBlur(radius=0.8))


def _make_tile_hexagon(seed=10, base=220):
    rnd = random.Random(seed)
    size = 512
    img = Image.new("RGB", (size, size), (110, 110, 110))
    draw = ImageDraw.Draw(img)
    r = 42
    dx = r * 1.732
    dy = r * 1.5
    row = 0
    y = -r
    while y < size + r:
        x = -r if row % 2 == 0 else -r + dx / 2
        while x < size + r:
            pts = []
            for k in range(6):
                ang = math.radians(60 * k + 30)
                pts.append((x + math.cos(ang) * (r - 3), y + math.sin(ang) * (r - 3)))
            v = _clamp(base + rnd.randint(-45, 35))
            draw.polygon(pts, fill=(v, v, v))
            draw.polygon(pts, outline=(75, 75, 75))
            x += dx
        y += dy
        row += 1
    return img


def _make_category_cover(title, seed=1, style="interior"):
    """Обложка категории / коллекции с надписью (для карточек на главной)."""
    rnd = random.Random(seed)
    w, h = 800, 600
    # фон-комната в серых тонах
    img = Image.new("RGB", (w, h), (225, 225, 225))
    draw = ImageDraw.Draw(img)

    if style == "interior":
        # стена
        draw.rectangle([0, 0, w, int(h * 0.68)], fill=(232, 232, 232))
        # пол
        draw.rectangle([0, int(h * 0.68), w, h], fill=(165, 165, 165))
        # перспективные швы пола
        vx, vy = w // 2, int(h * 0.56)
        for i in range(-5, 7):
            x = vx + i * 130
            draw.line([(vx, vy), (x, h)], fill=(125, 125, 125), width=2)
        for t in (0.72, 0.8, 0.9):
            yy = int(h * t)
            draw.line([(0, yy), (w, yy)], fill=(130, 130, 130), width=2)
        # окно / ниша
        draw.rectangle([60, 70, 260, 310], fill=(248, 248, 248), outline=(90, 90, 90), width=4)
        draw.line([(160, 70), (160, 310)], fill=(90, 90, 90), width=3)
        # диван/тумба
        draw.rectangle([310, 260, 680, 410], fill=(80, 80, 80))
        draw.rectangle([330, 235, 660, 270], fill=(50, 50, 50))
        # торшер/лампа
        draw.line([(730, 120), (730, 405)], fill=(40, 40, 40), width=4)
        draw.rectangle([700, 95, 760, 130], fill=(250, 250, 250), outline=(40, 40, 40), width=2)
    else:
        # геометрия мозаики/узор
        step = 64
        for r in range(0, h, step):
            for c in range(0, w, step):
                v = _clamp(180 + rnd.randint(-45, 45))
                draw.rectangle([c, r, c + step - 4, r + step - 4], fill=(v, v, v))

    # затемняющая плашка снизу под текст
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([0, h - 170, w, h], fill=(17, 17, 17, 195))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(img)
    # Рамка
    draw.rectangle([10, 10, w - 10, h - 10], outline=(255, 255, 255), width=3)

    # Текст
    font = None
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arial.ttf",
    ):
        try:
            from PIL import ImageFont
            font = ImageFont.truetype(path, 36)
            break
        except Exception:
            continue
    if font is None:
        from PIL import ImageFont
        font = ImageFont.load_default()

    draw.text((32, h - 132), title.upper()[:26], fill=(255, 255, 255), font=font)
    return img


def _make_brand_logo(name, seed=1):
    w, h = 400, 180
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, w - 8, h - 8], outline=(20, 20, 20), width=4)
    draw.rectangle([18, 18, w - 18, h - 18], outline=(200, 200, 200), width=1)

    from PIL import ImageFont
    font = None
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arialbd.ttf",
    ):
        try:
            font = ImageFont.truetype(path, 38)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    text = name.upper()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((w - tw) / 2, (h - th) / 2 - 4), text, fill=(17, 17, 17), font=font)
    return img


# ---------------------------------------------------------------------------
# КОМАНДА
# ---------------------------------------------------------------------------

class Command(BaseCommand):
    help = "Заполняет сайт «Профи Плитка» реалистичными тестовыми данными (категории, бренды, плитка, текстуры для 3D)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Удалить существующие товары/категории/бренды/атрибуты перед наполнением",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset = options.get("reset", False)

        if reset:
            self.stdout.write(self.style.WARNING("Очистка старых данных каталога..."))
            ProductImage.objects.all().delete()
            ProductAttributeValue.objects.all().delete()
            Product.objects.all().delete()
            Attribute.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()

        self.stdout.write(self.style.WARNING("1/5 Создание атрибутов..."))
        attrs = self._create_attributes()

        self.stdout.write(self.style.WARNING("2/5 Создание брендов..."))
        brands = self._create_brands()

        self.stdout.write(self.style.WARNING("3/5 Создание категорий..."))
        categories = self._create_categories()

        self.stdout.write(self.style.WARNING("4/5 Создание товаров и текстур плитки..."))
        self._create_products(attrs, brands, categories)

        self.stdout.write(self.style.WARNING("5/5 Создание демо-купонов (если приложение promotions доступно)..."))
        self._create_coupons()

        self.stdout.write(self.style.SUCCESS("\nГотово! Сайт «Профи Плитка» наполнен тестовыми данными."))
        self.stdout.write("Что посмотреть:")
        self.stdout.write("  Главная:      http://localhost:8000/")
        self.stdout.write("  Каталог:      http://localhost:8000/products/")
        self.stdout.write("  3D-дизайнер:  http://localhost:8000/designer/")
        self.stdout.write("  Админка:      http://localhost:8000/admin/")

    # ------------------------------------------------------------------
    def _create_attributes(self):
        attrs_data = [
            ("Размер", "razmer", ["60x60", "120x60", "60x120", "30x60", "75x75", "20x20", "15x15", "10x10"]),
            ("Цвет", "cvet", ["Белый", "Светло-серый", "Серый", "Графит", "Черный", "Бежевый"]),
            ("Поверхность", "poverhnost", ["Матовая", "Полированная", "Лаппатированная", "Структурированная", "Сатиновая"]),
            ("Страна", "strana", ["Россия", "Италия", "Испания", "Турция", "Индия"]),
            ("Стиль", "stil", ["Современный", "Лофт", "Минимализм", "Классика", "Скандинавский"]),
            ("Назначение", "naznachenie", ["Для стен", "Для пола", "Универсальная", "Для ванной", "Для кухни"]),
        ]
        attrs = {}
        for name, slug, _ in attrs_data:
            obj, _ = Attribute.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "is_filterable": True},
            )
            attrs[slug] = obj
        self._attr_values = {slug: values for _, slug, values in attrs_data}
        return attrs

    # ------------------------------------------------------------------
    def _create_brands(self):
        brands_data = [
            ("ESTIMA", "estima", "Итальянские коллекции керамики и широкоформатного керамогранита."),
            ("ITALON", "italon", "Российский производитель премиального керамогранита."),
            ("LAPARET", "laparet", "Широкоформатная плитка и керамогранит для современных интерьеров."),
            ("KERAMA MARAZZI", "kerama-marazzi", "Классика и современные коллекции плитки для дома."),
            ("EQUIPE CERAMICS", "equipe-ceramics", "Испанская мозаика и декоративные элементы."),
            ("GLOBAL TILE", "global-tile", "Современные коллекции под мрамор, бетон и камень."),
            ("ALMA CERAMICA", "alma-ceramica", "Российская плитка в формате 30x60 и 60x60."),
            ("CERAMICA NOVA", "ceramica-nova", "Бюджетные и средние коллекции плитки для ремонта."),
        ]
        brands = {}
        for idx, (name, slug, desc) in enumerate(brands_data, start=1):
            brand, created = Brand.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "is_active": True,
                    "description": desc,
                    "seo_title": f"{name} — керамическая плитка и керамогранит | Профи Плитка",
                    "seo_description": f"Официальный каталог плитки {name}. Доставка по Москве и России.",
                    "seo_keywords": f"{name}, плитка, керамогранит",
                },
            )
            if created or not brand.logo:
                logo_img = _make_brand_logo(name, seed=100 + idx)
                brand.logo.save(f"brand_{slug}.jpg", ContentFile(_to_bytes(logo_img)), save=True)
            brands[slug] = brand
        return brands

    # ------------------------------------------------------------------
    def _create_categories(self):
        cats_data = [
            ("Плитка", "plitka", "Облицовка стен и уютная керамика", "marble", 1),
            ("Керамогранит", "keramogranit", "Для пола и влажных зон", "concrete", 2),
            ("Мозаика", "mozaika", "Эффектная мозаичная плитка", "mosaic", 3),
            ("Плитка на пол", "plitka-na-pol", "Надёжное основание для интерьера", "slate", 4),
            ("Сантехника", "santehnika", "Раковины, смесители и инсталляции", "stripes", 5),
            ("Ступени и клинкер", "stupeni-i-klinker", "Для лестниц, террас и фасадов", "terrazzo", 6),
        ]
        categories = {}
        for idx, (name, slug, subtitle, cover_style, seed) in enumerate(cats_data, start=1):
            cat, created = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "is_active": True,
                    "description": f"<p>{name} — {subtitle.lower()}. Широкий выбор коллекций, наличие на складе и бесплатный 3D-дизайн-проект.</p>",
                    "seo_title": f"{name} — купить в интернет-магазине «Профи Плитка»",
                    "seo_description": f"{name}: {subtitle}. Цены от производителя, доставка по Москве и России.",
                    "seo_keywords": f"{name.lower()}, купить {name.lower()}, керамика, интерьер",
                },
            )
            if created or not cat.image:
                cover = _make_category_cover(name, seed=200 + seed, style="interior" if cover_style != "mosaic" else "mosaic")
                cat.image.save(f"cat_{slug}.jpg", ContentFile(_to_bytes(cover)), save=True)
            categories[slug] = cat
        return categories

    # ------------------------------------------------------------------
    def _create_products(self, attrs, brands, categories):
        # Каждая запись: (name, cat, brand, price, old_price_mult, stock, featured, size, color, surface, country, style, purpose, texture_kind, seed, extra)
        products_spec = [
            # --- Плитка (стены) ---
            ("Керамогранит Magic Carrara 60x60", "plitka", "laparet", 1592, 1.15, 120, True, "60x60", "Белый", "Полированная", "Россия", "Современный", "Для стен", "marble_white", 1),
            ("Плитка Oxide Concrete 60x60", "plitka", "laparet", 1450, 1.15, 80, True, "60x60", "Серый", "Матовая", "Россия", "Лофт", "Для стен", "concrete", 2),
            ("Плитка Arcada Subway 30x60", "plitka", "kerama-marazzi", 1295, 1.12, 150, True, "30x60", "Белый", "Сатиновая", "Россия", "Скандинавский", "Для кухни", "subway", 3),
            ("Плитка Mars Dark Slate 60x60", "plitka", "global-tile", 1117, 1.15, 65, True, "60x60", "Графит", "Структурированная", "Испания", "Минимализм", "Для ванной", "slate", 4),
            ("Плитка Estima Emotion Bloom 60x120", "plitka", "estima", 12000, 1.1, 24, False, "60x120", "Светло-серый", "Полированная", "Италия", "Современный", "Для стен", "marble_light", 5),
            ("Плитка Tulip 30x60", "plitka", "kerama-marazzi", 3490, 1.1, 42, False, "30x60", "Белый", "Матовая", "Россия", "Классика", "Для ванной", "subway_wide", 6),
            ("Плитка Традиция Ретро 20x20", "plitka", "kerama-marazzi", 3990, 1.12, 55, False, "20x20", "Серый", "Матовая", "Россия", "Классика", "Для стен", "checker_grey", 7),
            ("Плитка Skala Stone 60x60", "plitka", "kerama-marazzi", 2790, 1.1, 60, False, "60x60", "Серый", "Лаппатированная", "Россия", "Минимализм", "Для пола", "concrete_light", 8),
            ("Плитка Black Onyx 60x120", "plitka", "estima", 8450, 1.12, 18, True, "60x120", "Черный", "Полированная", "Италия", "Современный", "Для стен", "stripes_dark", 9),
            ("Плитка Terrazzo Mono 60x60", "plitka", "global-tile", 2350, 1.1, 70, False, "60x60", "Белый", "Матовая", "Испания", "Лофт", "Универсальная", "terrazzo", 10),

            # --- Керамогранит ---
            ("Керамогранит Absolute Marble 120x60", "keramogranit", "italon", 4950, 1.15, 34, True, "120x60", "Белый", "Полированная", "Россия", "Современный", "Для пола", "marble_white", 11),
            ("Керамогранит Grey Concrete 120x60", "keramogranit", "italon", 4520, 1.12, 48, True, "120x60", "Серый", "Матовая", "Россия", "Лофт", "Для пола", "concrete", 12),
            ("Керамогранит Loft Brick 60x60", "keramogranit", "laparet", 2890, 1.1, 76, False, "60x60", "Графит", "Структурированная", "Россия", "Лофт", "Для пола", "slate", 13),
            ("Керамогранит Elegance Wood 20x120", "keramogranit", "estima", 5650, 1.15, 30, True, "120x60", "Бежевый", "Структурированная", "Италия", "Скандинавский", "Для пола", "wood", 14),
            ("Керамогранит Nordic Ash 60x60", "keramogranit", "alma-ceramica", 2140, 1.1, 90, False, "60x60", "Светло-серый", "Матовая", "Россия", "Скандинавский", "Для пола", "wood_light", 15),
            ("Керамогранит Quartz White 75x75", "keramogranit", "global-tile", 3790, 1.12, 52, False, "75x75", "Белый", "Полированная", "Испания", "Минимализм", "Универсальная", "marble_light", 16),
            ("Керамогранит Dark Basalt 60x60", "keramogranit", "ceramica-nova", 1980, 1.1, 110, False, "60x60", "Черный", "Матовая", "Турция", "Современный", "Для пола", "slate_dark", 17),
            ("Керамогранит Himalaya Grey 120x60", "keramogranit", "italon", 5190, 1.15, 22, True, "120x60", "Серый", "Сатиновая", "Россия", "Минимализм", "Для пола", "marble_dark", 18),
            ("Керамогранит Limestone Beige 60x60", "keramogranit", "alma-ceramica", 2290, 1.1, 85, False, "60x60", "Бежевый", "Структурированная", "Россия", "Классика", "Для пола", "concrete_light", 19),
            ("Керамогранит Techno Grid 60x60", "keramogranit", "laparet", 2640, 1.1, 64, False, "60x60", "Графит", "Матовая", "Россия", "Лофт", "Универсальная", "checker_dark", 20),

            # --- Мозаика ---
            ("Мозаика Hexagon Black & White", "mozaika", "equipe-ceramics", 1980, 1.12, 45, True, "20x20", "Черный", "Матовая", "Испания", "Современный", "Для ванной", "hexagon", 21),
            ("Мозаика Mono Grid 15x15", "mozaika", "equipe-ceramics", 1650, 1.1, 60, True, "15x15", "Белый", "Матовая", "Испания", "Минимализм", "Для ванной", "mosaic_light", 22),
            ("Мозаика Grey Stone 10x10", "mozaika", "global-tile", 1420, 1.1, 72, False, "10x10", "Серый", "Структурированная", "Испания", "Лофт", "Для ванной", "mosaic_dark", 23),
            ("Мозаика Carrara 20x20", "mozaika", "estima", 2190, 1.12, 38, False, "20x20", "Белый", "Полированная", "Италия", "Классика", "Для ванной", "mosaic_marble", 24),
            ("Мозаика Terrazzo Mix 15x15", "mozaika", "equipe-ceramics", 1790, 1.1, 50, False, "15x15", "Светло-серый", "Матовая", "Испания", "Современный", "Для кухни", "terrazzo", 25),
            ("Мозаика Checker B&W 10x10", "mozaika", "global-tile", 1560, 1.1, 66, False, "10x10", "Черный", "Матовая", "Испания", "Лофт", "Для ванной", "checker_dark", 26),

            # --- Плитка на пол ---
            ("Плитка на пол Granite Black 60x60", "plitka-na-pol", "ceramica-nova", 1890, 1.12, 95, False, "60x60", "Черный", "Лаппатированная", "Турция", "Лофт", "Для пола", "slate_dark", 27),
            ("Плитка на пол Marble Floor 60x60", "plitka-na-pol", "kerama-marazzi", 2490, 1.15, 78, True, "60x60", "Белый", "Полированная", "Россия", "Классика", "Для пола", "marble_white", 28),
            ("Плитка на пол Concrete Grey 60x60", "plitka-na-pol", "alma-ceramica", 2050, 1.1, 105, False, "60x60", "Серый", "Матовая", "Россия", "Минимализм", "Для пола", "concrete", 29),
            ("Плитка на пол Wood Planks 20x120", "plitka-na-pol", "laparet", 3290, 1.12, 44, False, "120x60", "Бежевый", "Структурированная", "Россия", "Скандинавский", "Для пола", "wood", 30),
            ("Плитка на пол Terrazzo White 60x60", "plitka-na-pol", "global-tile", 2590, 1.1, 58, False, "60x60", "Белый", "Матовая", "Испания", "Современный", "Для пола", "terrazzo", 31),
            ("Плитка на пол Stripe Onyx 60x120", "plitka-na-pol", "estima", 6250, 1.12, 20, False, "60x120", "Серый", "Полированная", "Италия", "Современный", "Для пола", "stripes", 32),

            # --- Сантехника (для демонстрации категории/сравнения) ---
            ("Раковина накладная Kolo Nova 60", "santehnika", "kerama-marazzi", 12900, 1.1, 14, True, "60x60", "Белый", "Полированная", "Россия", "Минимализм", "Для ванной", "white_sanitary", 33),
            ("Смеситель Grohe Eurosmart", "santehnika", "estima", 15990, 1.12, 25, True, "30x60", "Серый", "Полированная", "Италия", "Современный", "Для ванной", "stripes_light", 34),
            ("Инсталляция Geberit Duofix + чаша", "santehnika", "kerama-marazzi", 28990, 1.1, 8, False, "60x60", "Белый", "Полированная", "Россия", "Современный", "Для ванной", "white_sanitary", 35),
            ("Тумба под раковину Nordic 80", "santehnika", "laparet", 19400, 1.12, 12, False, "60x60", "Графит", "Матовая", "Россия", "Скандинавский", "Для ванной", "wood_light", 36),
            ("Зеркало с LED-подсветкой 80x80", "santehnika", "global-tile", 8950, 1.1, 30, False, "75x75", "Белый", "Полированная", "Россия", "Современный", "Для ванной", "marble_light", 37),

            # --- Ступени и клинкер ---
            ("Клинкерная ступень Loft Graphite", "stupeni-i-klinker", "global-tile", 3450, 1.12, 50, True, "30x60", "Графит", "Структурированная", "Испания", "Лофт", "Для пола", "slate", 38),
            ("Клинкер фасадный Grey Brick", "stupeni-i-klinker", "ceramica-nova", 2190, 1.1, 80, False, "30x60", "Серый", "Структурированная", "Турция", "Лофт", "Для стен", "subway_wide", 39),
            ("Ступень керамогранитная Marble 30x60", "stupeni-i-klinker", "italon", 3890, 1.12, 36, False, "30x60", "Белый", "Лаппатированная", "Россия", "Современный", "Для пола", "marble_white", 40),
            ("Клинкер Terrazzo Outdoor 30x60", "stupeni-i-klinker", "global-tile", 2950, 1.1, 42, False, "30x60", "Бежевый", "Структурированная", "Испания", "Современный", "Для пола", "terrazzo", 41),
        ]

        created_count = 0
        updated_count = 0

        for spec in products_spec:
            (
                name, cat_slug, brand_slug, price, old_mult, stock,
                is_featured, size_val, color_val, surface_val, country_val,
                style_val, purpose_val, tex_kind, seed,
            ) = spec

            category = categories[cat_slug]
            brand = brands[brand_slug]

            slug_base = slugify(name)
            sku = f"PP-{cat_slug[:3].upper()}-{seed:04d}"

            product, created = Product.objects.update_or_create(
                sku=sku,
                defaults={
                    "category": category,
                    "brand": brand,
                    "name": name,
                    "slug": f"{slug_base}-{seed}" if Product.objects.filter(slug=slug_base).exclude(sku=sku).exists() else slug_base,
                    "supplier_sku": f"SUP-{seed:05d}",
                    "price": Decimal(str(price)),
                    "stock": stock,
                    "short_description": f"{name} — коллекция {brand.name}. Формат {size_val} см, поверхность: {surface_val.lower()}, страна: {country_val}.",
                    "description": (
                        f"<p><strong>{name}</strong> от бренда {brand.name}.</p>"
                        f"<p>Размер: {size_val} см. Цвет: {color_val}. Поверхность: {surface_val}. Страна производства: {country_val}.</p>"
                        f"<p>Подходит для современных интерьеров и проектов под ключ. Доступен бесплатный 3D-дизайн-проект в нашем планировщике помещения.</p>"
                    ),
                    "is_active": True,
                    "is_featured": is_featured,
                    "seo_title": f"{name} купить в «Профи Плитка» — цена {price} ₽",
                    "seo_description": f"{name}: размер {size_val}, цвет {color_val}, {brand.name}. В наличии и под заказ с доставкой.",
                    "seo_keywords": f"{name}, {brand.name}, плитка {size_val}, {color_val}",
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

            # Атрибуты
            attr_values = {
                "razmer": size_val,
                "cvet": color_val,
                "poverhnost": surface_val,
                "strana": country_val,
                "stil": style_val,
                "naznachenie": purpose_val,
            }
            for attr_slug, val in attr_values.items():
                if attr_slug in attrs:
                    ProductAttributeValue.objects.update_or_create(
                        product=product,
                        attribute=attrs[attr_slug],
                        defaults={"value": val},
                    )

            # Изображения: если нет главного — генерируем текстуру плитки
            if created or not product.images.exists():
                tex_img = self._generate_tile_texture(tex_kind, seed)
                img_name = f"tile_{sku.lower()}_{tex_kind}.jpg"
                main_pi = ProductImage(
                    product=product,
                    is_main=True,
                    alt_text=f"{name} — текстура плитки",
                )
                main_pi.image.save(img_name, ContentFile(_to_bytes(tex_img)), save=True)

                # Второе изображение (контекст/превью) для галереи
                cover_img = _make_category_cover(name[:24], seed=seed + 50, style="interior")
                alt_pi = ProductImage(
                    product=product,
                    is_main=False,
                    alt_text=f"{name} в интерьере",
                )
                alt_pi.image.save(f"ctx_{sku.lower()}.jpg", ContentFile(_to_bytes(cover_img)), save=True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Создано товаров: {created_count}, обновлено: {updated_count}"
            )
        )

    # ------------------------------------------------------------------
    def _generate_tile_texture(self, kind, seed):
        mapping = {
            "marble_white": lambda: _make_tile_marble(seed=seed, base=238, vein=(110, 110, 110)),
            "marble_light": lambda: _make_tile_marble(seed=seed, base=225, vein=(135, 135, 135)),
            "marble_dark": lambda: _make_tile_marble(seed=seed, base=140, vein=(45, 45, 45), dark=True),
            "concrete": lambda: _make_tile_concrete(seed=seed, base=185),
            "concrete_light": lambda: _make_tile_concrete(seed=seed, base=212),
            "slate": lambda: _make_tile_slate(seed=seed, base=75),
            "slate_dark": lambda: _make_tile_slate(seed=seed, base=42),
            "terrazzo": lambda: _make_tile_terrazzo(seed=seed, base=232, chips_dark=True),
            "subway": lambda: _make_tile_subway(seed=seed, base=240, grout=160, staggered=True),
            "subway_wide": lambda: _make_tile_subway(seed=seed, base=205, grout=120, staggered=False),
            "mosaic_light": lambda: _make_tile_mosaic(seed=seed, base=222, count=10),
            "mosaic_dark": lambda: _make_tile_mosaic(seed=seed, base=115, count=10),
            "mosaic_marble": lambda: _make_tile_mosaic(seed=seed, base=205, count=8),
            "wood": lambda: _make_tile_wood(seed=seed, base=180),
            "wood_light": lambda: _make_tile_wood(seed=seed, base=212),
            "checker_grey": lambda: _make_tile_checker(seed=seed, c1=232, c2=130, cells=4),
            "checker_dark": lambda: _make_tile_checker(seed=seed, c1=235, c2=30, cells=4),
            "stripes": lambda: _make_tile_stripes(seed=seed, c1=220, c2=115, stripes=8),
            "stripes_dark": lambda: _make_tile_stripes(seed=seed, c1=60, c2=25, stripes=8),
            "stripes_light": lambda: _make_tile_stripes(seed=seed, c1=240, c2=185, stripes=8, vertical=True),
            "hexagon": lambda: _make_tile_hexagon(seed=seed, base=210),
            "white_sanitary": lambda: _make_tile_concrete(seed=seed, base=244),
        }
        fn = mapping.get(kind, mapping["concrete"])
        return fn()

    # ------------------------------------------------------------------
    def _create_coupons(self):
        """Пытается создать демо-купоны SALE10 и VIP20, если модель Coupon доступна."""
        try:
            from apps.promotions.models import Coupon
        except Exception:
            self.stdout.write("Приложение promotions/models недоступны — купоны пропущены.")
            return

        field_names = {f.name for f in Coupon._meta.fields}

        def create_coupon(code, d_type, d_val, min_amount):
            defaults = {}
            if "discount_type" in field_names:
                defaults["discount_type"] = d_type
            if "discount_value" in field_names:
                defaults["discount_value"] = Decimal(str(d_val))
            if "min_order_amount" in field_names:
                defaults["min_order_amount"] = Decimal(str(min_amount))
            if "is_active" in field_names:
                defaults["is_active"] = True
            try:
                obj, created = Coupon.objects.get_or_create(code=code, defaults=defaults)
                if created:
                    self.stdout.write(f"Создан купон: {code}")
            except Exception as e:
                self.stdout.write(f"Не удалось создать купон {code}: {e}")

        create_coupon("SALE10", "percent", 10, 1000)
        create_coupon("VIP20", "percent", 20, 5000)