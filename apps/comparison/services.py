class ComparisonService:
    SESSION_KEY = "comparison_list"
    MAX_ITEMS = 4

    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(self.SESSION_KEY, [])
        self.list = []
        for item in raw:
            try:
                pid = int(item)
                if pid not in self.list:
                    self.list.append(pid)
            except (TypeError, ValueError):
                continue

    def _save(self):
        self.session[self.SESSION_KEY] = self.list[: self.MAX_ITEMS]
        self.session.modified = True

    def add(self, product_id):
        try:
            pid = int(product_id)
        except (TypeError, ValueError):
            return False
        if pid in self.list:
            return False
        if len(self.list) >= self.MAX_ITEMS:
            return False
        self.list.append(pid)
        self._save()
        return True

    def remove(self, product_id):
        try:
            pid = int(product_id)
        except (TypeError, ValueError):
            return False
        if pid in self.list:
            self.list.remove(pid)
            self._save()
            return True
        return False

    def clear(self):
        self.list = []
        self.session[self.SESSION_KEY] = []
        self.session.modified = True

    def get_products(self):
        from apps.catalog.models import Product

        if not self.list:
            return []

        qs = (
            Product.objects.filter(id__in=self.list, is_active=True)
            .select_related("category", "brand")
            .prefetch_related("images", "attribute_values__attribute")
        )
        products_map = {p.id: p for p in qs}
        # Сохраняем порядок добавления из сессии
        return [products_map[pid] for pid in self.list if pid in products_map]

    def __iter__(self):
        return iter(self.get_products())

    def __len__(self):
        return len(self.list)

    def has_items(self):
        return len(self.list) > 0

    def is_full(self):
        return len(self.list) >= self.MAX_ITEMS