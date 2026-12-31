from decimal import Decimal

from django.db.models import Avg, Count, Q
from django.views.generic import DetailView, ListView, TemplateView

from apps.reviews.forms import ReviewForm
from apps.seo.services import SEOContextProcessor

from .models import Attribute, Brand, Category, Product, ProductAttributeValue


def _build_product_cards(queryset):
    cards = []
    for p in queryset:
        size_val = ""
        for av in p.attribute_values.all():
            if "размер" in av.attribute.name.lower() or "size" in av.attribute.slug.lower():
                size_val = av.value
                break
        cards.append(
            {
                "id": p.id,
                "name": p.name,
                "slug": p.slug,
                "sku": p.sku,
                "url": p.get_absolute_url(),
                "price": int(p.price),
                "old_price": int(p.price * Decimal("1.15")) if p.is_featured else None,
                "stock": p.stock,
                "brand": p.brand.name if p.brand else "Профи Плитка",
                "country": "Россия",
                "size": size_val or "60x60 см",
                "image": p.main_image.url if p.main_image else "",
                "is_featured": p.is_featured,
                "is_new": True,
            }
        )
    return cards


class HomePageView(TemplateView):
    template_name = "catalog/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Категории
        db_categories = list(
            Category.objects.filter(is_active=True).exclude(slug="")[:8]
        )
        default_categories = [
            {
                "name": "ПЛИТКА",
                "slug": "plitka",
                "subtitle": "облицовка стен и уютная керамика",
                "url": "/products/?category=plitka",
                "image": "",
            },
            {
                "name": "КЕРАМОГРАНИТ",
                "slug": "keramogranit",
                "subtitle": "для пола и влажных зон",
                "url": "/products/?category=keramogranit",
                "image": "",
            },
            {
                "name": "МОЗАИКА",
                "slug": "mozaika",
                "subtitle": "эффектная мозаичная плитка",
                "url": "/products/?category=mozaika",
                "image": "",
            },
            {
                "name": "ПЛИТКА НА ПОЛ",
                "slug": "plitka-na-pol",
                "subtitle": "надежное основание для любого интерьера",
                "url": "/products/?category=plitka-na-pol",
                "image": "",
            },
        ]
        if db_categories:
            popular_categories = []
            for idx, cat in enumerate(db_categories[:4]):
                popular_categories.append(
                    {
                        "name": cat.name.upper(),
                        "slug": cat.slug,
                        "subtitle": f"коллекции {cat.name.lower()} для интерьера",
                        "url": cat.get_absolute_url(),
                        "image": cat.image.url if cat.image else "",
                    }
                )
        else:
            popular_categories = default_categories

        context["categories"] = (
            db_categories
            or Category.objects.filter(is_active=True).exclude(slug="")[:8]
        )
        context["popular_categories"] = popular_categories
        context["brands"] = Brand.objects.filter(is_active=True).exclude(slug="")[:10]

        # Товары из БД
        base_qs = (
            Product.objects.filter(is_active=True)
            .select_related("category", "brand")
            .prefetch_related("images", "attribute_values__attribute")
        )

        featured_qs = base_qs.filter(is_featured=True)[:8]
        if not featured_qs:
            featured_qs = base_qs.order_by("-created_at")[:8]

        hits_qs = (
            base_qs.filter(is_featured=True)[:4]
            or base_qs.order_by("-created_at")[:4]
        )
        new_qs = base_qs.order_by("-created_at")[:4]
        sale_qs = base_qs.order_by("price")[:4]
        recommended_qs = base_qs.order_by("-stock")[:4]

        context["featured_products"] = featured_qs
        context["hit_products"] = _build_product_cards(hits_qs)
        context["new_products"] = _build_product_cards(new_qs)
        context["sale_products"] = _build_product_cards(sale_qs)

        # Коллекции (на базе товаров/брендов + демо-фолбэк как на скриншотах)
        if featured_qs:
            cols = []
            for p in featured_qs[:4]:
                cols.append(
                    {
                        "name": p.name,
                        "brand": p.brand.name if p.brand else "Laparet",
                        "tag": "Широкоформат",
                        "price_from": int(p.price),
                        "stock": p.stock > 0,
                        "image": p.main_image.url if p.main_image else "",
                        "url": p.get_absolute_url(),
                    }
                )
        else:
            cols = [
                {
                    "name": "Magic",
                    "brand": "Laparet",
                    "tag": "Широкоформат",
                    "price_from": 1592,
                    "stock": True,
                    "image": "",
                    "url": "/products/",
                },
                {
                    "name": "Oxide",
                    "brand": "Laparet",
                    "tag": "Широкоформат",
                    "price_from": 1450,
                    "stock": True,
                    "image": "",
                    "url": "/products/",
                },
                {
                    "name": "Arcada",
                    "brand": "Laparet",
                    "tag": "Широкоформат",
                    "price_from": 1295,
                    "stock": True,
                    "image": "",
                    "url": "/products/",
                },
                {
                    "name": "Mars",
                    "brand": "Laparet",
                    "tag": "Широкоформат",
                    "price_from": 1117,
                    "stock": True,
                    "image": "",
                    "url": "/products/",
                },
            ]

        hit_collections = [
            {
                "name": "Estima Emotion Bloom",
                "brand": "Estima",
                "tag": "Широкоформат",
                "price_from": 12000,
                "stock": True,
                "image": "",
                "url": "/products/",
            },
            {
                "name": "Tulip",
                "brand": "Kerama Marazzi",
                "tag": "Широкоформат",
                "price_from": 3490,
                "stock": True,
                "image": "",
                "url": "/products/",
            },
            {
                "name": "Традиция Ретро",
                "brand": "Kerama Marazzi",
                "tag": "Широкоформат",
                "price_from": 3990,
                "stock": True,
                "image": "",
                "url": "/products/",
            },
            {
                "name": "Skala",
                "brand": "Kerama Marazzi",
                "tag": "Широкоформат",
                "price_from": 2790,
                "stock": True,
                "image": "",
                "url": "/products/",
            },
        ]
        if cols:
            hit_collections = cols

        context["popular_collections"] = cols
        context["hit_collections"] = hit_collections
        context["recommended_collections"] = hit_collections

        # Преимущества
        context["advantages"] = [
            {"num": "200", "text": "Дилеров в 40 городах + письма"},
            {"num": "Более 30000", "text": "На товары 2025 года"},
            {"num": "10 секунд", "text": "От заявки до счета на оплату"},
            {"num": "1 день", "text": "Доставка по Москве и области"},
        ]

        # Менеджеры
        context["managers"] = [
            {
                "name": "Вадим Королёв",
                "role": "Персональный менеджер",
                "image": "",
            },
            {
                "name": "Андрей Марин",
                "role": "Специалист по подбору",
                "image": "",
            },
            {
                "name": "Дарья Фомичева",
                "role": "Дизайнер-консультант",
                "image": "",
            },
        ]

        # Новости
        context["news_list"] = [
            {
                "date": "09.04.2025",
                "title": "Цианские Декоры И Осенс: Новые Коллекции Плитки Global Tile",
                "image": "",
            },
            {
                "date": "09.04.2025",
                "title": "Розовый Камень. Зеленый Мрамор И Не Только",
                "image": "",
            },
            {
                "date": "09.04.2025",
                "title": "Три Новые Коллекции Alma Ceramica В Формате 30x60 См",
                "image": "",
            },
        ]

        site_url = self.request.build_absolute_uri("/")
        context["seo_meta"] = {
            "title": "Профи Плитка — интернет-магазин керамической плитки и керамогранита",
            "description": "Керамическая плитка, керамогранит и мозаика ведущих брендов. Доставка по Москве и России.",
            "keywords": "профи плитка, керамогранит, керамическая плитка, мозаика, сантехника",
        }
        context["page_title"] = (
            "Профи Плитка — интернет-магазин керамической плитки и керамогранита"
        )
        context["breadcrumbs_items"] = [
            {"name": "Главная", "url": site_url.rstrip("/")}
        ]
        context["seo_jsonld_schemas"] = SEOContextProcessor.get_jsonld_schema(
            self.request
        )
        return context


