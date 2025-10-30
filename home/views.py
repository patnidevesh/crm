# from django.db.models import Sum
# from django.shortcuts import render
# from .models import Lead, Invoice

# def dashboard_view(request):
#     context = {
#         "leads_count": Lead.objects.count(),
#         "invoices_count": Invoice.objects.count(),
#         "total_revenue": Invoice.objects.filter(paid=True).aggregate(total=Sum("amount"))["total"] or 0,
#         "recent_invoices": Invoice.objects.order_by("-issued_date")[:5],
#     }
#     return render(request, "dashboard/dashboard.html", context)


from django.db.models import Sum, Count, F, FloatField
from django.db.models.functions import TruncMonth
from django.shortcuts import render, get_object_or_404, redirect
from .models import Lead, Invoice, InvoiceItem, UserProfile
from datetime import datetime,timedelta
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from .forms import LeadForm, InvoiceForm, InvoiceItemForm
from django.forms import inlineformset_factory
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django import forms
from .utils import get_gsheet_data

@login_required
def dashboard_view(request):
    user = request.user
    now = timezone.now()
    start_date = now - timedelta(days=365)

    # --- Monthly Aggregations ---
    invoices_by_month = (
        Invoice.objects.filter(issued_date__gte=start_date, paid=True)
        .annotate(month=TruncMonth("issued_date"))
        .values("month")
        .annotate(
            total=Sum(
                F("items__quantity") * F("items__rate"),
                output_field=FloatField()
            )
        )
        .order_by("month")
    )
    revenue_labels = [i["month"].strftime("%b %Y") for i in invoices_by_month]
    revenue_values = [float(i["total"] or 0) for i in invoices_by_month]

    leads_by_month = (
        Lead.objects.filter(created_at__gte=start_date)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )
    leads_labels = [l["month"].strftime("%b %Y") for l in leads_by_month]
    leads_values = [l["count"] for l in leads_by_month]

    # --- Compute Trends (month-over-month change) ---
    def calc_trend(values):
        if len(values) < 2:
            return 0
        prev, curr = values[-2], values[-1]
        return ((curr - prev) / prev * 100) if prev != 0 else 100

    revenue_trend = calc_trend(revenue_values)
    leads_trend = calc_trend(leads_values)

    invoice_counts = [
        Invoice.objects.filter(
            issued_date__year=m["month"].year, issued_date__month=m["month"].month
        ).count()
        for m in invoices_by_month
    ]
    invoice_trend = calc_trend(invoice_counts)

    # --- Total revenue (sum of all paid invoices) ---
    total_revenue = (
        InvoiceItem.objects.filter(invoice__paid=True)
        .aggregate(
            total=Sum(F("quantity") * F("rate"), output_field=FloatField())
        )["total"]
        or 0
    )

    context = {
        "leads_count": Lead.objects.count(),
        "invoices_count": Invoice.objects.count(),
        "total_revenue": total_revenue,
        "recent_invoices": Invoice.objects.select_related("lead").prefetch_related("items").order_by("-issued_date")[:5],
        "revenue_labels": revenue_labels,
        "revenue_values": revenue_values,
        "leads_labels": leads_labels,
        "leads_values": leads_values,
        "revenue_trend": revenue_trend,
        "leads_trend": leads_trend,
        "invoice_trend": invoice_trend,
        "company_logo": user.profile.logo.url if user.profile.logo else None,
        "company_name": user.profile.company_name or user.username,
    }

    return render(request, "dashboard/dashboard.html", context)

