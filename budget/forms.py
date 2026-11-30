from django import forms
from django.contrib.auth import authenticate

from .models import User, Wallet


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
