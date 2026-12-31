import re

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.catalog.models import Product

from .services import ComparisonService


PREFERRED_ATTR_ORDER = [
    ("размер", "Размер"),
    ("size", "Размер"),
    ("формат", "Размер"),
    ("цвет", "Цвет"),
    ("cvet", "Цвет"),
    ("поверхность", "Поверхность"),
    ("poverhnost", "Поверхность"),
    ("страна", "Страна"),
    ("strana", "Страна"),
    ("стиль", "Стиль"),
    ("stil", "Стиль"),
    ("назначение", "Назначение"),
    ("naznachenie", "Назначение"),
]


def _normalize_attr_key(name, slug):
    n = (name or "").strip().lower()
    s = (slug or "").strip().lower()
    for needle, label in PREFERRED_ATTR_ORDER:
        if needle in n or needle in s:
            return label
    return (name or slug or "Характеристика").strip()


def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _clean_redirect_url(request, fallback):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url:
        if next_url.startswith("/") and not next_url.startswith("//"):
            return next_url
        if re.match(r"^https?://", next_url) and request.get_host() in next_url:
            return next_url
    referer = request.META.get("HTTP_REFERER")
    if referer and request.get_host() in referer:
        return referer
    return fallback


def comparison_view(request):
    service = ComparisonService(request)
    products = service.get_products()

    attr_rows_map = {}
    products_data = []

    for product in products:
        attrs = {}
        for av in product.attribute_values.all():
            label = _normalize_attr_key(av.attribute.name, av.attribute.slug)
            val = (av.value or "").strip()
            if val:
                attrs[label] = val
                if label not in attr_rows_map:
                    attr_rows_map[label] = set()
                attr_rows_map[label].add(val)

        main_img = product.main_image
        products_data.append(
            {
                "product": product,
                "attrs": attrs,
                "image_url": main_img.url if main_img else "",
                "in_stock": product.stock > 0,
            }
        )

    preferred_labels = []
    for _, label in PREFERRED_ATTR_ORDER:
        if label in attr_rows_map and label not in preferred_labels:
            preferred_labels.append(label)

    other_labels = sorted(
        [lbl for lbl in attr_rows_map.keys() if lbl not in preferred_labels]
    )
    ordered_labels = preferred_labels + other_labels

    compare_rows = []

    for label in ordered_labels:
        cells = []
        raw_vals = []
        for item in products_data:
            val = item["attrs"].get(label, "—")
            raw_vals.append(val)
            cells.append({"product_id": item["product"].id, "value": val})

        unique_vals = {v for v in raw_vals if v not in ("", "—")}
        compare_rows.append(
            {
                "key": label.lower().replace(" ", "_"),
                "label": label,
                "cells": cells,
                "is_different": len(unique_vals) > 1,
            }
        )

    price_cells = []
    price_set = set()
    for item in products_data:
        p = item["product"]
        price_set.add(p.price)
        price_cells.append(
            {
                "product_id": p.id,
                "value": f"{int(p.price):,} ₽ / м²".replace(",", " "),
            }
        )
    compare_rows.append(
        {
            "key": "price",
            "label": "Цена",
            "cells": price_cells,
            "is_different": len(price_set) > 1,
        }
    )

    stock_cells = []
    stock_set = set()
    for item in products_data:
        p = item["product"]
        in_stock = item["in_stock"]
        stock_set.add(in_stock)
        stock_cells.append(
            {
                "product_id": p.id,
                "value": f"В наличии ({p.stock} шт.)" if in_stock else "Нет в наличии",
            }
        )
    compare_rows.append(
        {
            "key": "stock",
            "label": "Наличие",
            "cells": stock_cells,
            "is_different": len(stock_set) > 1,
        }
    )

    compared_ids = [item["product"].id for item in products_data]
    recommended_products = (
        Product.objects.filter(is_active=True)
        .exclude(id__in=compared_ids)
        .select_related("brand", "category")
        .prefetch_related("images")
        .order_by("-is_featured", "-created_at")[:8]
    )

    breadcrumbs = [
        {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
        {"name": "Сравнение товаров"},
    ]

    remaining_slots = max(0, ComparisonService.MAX_ITEMS - len(products_data))

    return render(
        request,
        "comparison/compare.html",
        {
            "products_data": products_data,
            "products": products,
            "compare_rows": compare_rows,
            "has_products": bool(products_data),
            "recommended_products": recommended_products,
            "max_items": ComparisonService.MAX_ITEMS,
            "remaining_slots": remaining_slots,
            "is_full": service.is_full(),
            "breadcrumbs_items": breadcrumbs,
            "page_title": "Сравнение товаров — Профи Плитка",
            "seo_meta": {
                "title": "Сравнение товаров — Профи Плитка",
                "description": "Сравните характеристики керамической плитки и керамогранита: цена, размер, цвет, поверхность и наличие.",
                "keywords": "сравнение плитки, сравнить керамогранит, характеристики плитки",
            },
        },
    )


@require_POST
def add_to_comparison(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    service = ComparisonService(request)

    if len(service.list) >= ComparisonService.MAX_ITEMS:
        msg = f"Можно сравнить не более {ComparisonService.MAX_ITEMS} товаров"
        if _is_ajax(request):
            return JsonResponse(
                {
                    "success": False,
                    "message": msg,
                    "comparison_count": len(service.list),
                    "in_list": product.id in service.list,
                }
            )
        messages.warning(request, msg)
        return redirect(_clean_redirect_url(request, reverse("comparison:compare")))

    if service.add(product.id):
        msg = f"«{product.name}» добавлен к сравнению"
        added = True
    else:
        msg = f"«{product.name}» уже в списке сравнения"
        added = False

    if _is_ajax(request):
        return JsonResponse(
            {
                "success": True,
                "added": added,
                "message": msg,
                "comparison_count": len(service.list),
                "in_list": True,
            }
        )

    if added:
        messages.success(request, msg)
    else:
        messages.info(request, msg)

    return redirect(_clean_redirect_url(request, reverse("comparison:compare")))


@require_POST
def remove_from_comparison(request, product_id):
    service = ComparisonService(request)
    removed = service.remove(product_id)
    remaining = len(service.list)

    if _is_ajax(request):
        return JsonResponse(
            {
                "success": True,
                "removed": removed,
                "comparison_count": remaining,
                "is_empty": remaining == 0,
            }
        )

    if removed:
        messages.success(request, "Товар удалён из сравнения")
    return redirect("comparison:compare")


@require_POST
def remove_all_comparison(request):
    service = ComparisonService(request)
    service.clear()

    if _is_ajax(request):
        return JsonResponse(
            {
                "success": True,
                "comparison_count": 0,
                "is_empty": True,
            }
        )

    messages.info(request, "Список сравнения очищен")
    return redirect("comparison:compare")