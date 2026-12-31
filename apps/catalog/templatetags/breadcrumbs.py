import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


def _normalize_url(url):
    if not url:
        return ""
    url = str(url).strip()
    if "://" in url:
        scheme, rest = url.split("://", 1)
        rest = re.sub(r"/{2,}", "/", rest)
        return f"{scheme}://{rest}"
    return re.sub(r"/{2,}", "/", url)


@register.simple_tag(takes_context=True)
def render_breadcrumbs(context):
    items = context.get("breadcrumbs_items", [])
    if not items:
        return ""

    parts = []
    total = len(items)
    for i, item in enumerate(items):
        if isinstance(item, dict):
            name = item.get("name", "")
            url = item.get("url")
        else:
            name = str(item)
            url = None

        safe_name = escape(name)
        safe_url = _normalize_url(url) if url else ""

        if i == total - 1 or not safe_url:
            parts.append(
                f'<li class="breadcrumb-item active" aria-current="page">{safe_name}</li>'
            )
        else:
            parts.append(
                f'<li class="breadcrumb-item"><a href="{escape(safe_url)}">{safe_name}</a></li>'
            )

    html = (
        '<nav aria-label="breadcrumb">'
        f'<ol class="breadcrumb">{"".join(parts)}</ol>'
        "</nav>"
    )
    return mark_safe(html)