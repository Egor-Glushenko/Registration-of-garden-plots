"""Class-based views of the registry (PR13, PR14).

The pages are built on ``TemplateView``, ``ListView``, ``DetailView``,
``CreateView`` and ``UpdateView``; the repeated parts (titles, pagination,
filter form) live in ``DataMixin``. Access rules of PR14: registry data is
edited by staff only, leases belong to the owner profile of the user.
"""
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    RedirectView,
    TemplateView,
    UpdateView,
    View,
)

from . import queries, services
from .forms import (
    LeaseFilterForm,
    LeaseForm,
    OwnerFilterForm,
    OwnerForm,
    PaymentFilterForm,
    PaymentForm,
    PlotFilterForm,
    PlotForm,
)
from .mixins import DataMixin, FormPageMixin, OwnerScopeMixin, StaffRequiredMixin
from .models import Lease, Owner, Payment, Plot


class PlotListView(DataMixin, ListView):
    """Plot registry with the filter form, sorting and pagination."""

    model = Plot
    template_name = "registry/plots.html"
    context_object_name = "plots"
    filter_form_class = PlotFilterForm
    page_title = "Садовые участки"
    page_intro = "Площадь, статус, владелец и финансовая дисциплина."

    def get_queryset(self):
        queryset = queries.plot_queryset(
            status=self.filter_value("status", ""),
            query=self.filter_value("q", ""),
            ordering=self.filter_value("ordering", queries.DEFAULT_PLOT_ORDERING),
            area_min=self.filter_value("area_min"),
        )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_filters"] = any(
            self.filter_value(key) for key in ("status", "q", "area_min")
        )
        return context


class PlotDetailView(DataMixin, DetailView):
    """Plot card: owner, lease history and the latest payments."""

    model = Plot
    template_name = "registry/plot_detail.html"
    context_object_name = "plot"
    page_title = "Карточка участка"
    page_intro = "Карточка участка, владелец и связанные записи реестра."

    def get_queryset(self):
        return Plot.objects.select_related("owner").prefetch_related("leases__owner")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        plot = context["plot"]
        context["page_title"] = f"Участок № {plot.plot_number}"
        context["leases"] = plot.leases.select_related("owner")
        context["payments"] = plot.owner.payments.posted()[:5] if plot.owner_id else []
        return context


class PlotLegacyRedirectView(RedirectView):
    """Numeric address of the PR7 era, permanently redirected to the slug."""

    permanent = True

    def get_redirect_url(self, *args, **kwargs):
        plot = get_object_or_404(Plot, pk=kwargs["plot_id"])
        return plot.get_absolute_url()


class PlotCreateView(StaffRequiredMixin, FormPageMixin, CreateView):
    """Create a plot through PlotForm."""

    model = Plot
    form_class = PlotForm
    template_name = "registry/form_page.html"
    page_title = "Новый участок"
    page_intro = "Заполните сведения об участке. Подсказки полей описывают проверки реестра."
    submit_label = "Сохранить участок"
    cancel_url_name = "registry:plots"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Участок № {self.object.plot_number} добавлен в реестр.")
        return response


class PlotUpdateView(StaffRequiredMixin, FormPageMixin, UpdateView):
    """Edit a plot; the image can be replaced or kept."""

    model = Plot
    form_class = PlotForm
    template_name = "registry/form_page.html"
    page_intro = "Изменение карточки участка. История аренды и платежи сохраняются."
    submit_label = "Сохранить изменения"
    cancel_url_name = "registry:plots"

    def get_page_title(self):
        return f"Участок № {self.object.plot_number}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.get_page_title()
        context["page_title"] = self.get_page_title()
        context["plot"] = self.object
        context["cancel_url"] = self.object.get_absolute_url()
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Данные участка № {self.object.plot_number} сохранены.")
        return response


class OwnerListView(DataMixin, ListView):
    """Owner registry with aggregated figures."""

    model = Owner
    template_name = "registry/owners.html"
    context_object_name = "owners"
    filter_form_class = OwnerFilterForm
    page_title = "Владельцы"
    page_intro = "Контактные сведения и обязательства по участкам."

    def get_queryset(self):
        return queries.owner_queryset(query=self.filter_value("q", ""))


class OwnerCreateView(StaffRequiredMixin, FormPageMixin, CreateView):
    model = Owner
    form_class = OwnerForm
    template_name = "registry/form_page.html"
    success_url = reverse_lazy("registry:owners")
    page_title = "Новый владелец"
    page_intro = "Контактные данные владельца. Участки закрепляются в карточке участка."
    submit_label = "Сохранить владельца"
    cancel_url_name = "registry:owners"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Владелец «{self.object.full_name}» добавлен.")
        return response


class OwnerUpdateView(StaffRequiredMixin, FormPageMixin, UpdateView):
    model = Owner
    form_class = OwnerForm
    template_name = "registry/form_page.html"
    success_url = reverse_lazy("registry:owners")
    page_intro = "Изменение контактных данных владельца."
    submit_label = "Сохранить изменения"
    cancel_url_name = "registry:owners"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.object.full_name
        context["page_title"] = self.object.full_name
        context["owner"] = self.object
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Данные владельца «{self.object.full_name}» сохранены.")
        return response


