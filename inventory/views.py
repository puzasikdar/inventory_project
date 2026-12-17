from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models.deletion import ProtectedError
from .models import Product, Sale, SaleItem
from .forms import ProductForm
from django.db import transaction
from datetime import timedelta
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncDate
from django.utils import timezone

superuser_required = user_passes_test(lambda u: u.is_superuser)


@login_required
def product_list(request):
    q = request.GET.get("q", "")
    products = Product.objects.select_related("category")
    if q:
        products = products.filter(name__icontains=q)
    return render(request, "inventory/product_list.html", {"products": products, "q": q})


@login_required
@superuser_required
def product_create(request):
    form = ProductForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Product added.")
        return redirect("product_list")
    return render(request, "inventory/product_form.html", {"form": form, "title": "Add product"})


@login_required
@superuser_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, "Product updated.")
        return redirect("product_list")
    return render(request, "inventory/product_form.html", {"form": form, "title": "Edit product"})


@login_required
@superuser_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        try:
            product.delete()
            messages.success(request, "Product deleted.")
        except ProtectedError:
            messages.error(request, "Can't delete: this product has sales history.")
    return redirect("product_list")


@login_required
def sale_create(request):
    products = Product.objects.filter(stock__gt=0).order_by("name")

    if request.method == "POST":
        wanted = {}
        for pid, qty in zip(request.POST.getlist("product"), request.POST.getlist("quantity")):
            if not pid or not qty:
                continue
            try:
                pid, qty = int(pid), int(qty)
            except ValueError:
                continue
            if qty > 0:
                wanted[pid] = wanted.get(pid, 0) + qty

        if not wanted:
            messages.error(request, "Add at least one product with a quantity.")
            return redirect("sale_create")

        try:
            with transaction.atomic():
                sale = Sale.objects.create(sold_by=request.user)
                for pid, qty in wanted.items():
                    product = Product.objects.select_for_update().get(pk=pid)
                    if qty > product.stock:
                        raise ValueError(f"Only {product.stock} of {product.name} in stock.")
                    product.stock -= qty
                    product.save()
                    SaleItem.objects.create(
                        sale=sale, product=product, quantity=qty, unit_price=product.price
                    )
        except Product.DoesNotExist:
            messages.error(request, "That product no longer exists.")
            return redirect("sale_create")
        except ValueError as e:
            messages.error(request, str(e))
            return redirect("sale_create")

        messages.success(request, f"Sale #{sale.pk} recorded. Total: {sale.total()}")
        return redirect("sale_list")

    return render(request, "inventory/sale_form.html", {"products": products})


@login_required
def sale_list(request):
    sales = (
        Sale.objects.select_related("sold_by")
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
    return render(request, "inventory/sale_list.html", {"sales": sales})


@login_required
def product_suggestions(request):
    q = request.GET.get("q", "").strip()
    names = []
    if q:
        names = list(
            Product.objects.filter(name__icontains=q)
            .values_list("name", flat=True)[:5]
        )
    return JsonResponse({"results": names})

LINE_TOTAL = ExpressionWrapper(
    F("quantity") * F("unit_price"),
    output_field=DecimalField(max_digits=12, decimal_places=2),
)


@login_required
def dashboard(request):
    low_stock = [p for p in Product.objects.select_related("category") if p.is_low()]
    revenue = SaleItem.objects.aggregate(t=Sum(LINE_TOTAL))["t"] or 0
    context = {
        "product_count": Product.objects.count(),
        "sale_count": Sale.objects.count(),
        "revenue": revenue,
        "low_stock": low_stock,
    }
    return render(request, "inventory/dashboard.html", context)


@login_required
def sales_chart_data(request):
    start = timezone.localdate() - timedelta(days=6)
    rows = (
        SaleItem.objects.filter(sale__created_at__date__gte=start)
        .annotate(day=TruncDate("sale__created_at"))
        .values("day")
        .annotate(total=Sum(LINE_TOTAL))
        .order_by("day")
    )
    totals = {r["day"]: float(r["total"]) for r in rows}
    labels, values = [], []
    for i in range(7):
        d = start + timedelta(days=i)
        labels.append(d.strftime("%d %b"))
        values.append(totals.get(d, 0))
    return JsonResponse({"labels": labels, "values": values})