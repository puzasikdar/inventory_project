from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("products/", views.product_list, name="product_list"),
    path("products/add/", views.product_create, name="product_create"),
    path("products/<int:pk>/edit/", views.product_update, name="product_update"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("sales/new/", views.sale_create, name="sale_create"),
    path("sales/", views.sale_list, name="sale_list"),
    path("api/suggestions/", views.product_suggestions, name="product_suggestions"),
    path("api/sales-chart/", views.sales_chart_data, name="sales_chart_data"),
]