class PaymentListView(DataMixin, ListView):
    """Payment history with search, state filter and period."""

    model = Payment
    template_name = "registry/payments.html"
    context_object_name = "payments"
    filter_form_class = PaymentFilterForm
    page_title = "Платежи"
    page_intro = "История поступлений с привязкой к владельцам."

    def get_queryset(self):
        return queries.payment_queryset(
            query=self.filter_value("q", ""),
            status=self.filter_value("status", ""),
            ordering=self.filter_value("ordering", queries.DEFAULT_PAYMENT_ORDERING),
            date_from=self.filter_value("date_from"),
            date_to=self.filter_value("date_to"),
        )


class PaymentCreateView(StaffRequiredMixin, FormPageMixin, CreateView):
    model = Payment
    form_class = PaymentForm
    template_name = "registry/form_page.html"
    success_url = reverse_lazy("registry:payments")
    page_title = "Новый платёж"
    page_intro = "Платёж привязывается к владельцу и учитывается в статистике."
    submit_label = "Зарегистрировать платёж"
    cancel_url_name = "registry:payments"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Платёж на {self.object.amount} ₽ зарегистрирован.")
        return response


class LeaseListView(OwnerScopeMixin, DataMixin, ListView):
    """Lease register: active leases block a plot, cancelled ones do not.

    A regular user sees only own leases; staff sees every record.
    """

    model = Lease
    template_name = "registry/leases.html"
    context_object_name = "leases"
    filter_form_class = LeaseFilterForm
    page_title = "Аренда участков"
    page_intro = "Ваши аренды: только активная запись блокирует участок."

    def get_queryset(self):
        queryset = queries.lease_queryset(
            plot=self.filter_value("plot"),
            status=self.filter_value("status", ""),
            date_from=self.filter_value("date_from"),
            date_to=self.filter_value("date_to"),
            ordering=self.filter_value("ordering", queries.DEFAULT_LEASE_ORDERING),
        )
        return self.scoped(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_staff_view"] = self.request.user.is_staff
        return context


class LeaseDetailView(OwnerScopeMixin, DataMixin, DetailView):
    """Lease card; a foreign record is hidden behind 404."""

    model = Lease
    template_name = "registry/lease_detail.html"
    context_object_name = "lease"
    page_title = "Карточка аренды"
    page_intro = "Период, арендатор и состояние записи."

    def get_queryset(self):
        return self.scoped(Lease.objects.with_related())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Аренда участка № {self.object.plot.plot_number}"
        return context


class LeaseCreateView(OwnerScopeMixin, FormPageMixin, CreateView):
    """Register a lease; the tenant is the owner profile of the current user."""

    model = Lease
    form_class = LeaseForm
    template_name = "registry/form_page.html"
    page_title = "Новая аренда участка"
    page_intro = "Участок нельзя арендовать дважды на пересекающиеся даты."
    submit_label = "Оформить аренду"
    cancel_url_name = "registry:leases"

    def get_initial(self):
        initial = super().get_initial()
        plot_id = self.request.GET.get("plot")
        if plot_id:
            initial["plot"] = plot_id
        return initial

    def get_success_url(self):
        return reverse("registry:lease_detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        form.instance.owner = services.get_or_create_owner(self.request.user)
        with transaction.atomic():
            self.object = services.save_lease(form.save())
        messages.success(
            self.request,
            f"Аренда участка № {self.object.plot.plot_number} оформлена на период "
            f"{self.object.start_date:%d.%m.%Y}–{self.object.end_date:%d.%m.%Y}.",
        )
        return redirect(self.get_success_url())


class LeaseUpdateView(OwnerScopeMixin, FormPageMixin, UpdateView):
    """Edit own lease; the edited record is excluded from the availability check."""

    model = Lease
    form_class = LeaseForm
    template_name = "registry/form_page.html"
    page_intro = "Проверка занятости не учитывает редактируемую запись."
    submit_label = "Сохранить изменения"

    def get_queryset(self):
        return self.scoped(Lease.objects.with_related())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        title = f"Аренда участка № {self.object.plot.plot_number}"
        context["title"] = title
        context["page_title"] = title
        context["lease"] = self.object
        return context

    def get_cancel_url(self):
        return reverse("registry:lease_detail", kwargs={"pk": self.object.pk})

    def get_success_url(self):
        return reverse("registry:lease_detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        with transaction.atomic():
            self.object = services.save_lease(form.save())
        messages.success(self.request, "Изменения аренды сохранены.")
        return redirect(self.get_success_url())


class LeaseCancelView(OwnerScopeMixin, DataMixin, View):
    """Cancel own lease with POST only; a GET request receives 405."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        lease = get_object_or_404(
            self.scoped(Lease.objects.with_related()), pk=kwargs["pk"]
        )
        services.cancel_lease(lease)
        messages.warning(
            request,
            f"Аренда участка № {lease.plot.plot_number} отменена. "
            "Статус участка обновлён, запись сохранена в архиве.",
        )
        return redirect("registry:leases")


class PaymentCancelView(StaffRequiredMixin, View):
    """Cancel a payment with POST only; the record stays in the history."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        payment = get_object_or_404(Payment.objects.with_owner(), pk=kwargs["pk"])
        services.cancel_payment(payment)
        messages.warning(
            request,
            f"Платёж от {payment.payment_date:%d.%m.%Y} отменён. Запись сохранена в истории.",
        )
        return redirect("registry:payments")


class StatisticsView(DataMixin, TemplateView):
    """Analytics page built on aggregate() and grouped queries."""

    template_name = "registry/statistics.html"
    page_title = "Статистика реестра"
    page_intro = "Сводные показатели по участкам, владельцам, аренде и задолженности."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["stats"] = queries.statistics()
        return context