class ProductListView(ListView):
    model = Product
    template_name = "catalog/product_list.html"
    context_object_name = "products"
    paginate_by = 24

    SORT_OPTIONS = {
        "price_asc": "price",
        "price_desc": "-price",
        "newest": "-created_at",
        "popular": "-is_featured",
    }

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True)
            .select_related("brand", "category")
            .prefetch_related("images")
        )
        selected_categories = [
            c.strip() for c in self.request.GET.getlist("category") if c.strip()
        ]
        if selected_categories:
            qs = qs.filter(category__slug__in=selected_categories)

        selected_brands = [
            b.strip() for b in self.request.GET.getlist("brand") if b.strip()
        ]
        if selected_brands:
            qs = qs.filter(brand__slug__in=selected_brands)

        search = self.request.GET.get("q", "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(sku__icontains=search)
                | Q(supplier_sku__icontains=search)
                | Q(brand__name__icontains=search)
                | Q(category__name__icontains=search)
            )

        price_min = self.request.GET.get("price_min", "").strip()
        price_max = self.request.GET.get("price_max", "").strip()
        if price_min:
            qs = qs.filter(price__gte=price_min)
        if price_max:
            qs = qs.filter(price__lte=price_max)

        for key in self.request.GET:
            if key.startswith("attr_"):
                attr_slug = key[5:]
                values = [
                    v.strip() for v in self.request.GET.getlist(key) if v.strip()
                ]
                if values:
                    qs = qs.filter(
                        attribute_values__attribute__slug=attr_slug,
                        attribute_values__value__in=values,
                    )

        self.base_queryset = qs
        sort_param = self.request.GET.get("sort", "newest")
        if sort_param == "popular":
            qs = qs.order_by("-is_featured", "-created_at")
        else:
            order_field = self.SORT_OPTIONS.get(sort_param, "-created_at")
            qs = qs.order_by(order_field)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(is_active=True).exclude(
            slug=""
        )
        context["brands"] = Brand.objects.filter(is_active=True).exclude(slug="")
        selected_categories = [
            c.strip() for c in self.request.GET.getlist("category") if c.strip()
        ]
        selected_brands = [
            b.strip() for b in self.request.GET.getlist("brand") if b.strip()
        ]
        context["selected_categories"] = selected_categories
        context["selected_brands"] = selected_brands
        context["current_sort"] = self.request.GET.get("sort", "newest")

        selected_attrs = {}
        for key in self.request.GET:
            if key.startswith("attr_"):
                values = [
                    v.strip() for v in self.request.GET.getlist(key) if v.strip()
                ]
                if values:
                    selected_attrs[key] = values
        context["selected_attrs"] = selected_attrs

        if hasattr(self, "base_queryset"):
            attribute_qs = Attribute.objects.filter(
                productattributevalue__product__in=self.base_queryset
            ).distinct()
            filter_attributes = []
            for attr in attribute_qs:
                values = (
                    ProductAttributeValue.objects.filter(
                        attribute=attr, product__in=self.base_queryset
                    )
                    .values_list("value", flat=True)
                    .distinct()
                    .order_by("value")
                )
                if values:
                    filter_attributes.append(
                        {"attribute": attr, "values": list(values)}
                    )
            context["filter_attributes"] = filter_attributes
        else:
            context["filter_attributes"] = []

        params = self.request.GET.copy()
        params.pop("page", None)
        params.pop("sort", None)
        context["filter_params"] = params.urlencode()

        site_url = self.request.build_absolute_uri("/")
        if len(selected_categories) == 1:
            category = Category.objects.filter(
                slug=selected_categories[0], is_active=True
            ).first()
            if category:
                context["current_category"] = category
                context["page_title"] = category.get_seo_title()
                context["seo_meta"] = {
                    "title": category.get_seo_title(),
                    "description": category.get_seo_description(),
                    "keywords": category.seo_keywords
                    or f"{category.name}, профи плитка",
                }
                context["breadcrumbs_items"] = [
                    {"name": "Главная", "url": site_url.rstrip("/")},
                    {"name": "Каталог", "url": f"{site_url}products/"},
                    {
                        "name": category.name,
                        "url": f"{site_url}{category.get_absolute_url()}",
                    },
                ]
                context["seo_jsonld_schemas"] = SEOContextProcessor.get_jsonld_schema(
                    self.request, category=category
                )
                return context

        if len(selected_brands) == 1:
            brand = Brand.objects.filter(
                slug=selected_brands[0], is_active=True
            ).first()
            if brand:
                context["current_brand"] = brand
                context["page_title"] = brand.get_seo_title()
                context["seo_meta"] = {
                    "title": brand.get_seo_title(),
                    "description": brand.get_seo_description(),
                    "keywords": brand.seo_keywords
                    or f"{brand.name}, профи плитка",
                }
                context["breadcrumbs_items"] = [
                    {"name": "Главная", "url": site_url.rstrip("/")},
                    {"name": "Каталог", "url": f"{site_url}products/"},
                    {
                        "name": brand.name,
                        "url": f"{site_url}{brand.get_absolute_url()}",
                    },
                ]
                context["seo_jsonld_schemas"] = SEOContextProcessor.get_jsonld_schema(
                    self.request, brand=brand
                )
                return context

        context["page_title"] = "Каталог плитки и керамогранита — Профи Плитка"
        context["seo_meta"] = {
            "title": "Каталог плитки и керамогранита — Профи Плитка",
            "description": "Керамическая плитка, керамогранит, мозаика в наличии.",
            "keywords": "плитка, керамогранит, мозаика, каталог",
        }
        context["breadcrumbs_items"] = [
            {"name": "Главная", "url": site_url.rstrip("/")},
            {"name": "Каталог"},
        ]
        context["seo_jsonld_schemas"] = SEOContextProcessor.get_jsonld_schema(
            self.request
        )
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = "catalog/product_detail.html"
    context_object_name = "product"
    queryset = Product.objects.select_related("category", "brand").prefetch_related(
        "images", "attribute_values__attribute"
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["related_products"] = (
            Product.objects.filter(category=self.object.category, is_active=True)
            .select_related("brand", "category")
            .prefetch_related("images")
            .exclude(id=self.object.id)[:4]
        )
        rating_data = self.object.reviews.filter(status="approved").aggregate(
            avg_rating=Avg("rating"), total_reviews=Count("id")
        )
        context["avg_rating"] = rating_data["avg_rating"] or 0
        context["total_reviews"] = rating_data["total_reviews"] or 0
        context["reviews"] = (
            self.object.reviews.filter(status="approved")
            .select_related("user")
            .order_by("-created_at")
        )

        product_ids = self.request.session.get("recently_viewed", [])
        if self.object.id not in product_ids:
            product_ids.insert(0, self.object.id)
        self.request.session["recently_viewed"] = product_ids[:20]
        context["recently_viewed_products"] = (
            Product.objects.filter(id__in=product_ids, is_active=True)
            .select_related("brand", "category")
            .prefetch_related("images")
            .exclude(id=self.object.id)[:8]
        )
        context["review_form"] = ReviewForm()

        site_url = self.request.build_absolute_uri("/")
        context["page_title"] = (
            self.object.seo_title or f"{self.object.name} — Профи Плитка"
        )
        context["seo_meta"] = {
            "title": self.object.seo_title
            or f"{self.object.name} — Профи Плитка",
            "description": self.object.seo_description
            or self.object.short_description
            or f"{self.object.name} в Профи Плитка",
            "keywords": self.object.seo_keywords
            or f"{self.object.name}, {self.object.brand.name if self.object.brand else ''}",
        }
        breadcrumbs = [
            {"name": "Главная", "url": site_url.rstrip("/")},
            {"name": "Каталог", "url": f"{site_url}products/"},
        ]
        if self.object.category:
            breadcrumbs.append(
                {
                    "name": self.object.category.name,
                    "url": f"{site_url}{self.object.category.get_absolute_url()}",
                }
            )
        breadcrumbs.append(
            {
                "name": self.object.name,
                "url": f"{site_url}{self.object.get_absolute_url()}",
            }
        )
        context["breadcrumbs_items"] = breadcrumbs
        context["seo_jsonld_schemas"] = SEOContextProcessor.get_jsonld_schema(
            self.request, product=self.object
        )
        return context