from django import forms
from .models import Review

from .models import Payment

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['payment_method']
        widgets = {
            'payment_method': forms.RadioSelect()
        }
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
    
    # 手动定义表单字段，不使用 widgets
    rating = forms.IntegerField(
        widget=forms.HiddenInput(),
        required=True
    )
    comment = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': '请写下您的购买体验...'}),
        required=True,
        label='评论内容'
    )