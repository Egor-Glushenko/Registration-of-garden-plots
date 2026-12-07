"""Home page and custom error pages (PR13, PR14)."""
from django.shortcuts import render
from django.views.generic import TemplateView

from registry import queries
from registry.mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    """Overview page with the registry counters."""

    template_name = "home/index.html"
    page_title = "Сводка"
    page_intro = "Состояние участков, регистраций, аренды и платежей."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["stats"] = queries.dashboard_stats()
        return context


def not_found(request, exception):
    """404: объект или адрес не найден."""
    return render(request, "404.html", status=404)


def server_error(request):
    """500: непредвиденная ошибка на стороне сервера."""
    return render(request, "500.html", status=500)


def permission_denied(request, exception):
    """403: у пользователя нет прав на действие."""
    return render(request, "403.html", status=403)
