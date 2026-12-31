from decimal import Decimal

from apps.catalog.models import Product

SURFACE_LABELS = {
    "floor": "Пол",
    "wall_back": "Задняя стена",
    "wall_left": "Левая стена",
    "wall_right": "Правая стена",
    "wall_front": "Передняя стена",
}

DEFAULT_TILE_WIDTH_CM = 60.0
DEFAULT_TILE_HEIGHT_CM = 60.0
DEFAULT_RESERVE_PERCENT = 10.0


def get_surface_dimensions(surface, room_width, room_depth, room_height):
    w = float(room_width)
    d = float(room_depth)
    h = float(room_height)

    if surface == "floor":
        return w, d
    if surface in ("wall_back", "wall_front"):
        return w, h
    if surface in ("wall_left", "wall_right"):
        return d, h
    return 0.0, 0.0


def extract_tile_size_cm(product):
    width_cm = DEFAULT_TILE_WIDTH_CM
    height_cm = DEFAULT_TILE_HEIGHT_CM

    try:
        attrs = product.attribute_values.select_related("attribute").all()
    except Exception:
        attrs = []

    for av in attrs:
        name = (av.attribute.name or "").lower()
        slug = (av.attribute.slug or "").lower()
        if "размер" in name or "size" in slug or "формат" in name:
            raw = (
                (av.value or "")
                .lower()
                .replace("см", "")
                .replace("mm", "")
                .replace("мм", "")
            )
            raw = raw.replace("х", "x").replace("×", "x").replace("*", "x")
            if "x" in raw:
                parts = [p.strip() for p in raw.split("x") if p.strip()]
                if len(parts) >= 2:
                    try:
                        w = float(parts[0].replace(",", "."))
                        h = float(parts[1].replace(",", "."))
                        if w > 200 or h > 200:
                            w /= 10.0
                            h /= 10.0
                        if 5 <= w <= 300 and 5 <= h <= 300:
                            width_cm, height_cm = w, h
                            break
                    except ValueError:
                        pass

    return width_cm, height_cm


def calculate_surface_metrics(surface, product, room_width, room_depth, room_height):
    sw, sh = get_surface_dimensions(surface, room_width, room_depth, room_height)
    area = sw * sh

    if area <= 0 or product is None:
        return {
            "surface": surface,
            "surface_label": SURFACE_LABELS.get(surface, surface),
            "surface_width_m": round(sw, 2),
            "surface_height_m": round(sh, 2),
            "area_m2": round(area, 2),
            "area_with_reserve_m2": 0.0,
            "tile_width_cm": DEFAULT_TILE_WIDTH_CM,
            "tile_height_cm": DEFAULT_TILE_HEIGHT_CM,
            "tiles_count": 0,
            "packs_count": 0,
            "price_per_m2": 0.0,
            "total_price": 0.0,
            "product_id": None,
        }

    tile_w_cm, tile_h_cm = extract_tile_size_cm(product)
    tile_area_m2 = (tile_w_cm / 100.0) * (tile_h_cm / 100.0)
    if tile_area_m2 <= 0:
        tile_area_m2 = 0.36

    area_with_reserve = area * (1.0 + DEFAULT_RESERVE_PERCENT / 100.0)
    tiles_count = int(round(area_with_reserve / tile_area_m2 + 0.4999))
    pcs_per_pack = max(1, int(round(1.44 / tile_area_m2)))
    packs_count = max(1, int(round(tiles_count / pcs_per_pack + 0.4999)))

    price_per_m2 = float(product.price)
    total_price = area_with_reserve * price_per_m2

    return {
        "surface": surface,
        "surface_label": SURFACE_LABELS.get(surface, surface),
        "surface_width_m": round(sw, 2),
        "surface_height_m": round(sh, 2),
        "area_m2": round(area, 2),
        "area_with_reserve_m2": round(area_with_reserve, 2),
        "tile_width_cm": round(tile_w_cm, 1),
        "tile_height_cm": round(tile_h_cm, 1),
        "tiles_count": tiles_count,
        "packs_count": packs_count,
        "price_per_m2": round(price_per_m2, 2),
        "total_price": round(total_price, 2),
        "product_id": product.id,
    }


def serialize_catalog_product(product):
    width_cm, height_cm = extract_tile_size_cm(product)
    image_url = ""
    try:
        main_img = product.main_image
        if main_img:
            image_url = main_img.url
    except Exception:
        image_url = ""

    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "brand": product.brand.name if product.brand else "Профи Плитка",
        "price": float(product.price),
        "stock": product.stock,
        "tile_width_cm": width_cm,
        "tile_height_cm": height_cm,
        "image_url": image_url,
        "category": product.category.name if product.category else "",
        "url": product.get_absolute_url(),
    }


def get_designer_catalog(limit=120):
    qs = (
        Product.objects.filter(is_active=True)
        .select_related("category", "brand")
        .prefetch_related("images", "attribute_values__attribute")
        .order_by("-is_featured", "-created_at")[:limit]
    )
    return [serialize_catalog_product(p) for p in qs]