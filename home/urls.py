from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("chart-data/", views.chart_data_view, name="chart_data"),
    path("leads/", views.leads_list, name="leads_list"),
    path("leads/add/", views.lead_create, name="lead_create"),
    path("leads/<int:pk>/edit/", views.lead_edit, name="lead_edit"),
    path("invoices/", views.invoices_list, name="invoices_list"),
    path("invoices/add/", views.invoice_create, name="invoice_create"),
    path("invoices/<int:pk>/edit/", views.invoice_edit, name="invoice_edit"),
    path("invoice/<int:pk>/pdf/", views.generate_invoice_pdf, name="invoice-pdf"),
    path('login/',views.login_view, name='login'),
    path('logout/',views.logout_view, name='logout'),
    path('profile/',views.profile_view, name='profile')
]
