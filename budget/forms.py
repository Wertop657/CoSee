from django import forms
from django.contrib.auth import authenticate
from django.utils import timezone

from .models import Account, Category, Operation, User, Wallet

AMOUNT_ERROR = 'Введите сумму больше 0'
LIMIT_ERROR = 'Введите лимит больше 0'


class RegisterForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField()

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Аккаунт с таким email уже есть')
        return email

    def save(self):
        return User.objects.create_user(self.cleaned_data['email'], self.cleaned_data['password'])


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField()

    user = None

    def clean(self):
        data = super().clean()
        self.user = authenticate(email=data.get('email'), password=data.get('password'))
        if self.user is None:
            raise forms.ValidationError('Неверный email или пароль')
        return data


class WalletForm(forms.ModelForm):
    class Meta:
        model = Wallet
        fields = ['name', 'currency']
        widgets = {'currency': forms.RadioSelect}


class AccountForm(forms.ModelForm):
    bank = forms.ChoiceField(choices=Account.BANKS, widget=forms.RadioSelect)

    class Meta:
        model = Account
        fields = ['name', 'bank', 'initial_balance']


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Operation
        fields = ['amount', 'category', 'account', 'place', 'date']
        widgets = {
            'category': forms.RadioSelect,
            'account': forms.RadioSelect,
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        error_messages = {'amount': {'required': AMOUNT_ERROR, 'invalid': AMOUNT_ERROR}}

    def __init__(self, wallet, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = wallet.categories.all()
        self.fields['category'].required = True
        self.fields['category'].empty_label = None
        self.fields['account'].queryset = wallet.accounts.filter(archived=False)
        self.fields['date'].widget.attrs['max'] = timezone.localdate().isoformat()

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError(AMOUNT_ERROR)
        return amount

    def clean_date(self):
        date = self.cleaned_data['date']
        if date > timezone.localdate():
            raise forms.ValidationError('Нельзя выбрать будущую дату')
        return date


class IncomeForm(forms.ModelForm):
    class Meta:
        model = Operation
        fields = ['amount', 'account', 'place']
        widgets = {'account': forms.RadioSelect}
        error_messages = {'amount': {'required': AMOUNT_ERROR, 'invalid': AMOUNT_ERROR}}

    def __init__(self, wallet, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['account'].queryset = wallet.accounts.filter(archived=False)

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError(AMOUNT_ERROR)
        return amount


class LimitForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['limit']
        error_messages = {'limit': {'required': LIMIT_ERROR, 'invalid': LIMIT_ERROR}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['limit'].required = True

    def clean_limit(self):
        limit = self.cleaned_data['limit']
        if limit <= 0:
            raise forms.ValidationError(LIMIT_ERROR)
        return limit
