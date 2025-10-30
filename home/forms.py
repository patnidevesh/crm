from django import forms
from django.forms import inlineformset_factory
from .models import Lead, Invoice, InvoiceItem

class LeadForm(forms.ModelForm):
    class Meta:
        model = Lead
        fields = ["name", "email", "phone"]

class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ["lead", "invoice_number", "issued_date", "paid"]
        widgets = {
            "issued_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }

class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ["description", "quantity", "rate"]
        widgets = {
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control"}),
            "rate": forms.NumberInput(attrs={"class": "form-control"}),
        }

InvoiceItemFormSet = inlineformset_factory(
    Invoice, InvoiceItem, form=InvoiceItemForm, extra=1, can_delete=True
)