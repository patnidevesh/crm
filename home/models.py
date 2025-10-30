from django.db import models
from django.contrib.auth.models import User
import secrets

def user_logo_upload_path(instance, filename):
    return f"user_{instance.user.id}/logos/{filename}"

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    company_name = models.CharField(max_length=255, blank=True)
    logo = models.ImageField(upload_to=user_logo_upload_path, blank=True, null=True)

    def __str__(self):
        return self.user.username

class Lead(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    extra_data = models.JSONField(blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name="leads", null=True, blank=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE)
    invoice_number = models.CharField(max_length=50, unique=True)
    issued_date = models.DateField()
    paid = models.BooleanField(default=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name="invoices", null=True, blank=True)

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.lead.name}"

class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, related_name="items", on_delete=models.CASCADE)
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    rate = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def total(self):
        return self.quantity * self.rate
    

class APIKey(models.Model):
    name = models.CharField(max_length=100)
    key = models.CharField(max_length=64, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
