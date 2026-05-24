from django.db import models
from django.contrib.auth.models import AbstractUser
import time

class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('customer', '顾客'),
        ('seller', '商家'),
    )
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='customer')
    phone = models.CharField(max_length=15, blank=True, verbose_name='手机号')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='余额')
    
    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'

class Category(models.Model):
    name = models.CharField(max_length=50, verbose_name='分类名称')
    
    class Meta:
        verbose_name = '商品分类'
        verbose_name_plural = '商品分类'
    
    def __str__(self):
        return self.name

class Product(models.Model):
    STATUS_CHOICES = (
        ('published', '已上架'),
        ('out_of_stock', '缺货'),
    )
    
    product_id = models.CharField(max_length=20, unique=True, verbose_name='商品编号', blank=True)
    name = models.CharField(max_length=100, verbose_name='商品名称')
    description = models.TextField(verbose_name='商品描述')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name='商品分类')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='商家')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='价格')
    stock = models.IntegerField(default=0, verbose_name='库存')
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name='商品图片')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = '商品'
        verbose_name_plural = '商品'
    
    def __str__(self):
        return f"{self.product_id} - {self.name}"
    
    def save(self, *args, **kwargs):
        if not self.product_id:
            category_prefix = self.category.name[:2] if self.category else 'PD'
            timestamp = str(int(time.time()))[-6:]
            self.product_id = f"PDD{category_prefix}{timestamp}"
        super().save(*args, **kwargs)

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    recipient_name = models.CharField(max_length=50, verbose_name='收货人')
    phone = models.CharField(max_length=15, verbose_name='手机号')
    province = models.CharField(max_length=20, verbose_name='省份')
    city = models.CharField(max_length=20, verbose_name='城市')
    district = models.CharField(max_length=20, verbose_name='区县')
    detail = models.CharField(max_length=100, verbose_name='详细地址')
    is_default = models.BooleanField(default=False, verbose_name='默认地址')
    
    class Meta:
        verbose_name = '收货地址'
        verbose_name_plural = '收货地址'
    
    def __str__(self):
        return f"{self.province}{self.city}{self.district}{self.detail}"

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='商品')
    quantity = models.IntegerField(default=1, verbose_name='数量')
    
    class Meta:
        verbose_name = '购物车'
        verbose_name_plural = '购物车'

class Order(models.Model):
    STATUS_CHOICES = (
        ('pending', '待付款'),
        ('paid', '已付款'),
        ('shipped', '已发货'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    address = models.ForeignKey(Address, on_delete=models.CASCADE, verbose_name='收货地址')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='总金额')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = '订单'
        verbose_name_plural = '订单'

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='商品')
    quantity = models.IntegerField(verbose_name='数量')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='单价')
    
    class Meta:
        verbose_name = '订单项'
        verbose_name_plural = '订单项'

class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = (
        ('balance', '余额支付'),
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank', '银行卡'),
    )
    
    PAYMENT_STATUS_CHOICES = (
        ('pending', '待支付'),
        ('completed', '支付成功'),
        ('failed', '支付失败'),
        ('refunded', '已退款'),
    )
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    payment_id = models.CharField(max_length=50, unique=True, verbose_name='支付单号')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, verbose_name='支付方式')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='支付金额')
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending', verbose_name='支付状态')
    transaction_id = models.CharField(max_length=100, blank=True, verbose_name='交易流水号')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = '支付记录'
        verbose_name_plural = '支付记录'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"支付单{self.payment_id} - 订单{self.order.id}"
class Review(models.Model):
    RATING_CHOICES = (
        (1, '⭐'),
        (2, '⭐⭐'),
        (3, '⭐⭐⭐'),
        (4, '⭐⭐⭐⭐'),
        (5, '⭐⭐⭐⭐⭐'),
    )
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', verbose_name='商品')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    rating = models.IntegerField(choices=RATING_CHOICES, default=5, verbose_name='评分')
    comment = models.TextField(verbose_name='评论内容')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='评论时间')
    
    class Meta:
        verbose_name = '商品评论'
        verbose_name_plural = '商品评论'
        ordering = ['-created_at']
        unique_together = ['product', 'user']  # 一个用户对同一商品只能评论一次
    
    def __str__(self):
        return f"{self.user.username} 对 {self.product.name} 的评论"