# --- Chart View ---
def chart_data_view(request):
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    # Defaults if missing
    now = timezone.now()
    if start_date_str and end_date_str:
        try:
            start_date = timezone.make_aware(datetime.strptime(start_date_str, "%Y-%m-%d"))
            end_date = timezone.make_aware(datetime.strptime(end_date_str, "%Y-%m-%d"))
        except Exception:
            start_date = now - timezone.timedelta(days=180)
            end_date = now
    else:
        start_date = now - timezone.timedelta(days=180)
        end_date = now

    # Revenue by month (sum of InvoiceItem quantity*rate for paid invoices)
    revenue_data = (
        InvoiceItem.objects.filter(invoice__paid=True, invoice__issued_date__range=(start_date, end_date))
        .annotate(month=TruncMonth("invoice__issued_date"))
        .values("month")
        .annotate(total=Sum(F("quantity") * F("rate"), output_field=FloatField()))
        .order_by("month")
    )

    revenue_labels = [r["month"].strftime("%b %Y") for r in revenue_data]
    revenue_values = [float(r["total"] or 0) for r in revenue_data]

    # Leads by month
    leads_data = (
        Lead.objects.filter(created_at__range=(start_date, end_date))
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )
    leads_labels = [r["month"].strftime("%b %Y") for r in leads_data]
    leads_values = [r["count"] for r in leads_data]

    # Persistent stats
    total_leads = Lead.objects.filter(created_at__range=(start_date, end_date)).count()
    total_invoices = Invoice.objects.filter(issued_date__range=(start_date, end_date)).count()
    total_revenue = InvoiceItem.objects.filter(invoice__paid=True, invoice__issued_date__range=(start_date, end_date)).aggregate(
        total=Sum(F("quantity") * F("rate"), output_field=FloatField())
    )["total"] or 0

    return JsonResponse({
        "revenue_labels": revenue_labels,
        "revenue_values": revenue_values,
        "leads_labels": leads_labels,
        "leads_values": leads_values,
        "stats": {
            "total_leads": total_leads,
            "total_invoices": total_invoices,
            "total_revenue": total_revenue
        }
    })

# --- Leads ---

def leads_list(request):
    leads = Lead.objects.all().order_by("-created_at")
    return render(request, "dashboard/leads_list.html", {"leads": leads, "page": "leads"})

def lead_create(request):
    if request.method == "POST":
        form = LeadForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("leads_list")
    else:
        form = LeadForm()
    return render(request, "dashboard/lead_form.html", {"form": form, "page": "leads"})

def lead_edit(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == "POST":
        form = LeadForm(request.POST, instance=lead)
        if form.is_valid():
            form.save()
            return redirect("leads_list")
    else:
        form = LeadForm(instance=lead)
    return render(request, "dashboard/lead_form.html", {"form": form, "page": "leads"})


# --- Invoices ---
def invoices_list(request):
    invoices = Invoice.objects.select_related("lead").order_by("-issued_date")
    return render(request, "dashboard/invoices_list.html", {"invoices": invoices, "page": "invoices"})

def invoice_create(request):
    # ✅ Create formset class outside the request method
    InvoiceItemFormSet = inlineformset_factory(
        Invoice, InvoiceItem, form=InvoiceItemForm, extra=1, can_delete=True
    )

    if request.method == "POST":
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST, prefix="items")

        if form.is_valid():
            invoice = form.save(commit=False)
            invoice.save()

            # Recreate formset with the invoice instance
            formset = InvoiceItemFormSet(request.POST, instance=invoice, prefix="items")

            if formset.is_valid():
                formset.save()
                return redirect("dashboard")  # ✅ redirect to dashboard
            else:
                print("❌ Formset errors:", formset.errors)

        else:
            print("❌ Invoice form errors:", form.errors)

    else:
        form = InvoiceForm()
        formset = InvoiceItemFormSet(prefix="items")

    return render(request, "dashboard/invoice_create.html", {"form": form, "formset": formset})

def invoice_edit(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == "POST":
        form = InvoiceForm(request.POST, instance=invoice)
        if form.is_valid():
            form.save()
            return redirect("invoices_list")
    else:
        form = InvoiceForm(instance=invoice)
    return render(request, "dashboard/invoice_form.html", {"form": form, "page": "invoices"})

def generate_invoice_pdf(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    
    # Dynamic company info
    company_name = "My Company Pvt Ltd"
    company_address = "123, Material Street, City, Country"
    company_logo = request.build_absolute_uri("/static/images/logo.svg")  # or dynamic URL

    template = get_template("dashboard/invoice_pdf.html")
    html = template.render({
        "invoice": invoice,
        "company_name": company_name,
        "company_address": company_address,
        "company_logo": company_logo,
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Invoice_{invoice.invoice_number}.pdf"'
    
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse("We had some errors generating PDF")
    return response

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password.")
            return render(request, "auth/login.html")

    return render(request, "auth/login.html")

@login_required
def logout_view(request):
    logout(request)
    return redirect("login")

class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["company_name", "logo"]

@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("dashboard")
    else:
        form = ProfileForm(instance=profile)
    return render(request, "dashboard/profile.html", {"form": form})