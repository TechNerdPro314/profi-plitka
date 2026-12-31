# Профи Плитка (Profi Plitka) — Django Production Ready

Интернет-магазин керамической плитки, керамогранита, мозаики и сантехники с **3D-дизайнером помещений** и чёрно-белым минималистичным интерфейсом (вдохновлённым bestceramic.ru).

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-5.x-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)
![Redis](https://img.shields.io/badge/Redis-7-red)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)
![Celery](https://img.shields.io/badge/Celery-Async-success)
![Three.js](https://img.shields.io/badge/Three.js-3D%20Planner-black)

---

## О проекте

**Профи Плитка** — production-ready eCommerce-платформа для продажи плитки и керамогранита с высокими нагрузками, каталогом, корзиной, оформлением заказов, оплатой (YooKassa), сравнением товаров, SEO-модулем и интерактивным **3D-дизайнером комнаты**.

### Ключевые возможности

- **Каталог плитки и керамогранита**: категории, бренды, атрибуты (размер, цвет, форма), фильтрация, сортировка, поиск.
- **Дизайн интерфейса**: чёрно-белая тема, структура главной страницы по паттерну bestceramic.ru (hero-баннер, популярные категории и коллекции, преимущества, хиты продаж, новинки, распродажа, цвета и формы плитки, менеджеры, новости, рекомендации).
- **3D-дизайнер помещений**:
  - построение комнаты по размерам (ширина × глубина × высота);
  - выбор плитки из каталога и наложение её текстуры на пол и стены;
  - переключение 3D / 2D (вид сверху);
  - масштабирование текстуры по реальному размеру плитки;
  - автоматический расчёт площади, количества плитки, запаса 10%, стоимости по поверхностям;
  - сохранение и загрузка дизайн-проектов в БД (для авторизованных и гостей по session_key);
  - добавление рассчитанной плитки в корзину;
  - открытие дизайнера с конкретным товаром по кнопке `3D` из карточки товара.
- **Корзина и заказы**: гостевая и пользовательская корзина с синхронизацией при входе, купоны, способы доставки, расчёт итоговой цены.
- **Сравнение товаров**: таблица характеристик, добавление/удаление.
- **Отзывы**: рейтинг, модерация.
- **Импорт товаров**: Excel/CSV через Celery-задачи и профили импорта.
- **SEO**: sitemap.xml, robots.txt, canonical, Open Graph, Twitter Card, Schema.org JSON-LD (Product, Category, Brand, Organization, BreadcrumbList, WebSite), SEO-поля у категорий, брендов и товаров.
- **Инфраструктура**: Docker Compose, PostgreSQL, Redis, Celery, Gunicorn, WhiteNoise, health-check `/ht/`.

---

## Стек технологий

| Технология | Назначение |
|---|---|
| Python 3.12 | Backend |
| Django 5.x | Web framework |
| PostgreSQL 16 | Основная БД |
| Redis 7 | Кэш + брокер Celery |
| Celery | Асинхронные задачи |
| Docker Compose | Локальное и серверное окружение |
| Gunicorn | Production WSGI |
| WhiteNoise | Раздача статики |
| CKEditor | RichText-описание товаров и категорий |
| Crispy Forms + Bootstrap 5 | Формы |
| Django Import Export / openpyxl | Импорт товаров |
| Sentry | Мониторинг ошибок |
| Three.js | 3D-дизайнер помещений |

---

## Структура проекта

```text
profi_plitka/
├── apps/
│   ├── api/            # REST/JSON API
│   ├── cart/           # Корзина (сессия + БД)
│   ├── catalog/        # Каталог: Category, Brand, Product, Attribute
│   ├── comparison/     # Сравнение товаров
│   ├── core/           # Базовые настройки админки, middleware, health-check
│   ├── designer/       # 3D-дизайнер помещений (модели, API, расчёты)
│   ├── importer/       # Импорт товаров из Excel
│   ├── notifications/  # Email/Telegram уведомления
│   ├── orders/         # Заказы
│   ├── payments/       # YooKassa
│   ├── promotions/     # Купоны и акции
│   ├── reviews/        # Отзывы
│   ├── seo/            # Sitemap, robots, JSON-LD
│   └── users/          # Пользователи
├── config/
│   ├── settings/       # base.py, dev.py, prod.py
│   ├── urls.py
│   ├── wsgi.py
│   └── celery.py
├── docker/
│   ├── django.Dockerfile
│   ├── celery.Dockerfile
│   ├── docker-compose.yml
│   └── entrypoint.sh
├── templates/
│   ├── base.html
│   ├── partials/
│   │   ├── _header.html
│   │   ├── _footer.html
│   │   ├── _messages.html
│   │   ├── _breadcrumbs.html
│   │   ├── _product_card.html
│   │   └── _collection_card.html
│   ├── catalog/
│   │   ├── home.html
│   │   ├── product_list.html
│   │   └── product_detail.html
│   └── designer/
│       └── planner.html
├── static/
│   ├── css/theme.css
│   ├── js/cart.js
│   ├── js/catalog.js
│   └── designer/
│       ├── css/planner.css
│       └── js/planner.js
├── media/
├── requirements/
├── manage.py
├── render.yaml
└── README.md