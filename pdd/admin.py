from django.contrib import admin
from django.utils.html import mark_safe
from .models import User, Category, Product, Address, Cart, Order, OrderItem
from django import forms
from .models import Payment
from .models import Review
admin.site.register(Review)
class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['payment_method']
        widgets = {
            'payment_method': forms.RadioSelect(choices=Payment.PAYMENT_METHOD_CHOICES)
        }
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'user_type', 'phone', 'balance']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'seller', 'price', 'stock', 'status', 'image_preview']
    list_display_links = ['name']
    search_fields = ['name', 'product_id']
    readonly_fields = ['image_preview']
    
    def image_preview(self, obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" style="max-height: 50px; max-width: 50px; border-radius: 4px;" />')
        return "暂无图片"
    image_preview.short_description = '图片预览'

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'recipient_name', 'phone', 'province', 'city', 'is_default']

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'quantity']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'total_amount', 'status', 'created_at']

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'price']