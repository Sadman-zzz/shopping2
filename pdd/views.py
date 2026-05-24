from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User, Category, Product, Address, Cart, Order, OrderItem,Payment
from .forms import PaymentForm
from django.db import models  
from django.utils import timezone
import random
from django.db import transaction
from .models import Review
from .forms import ReviewForm
from django.db.models import Avg

import string
def register(request):
    """用户注册"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        phone = request.POST.get('phone')
        user_type = request.POST.get('user_type', 'customer')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, '用户名已存在！')
            return render(request, 'register.html')
        
        user = User.objects.create_user(
            username=username,
            password=password,
            phone=phone,
            user_type=user_type
        )
        
        login(request, user)
        messages.success(request, f'注册成功！欢迎 {username}')
        
        if user_type == 'seller':
            return redirect('seller_dashboard')
        else:
            return redirect('home')
    
    return render(request, 'register.html')

def user_login(request):
    """用户登录"""
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'欢迎回来 {username}!')
                
                if user.user_type == 'seller':
                    return redirect('seller_dashboard')
                else:
                    return redirect('home')
        messages.error(request, '用户名或密码错误！')
    
    form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def user_logout(request):
    """用户退出"""
    logout(request)
    messages.success(request, '您已成功退出！')
    return redirect('home')

def home(request):
    """首页"""
    products = Product.objects.filter(status='published')[:8]  # 显示8个商品
    return render(request, 'home.html', {'products': products})

@login_required
@login_required
@login_required
@login_required
@login_required
def product_list(request):
    """商品列表，支持分类筛选和搜索"""
    category_filter = request.GET.get('category', 'all')
    search_query = request.GET.get('q', '')
    
    # 获取所有上架商品
    products = Product.objects.filter(status='published')
    
    # 搜索功能
    if search_query:
        products = products.filter(
            models.Q(name__icontains=search_query) |
            models.Q(description__icontains=search_query) |
            models.Q(product_id__icontains=search_query)
        )
    
    # 根据分类筛选
    if category_filter != 'all':
        category_map = {
            'electronics': '电子产品',
            'clothing': '服装鞋帽', 
            'home': '家居用品',
            'food': '食品饮料',
            'books': '图书文具'
        }
        
        if category_filter in category_map:
            category_name = category_map[category_filter]
            products = products.filter(category__name=category_name)
    
    # 获取当前分类名称用于显示
    current_category = '全部商品'
    if category_filter != 'all' and category_filter in category_map:
        current_category = category_map[category_filter]
    
    return render(request, 'product_list.html', {
        'products': products,
        'current_category': current_category,
        'category_filter': category_filter,
        'search_query': search_query
    })
def product_detail(request, product_id):
    """商品详情"""
    product = get_object_or_404(Product, id=product_id, status='published')
    
    # 检查当前用户是否购买过该商品
    has_purchased = False
    if request.user.is_authenticated:
        has_purchased = OrderItem.objects.filter(
            order__user=request.user,
            order__status__in=['paid', 'shipped', 'completed'],
            product=product
        ).exists()
    
    # 检查当前用户是否已经评论过
    user_review = None
    if request.user.is_authenticated:
        user_review = Review.objects.filter(product=product, user=request.user).first()
    
    # 获取相关商品（排除当前商品）
    related_products = product.category.product_set.exclude(id=product.id)[:4]
    
    return render(request, 'product_detail.html', {
        'product': product,
        'has_purchased': has_purchased,
        'user_review': user_review,
        'related_products': related_products,
    })
def cart(request):
    """购物车"""
    cart_items = Cart.objects.filter(user=request.user)
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })

@login_required
def add_to_cart(request, product_id):
    """添加到购物车"""
    product = get_object_or_404(Product, id=product_id)
    
    # 检查库存
    quantity = int(request.POST.get('quantity', 1))
    if quantity <= 0:
        quantity = 1
    
    if product.stock <= 0:
        messages.error(request, f'商品 "{product.name}" 已售罄')
        return redirect('product_detail', product_id=product_id)
    
    if quantity > product.stock:
        messages.error(request, f'商品 "{product.name}" 库存不足，当前库存: {product.stock}')
        return redirect('product_detail', product_id=product_id)
    
    # 检查购物车中是否已有该商品
    cart_item = Cart.objects.filter(user=request.user, product=product).first()
    
    if cart_item:
        # 检查购物车中的数量加上新增数量是否超过库存
        if cart_item.quantity + quantity > product.stock:
            messages.error(request, f'商品 "{product.name}" 库存不足，最多可添加 {product.stock - cart_item.quantity} 件')
            return redirect('product_detail', product_id=product_id)
        
        cart_item.quantity += quantity
        cart_item.save()
    else:
        Cart.objects.create(
            user=request.user,
            product=product,
            quantity=quantity
        )
    
    messages.success(request, f'已添加 {product.name} 到购物车')
    return redirect('cart')

@login_required
def update_cart(request, cart_id):
    """更新购物车数量"""
    if request.method == 'POST':
        cart_item = get_object_or_404(Cart, id=cart_id, user=request.user)
        quantity = int(request.POST.get('quantity', 1))
        
        if quantity > 0:
            # 检查库存是否足够
            if quantity > cart_item.product.stock:
                messages.error(request, f'库存不足，最多可购买 {cart_item.product.stock} 件')
                return redirect('cart')
            
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
    
    return redirect('cart')
@login_required
def remove_from_cart(request, cart_id):
    """从购物车移除"""
    cart_item = get_object_or_404(Cart, id=cart_id, user=request.user)
    cart_item.delete()
    messages.success(request, '已从购物车移除')
    return redirect('cart')

@login_required
def checkout(request):
    """结算"""
    cart_items = Cart.objects.filter(user=request.user)
    if not cart_items:
        messages.error(request, '购物车为空')
        return redirect('cart')
    
    addresses = Address.objects.filter(user=request.user)
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    
    if request.method == 'POST':
        address_id = request.POST.get('address')
        address = get_object_or_404(Address, id=address_id, user=request.user)
        
        # 创建订单
        order = Order.objects.create(
            user=request.user,
            address=address,
            total_amount=total_price,
            status='pending'
        )
        
        # 创建订单项
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price
            )
        
        # 清空购物车
        cart_items.delete()
        
        messages.success(request, '订单创建成功！')
        return redirect('order_detail', order_id=order.id)
    
    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'addresses': addresses,
        'total_price': total_price
    })

@login_required
def order_list(request):
    """订单列表"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'order_list.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    """订单详情"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'order_detail.html', {'order': order})

