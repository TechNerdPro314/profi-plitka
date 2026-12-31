import json
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from apps.catalog.models import Product

from .models import DesignProject
from .services import (
    SURFACE_LABELS,
    calculate_surface_metrics,
    get_designer_catalog,
    serialize_catalog_product,
)


def _to_decimal(value, default="0"):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal(default)


def _ensure_session_key(request):
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key


def _project_to_dict(project):
    return {
        "id": project.id,
        "name": project.name,
        "room_width": float(project.room_width),
        "room_depth": float(project.room_depth),
        "room_height": float(project.room_height),
        "config": project.config or {},
        "total_area": float(project.total_area),
        "total_price": float(project.total_price),
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


def planner_view(request):
    product_id = request.GET.get("product_id")
    project_id = request.GET.get("project_id")

    initial_product = None
    if product_id:
        try:
            p = (
                Product.objects.filter(id=int(product_id), is_active=True)
                .select_related("brand", "category")
                .prefetch_related("images", "attribute_values__attribute")
                .first()
            )
            if p:
                initial_product = serialize_catalog_product(p)
        except (ValueError, TypeError):
            initial_product = None

    project_data = None
    if project_id:
        try:
            project_data = _project_to_dict(DesignProject.objects.get(id=int(project_id)))
        except (ValueError, TypeError, DesignProject.DoesNotExist):
            project_data = None

    catalog_products = get_designer_catalog(limit=120)

    context = {
        "page_title": "3D-дизайнер помещения — Профи Плитка",
        "seo_meta": {
            "title": "3D-дизайнер помещения — Профи Плитка",
            "description": "Спроектируйте комнату в 3D, выберите плитку и рассчитайте количество и стоимость материалов.",
            "keywords": "3d дизайн плитка, планировщик комнаты, керамогранит 3d",
        },
        "breadcrumbs_items": [
            {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
            {"name": "3D-дизайнер"},
        ],
        "catalog_products": catalog_products,
        "initial_product": initial_product,
        "project_data": project_data,
        "surface_labels": SURFACE_LABELS,
    }
    return render(request, "designer/planner.html", context)


@require_GET
def api_projects_list(request):
    qs = DesignProject.objects.all()
    if request.user.is_authenticated:
        qs = qs.filter(user=request.user)
    else:
        sk = request.session.session_key
        qs = qs.filter(session_key=sk) if sk else qs.none()

    data = [_project_to_dict(p) for p in qs[:50]]
    return JsonResponse({"success": True, "projects": data})


@require_GET
def api_project_detail(request, project_id):
    project = get_object_or_404(DesignProject, id=project_id)
    if request.user.is_authenticated:
        if project.user_id and project.user_id != request.user.id:
            return JsonResponse({"success": False, "message": "Нет доступа"}, status=403)
    else:
        if project.user_id or (
            project.session_key and project.session_key != request.session.session_key
        ):
            return JsonResponse({"success": False, "message": "Нет доступа"}, status=403)
    return JsonResponse({"success": True, "project": _project_to_dict(project)})


@require_POST
def api_project_save(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"success": False, "message": "Некорректный JSON"}, status=400)

    project_id = payload.get("id")
    name = (payload.get("name") or "Мой дизайн").strip()[:200]
    room_width = _to_decimal(payload.get("room_width", 3.0), "3.0")
    room_depth = _to_decimal(payload.get("room_depth", 2.5), "2.5")
    room_height = _to_decimal(payload.get("room_height", 2.7), "2.7")
    config = payload.get("config") or {}
    total_area = _to_decimal(payload.get("total_area", 0), "0")
    total_price = _to_decimal(payload.get("total_price", 0), "0")

    if project_id:
        project = DesignProject.objects.filter(id=project_id).first()
        if not project:
            return JsonResponse({"success": False, "message": "Проект не найден"}, status=404)
        if request.user.is_authenticated and project.user_id not in (None, request.user.id):
            return JsonResponse({"success": False, "message": "Нет доступа"}, status=403)
    else:
        project = DesignProject()

    if request.user.is_authenticated:
        project.user = request.user
    else:
        project.session_key = _ensure_session_key(request)

    project.name = name
    project.room_width = room_width
    project.room_depth = room_depth
    project.room_height = room_height
    project.config = config
    project.total_area = total_area
    project.total_price = total_price
    project.save()

    return JsonResponse({"success": True, "project": _project_to_dict(project)})


@require_POST
def api_calculate(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"success": False, "message": "Некорректный JSON"}, status=400)

    try:
        room_width = float(payload.get("room_width", 3.0) or 3.0)
        room_depth = float(payload.get("room_depth", 2.5) or 2.5)
        room_height = float(payload.get("room_height", 2.7) or 2.7)
    except (TypeError, ValueError):
        room_width, room_depth, room_height = 3.0, 2.5, 2.7

    surfaces = payload.get("surfaces") or {}

    result = {}
    total_area = 0.0
    total_price = 0.0

    for surface_key in SURFACE_LABELS.keys():
        sdata = surfaces.get(surface_key) or {}
        product_id = sdata.get("product_id")
        product = None
        if product_id:
            try:
                product = (
                    Product.objects.filter(id=int(product_id), is_active=True)
                    .prefetch_related("attribute_values__attribute")
                    .first()
                )
            except (TypeError, ValueError):
                product = None

        metrics = calculate_surface_metrics(
            surface_key, product, room_width, room_depth, room_height
        )
        result[surface_key] = metrics
        if product:
            total_area += metrics["area_with_reserve_m2"]
            total_price += metrics["total_price"]

    return JsonResponse(
        {
            "success": True,
            "surfaces": result,
            "total_area": round(total_area, 2),
            "total_price": round(total_price, 2),
        }
    )