from django.db import models
from django.utils import timezone

# 1. Store Model (കണക്ഷൻ സ്റ്റാറ്റസ് ട്രാക്ക് ചെയ്യാൻ)
class Store(models.Model):
    store_name = models.CharField(max_length=100, default='Democart')
    is_active = models.BooleanField(default=False)
    connected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.store_name} - Active: {self.is_active}"


# 2. Order Model (ഓർഡറുകൾ സേവ് ചെയ്യാൻ)
class Order(models.Model):
    order_id = models.CharField(max_length=100, unique=True)
    product_name = models.CharField(max_length=200)
    category = models.CharField(max_length=100)
    amount = models.FloatField()
    
    # 🟢 auto_now_add=True മാറ്റി default=timezone.now നൽകി!
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Order {self.order_id} - ₹{self.amount}"
    


class UserAccessRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    website_name = models.CharField(max_length=255)
    gmail = models.EmailField(unique=True)
    password = models.CharField(max_length=255) # E-commerce/Account Password
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.website_name} ({self.gmail}) - {self.status}"    