@login_required
def seller_dashboard(request):
    """商家后台"""
    if request.user.user_type != 'seller':
        messages.error(request, '您不是商家，无法访问此页面')
        return redirect('home')
    
    products = Product.objects.filter(seller=request.user)
    orders = Order.objects.filter(items__product__seller=request.user).distinct()
    
    return render(request, 'seller_dashboard.html', {
        'products': products,
        'orders': orders
    })

@login_required
def add_product(request):
    """添加商品"""
    if request.user.user_type != 'seller':
        messages.error(request, '您不是商家，无法添加商品')
        return redirect('home')
    
    categories = Category.objects.all()
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        price = request.POST.get('price')
        stock = request.POST.get('stock')
        
        category = get_object_or_404(Category, id=category_id)
        
        Product.objects.create(
            name=name,
            description=description,
            category=category,
            seller=request.user,
            price=price,
            stock=stock,
            status='published'
        )
        
        messages.success(request, '商品添加成功！')
        return redirect('seller_dashboard')
    
    return render(request, 'add_product.html', {'categories': categories})

@login_required
def address_list(request):
    """地址列表"""
    addresses = Address.objects.filter(user=request.user)
    return render(request, 'address_list.html', {'addresses': addresses})

@login_required
def add_address(request):
    """添加地址"""
    if request.method == 'POST':
        Address.objects.create(
            user=request.user,
            recipient_name=request.POST.get('recipient_name'),
            phone=request.POST.get('phone'),
            province=request.POST.get('province'),
            city=request.POST.get('city'),
            district=request.POST.get('district'),
            detail=request.POST.get('detail'),
            is_default=request.POST.get('is_default') == 'on'
        )
        messages.success(request, '地址添加成功！')
        return redirect('address_list')
    
    return render(request, 'add_address.html')
@login_required
def create_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if order.status != 'pending':
        messages.error(request, '该订单无法支付')
        return redirect('order_list')
    
    existing_payment = Payment.objects.filter(
        order=order, 
        status='pending'
    ).first()
    
    if existing_payment:
        return redirect('payment_process', payment_id=existing_payment.payment_id)
    
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            # 生成支付单号
            timestamp = str(int(timezone.now().timestamp()))[-8:]
            random_str = ''.join(random.choices(string.digits, k=4))
            payment_id = f'PAY{timestamp}{random_str}'
            
            payment = form.save(commit=False)
            payment.order = order
            payment.payment_id = payment_id
            payment.amount = order.total_amount
            payment.save()
            
            return redirect('payment_process', payment_id=payment.payment_id)
    else:
        form = PaymentForm()
    
    # 修改这里：使用 create_payment.html 而不是 payment_process.html
    return render(request, 'create_payment.html', {
        'order': order,
        'form': form,
    })

@login_required
def payment_process(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id)
    
    if payment.order.user != request.user:
        messages.error(request, '无权访问此支付页面')
        return redirect('order_list')
    
    if payment.status != 'pending':
        messages.info(request, '此支付单已处理')
        return redirect('order_detail', order_id=payment.order.id)
    
    # 处理余额支付
    if request.method == 'POST' and payment.payment_method == 'balance':
        user = request.user
        if user.balance >= payment.amount:
            # 扣除余额
            user.balance -= payment.amount
            user.save()
            
            # 更新支付状态
            payment.status = 'completed'
            payment.transaction_id = f'BAL{int(timezone.now().timestamp())}'
            payment.paid_at = timezone.now()
            payment.save()
            
            # 更新订单状态
            order = payment.order
            order.status = 'paid'
            order.save()
            
            messages.success(request, '支付成功！')
            return redirect('order_detail', order_id=order.id)
        else:
            messages.error(request, '余额不足，请选择其他支付方式')
            return redirect('payment_process', payment_id=payment_id)
    
    return render(request, 'payment_process.html', {
        'payment': payment,
    })

