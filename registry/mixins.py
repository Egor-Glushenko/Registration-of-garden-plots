"""Reusable mixins for the class-based views of the registry (PR13, PR14).

``DataMixin`` collects the routine operations of the pages: the page title and
intro shown in the template and in the browser tab, the pagination size, the
GET filter form and its validated parameters. ``FormPageMixin`` adds the labels
of the create/edit pages, so every form view looks the same.
"""
from django.contrib import messages
from django.core.paginator import InvalidPage
from django.urls import reverse

from . import queries


class DataMixin:
    """Page title, intro, pagination and the GET filter form."""

    page_title = ""
    page_intro = ""
    paginate_by = queries.PER_PAGE
    filter_form_class = None

    def dispatch(self, request, *args, **kwargs):
        self.filter_form = self._build_filter_form()
        return super().dispatch(request, *args, **kwargs)

    def _build_filter_form(self):
        """Validate GET parameters once per request (PR11 rules kept)."""
        self.filter_data = {}
        if self.filter_form_class is None:
            return None
        if not self.request.GET:
            return self.filter_form_class()
        form = self.filter_form_class(self.request.GET)
        if form.is_valid():
            self.filter_data = dict(form.cleaned_data)
            return form
        messages.warning(self.request, "Параметры фильтра некорректны — показаны все записи.")
        return form

    def filter_value(self, name, default=None):
        return self.filter_data.get(name) or default

    def paginate_queryset(self, queryset, page_size):
        """Fall back to the first page instead of 404 for a broken ``page`` value.

        The rule comes from PR11: a link with ``?page=abc`` must render the list,
        not an error page.
        """
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = self.kwargs.get(self.page_kwarg) or self.request.GET.get(self.page_kwarg) or 1
        try:
            page_number = int(page)
        except (TypeError, ValueError):
            page_number = 1
        try:
            page_obj = paginator.page(page_number)
        except InvalidPage:
            page_obj = paginator.page(1)
        return paginator, page_obj, page_obj.object_list, page_obj.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("page_title", self.page_title)
        context.setdefault("page_intro", self.page_intro)
        if self.filter_form is not None:
            context.setdefault("form", self.filter_form)
        return context


class FormPageMixin(DataMixin):
    """Labels and the cancel link of the create/edit pages."""

    submit_label = "Сохранить"
    cancel_url_name = ""

    def get_cancel_url(self):
        if not self.cancel_url_name:
            return ""
        return reverse(self.cancel_url_name)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("title", self.page_title)
        context.setdefault("intro", self.page_intro)
        context.setdefault("submit_label", self.submit_label)
        context.setdefault("cancel_url", self.get_cancel_url())
        return context
