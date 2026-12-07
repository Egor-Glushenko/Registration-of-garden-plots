from django.urls import path

from . import views

app_name = "registry"

urlpatterns = [
    path("plots/", views.PlotListView.as_view(), name="plots"),
    path("plots/add/", views.PlotCreateView.as_view(), name="plot_create"),
    path("plots/id/<int:plot_id>/", views.PlotLegacyRedirectView.as_view(), name="plot_detail_legacy"),
    path("plots/<slug:slug>/", views.PlotDetailView.as_view(), name="plot_detail"),
    path("plots/<slug:slug>/edit/", views.PlotUpdateView.as_view(), name="plot_update"),
    path("owners/", views.OwnerListView.as_view(), name="owners"),
    path("owners/add/", views.OwnerCreateView.as_view(), name="owner_create"),
    path("owners/<int:pk>/edit/", views.OwnerUpdateView.as_view(), name="owner_update"),
    path("payments/", views.PaymentListView.as_view(), name="payments"),
    path("payments/add/", views.PaymentCreateView.as_view(), name="payment_create"),
    path("payments/<int:pk>/cancel/", views.PaymentCancelView.as_view(), name="payment_cancel"),
    path("leases/", views.LeaseListView.as_view(), name="leases"),
    path("leases/add/", views.LeaseCreateView.as_view(), name="lease_create"),
    path("leases/<int:pk>/", views.LeaseDetailView.as_view(), name="lease_detail"),
    path("leases/<int:pk>/edit/", views.LeaseUpdateView.as_view(), name="lease_update"),
    path("leases/<int:pk>/cancel/", views.LeaseCancelView.as_view(), name="lease_cancel"),
    path("statistics/", views.StatisticsView.as_view(), name="statistics"),
]