@login_required
def simulate_payment(request, payment_id):
    """模拟第三方支付成功回调"""
    payment = get_object_or_404(Payment, payment_id=payment_id)
    
    if payment.order.user != request.user:
        messages.error(request, '无权访问此页面')
        return redirect('order_list')
    
    if payment.status != 'pending':
        messages.info(request, '此支付单已处理')
        return redirect('order_detail', order_id=payment.order.id)
    
    # 模拟支付成功
    payment.status = 'completed'
    payment.transaction_id = f'{payment.payment_method.upper()}{int(timezone.now().timestamp())}'
    payment.paid_at = timezone.now()
    payment.save()
    
    # 更新订单状态
    order = payment.order
    order.status = 'paid'
    order.save()
    
    messages.success(request, '支付成功！')
    return redirect('order_detail', order_id=order.id)

@login_required
def payment_success(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id)
    return render(request, 'payment_success.html', {
        'payment': payment,
        'order': payment.order,
    })

@login_required
def recharge_balance(request):
    if request.method == 'POST':
        amount = request.POST.get('amount')
        try:
            amount = float(amount)
            if amount <= 0:
                messages.error(request, '充值金额必须大于0')
            else:
                request.user.balance += amount
                request.user.save()
                messages.success(request, f'成功充值 ¥{amount:.2f}')
                return redirect('profile')  # 或者 redirect('home')
        except ValueError:
            messages.error(request, '请输入有效的金额')
    
    # 修改这里：使用 recharge.html 而不是 payment.html
    return render(request, 'recharge.html')
@login_required
def checkout(request):
    """结算"""
    cart_items = Cart.objects.filter(user=request.user)
    if not cart_items:
        messages.error(request, '购物车为空')
        return redirect('cart')
    
    addresses = Address.objects.filter(user=request.user)
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    
    if request.method == 'POST':
        address_id = request.POST.get('address')
        address = get_object_or_404(Address, id=address_id, user=request.user)
        
        # 检查库存是否充足
        for cart_item in cart_items:
            if cart_item.quantity > cart_item.product.stock:
                messages.error(request, f'商品 "{cart_item.product.name}" 库存不足，当前库存: {cart_item.product.stock}')
                return redirect('cart')
        
        # 使用事务确保数据一致性
        with transaction.atomic():
            # 创建订单
            order = Order.objects.create(
                user=request.user,
                address=address,
                total_amount=total_price,
                status='pending'
            )
            
            # 创建订单项并更新库存
            for cart_item in cart_items:
                # 创建订单项
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    quantity=cart_item.quantity,
                    price=cart_item.product.price
                )
                
                # 更新商品库存
                product = cart_item.product
                product.stock -= cart_item.quantity
                
                # 如果库存为0，更新商品状态
                if product.stock <= 0:
                    product.status = 'out_of_stock'
                    product.stock = 0  # 确保库存不为负数
                
                product.save()
            
            # 清空购物车
            cart_items.delete()
        
        messages.success(request, '订单创建成功！')
        return redirect('order_detail', order_id=order.id)
    
    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'addresses': addresses,
        'total_price': total_price
    })

@login_required
def add_review(request, product_id):
    """添加评论"""
    product = get_object_or_404(Product, id=product_id)
    
    # 检查用户是否购买过该商品
    has_purchased = OrderItem.objects.filter(
        order__user=request.user,
        order__status__in=['paid', 'shipped', 'completed'],
        product=product
    ).exists()
    
    if not has_purchased:
        messages.error(request, '只有购买过该商品的用户才能进行评论')
        return redirect('product_detail', product_id=product_id)
    
    # 检查是否已经评论过
    existing_review = Review.objects.filter(product=product, user=request.user).first()
    
    if request.method == 'POST':
        if existing_review:
            form = ReviewForm(request.POST, instance=existing_review)
        else:
            form = ReviewForm(request.POST)
        
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            
            if not existing_review:  # 新评论
                review.save()
                messages.success(request, '评论提交成功！')
            else:  # 更新评论
                review.save()
                messages.success(request, '评论更新成功！')
            
            return redirect('product_detail', product_id=product_id)
    else:
        if existing_review:
            form = ReviewForm(instance=existing_review)
        else:
            form = ReviewForm()
    
    return render(request, 'add_review.html', {
        'product': product,
        'form': form,
        'existing_review': existing_review
    })

@login_required
def delete_review(request, review_id):
    """删除评论"""
    review = get_object_or_404(Review, id=review_id, user=request.user)
    product_id = review.product.id
    review.delete()
    messages.success(request, '评论已删除')
    return redirect('product_detail', product_id=product_id)