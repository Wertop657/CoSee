from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm, WalletForm
from .models import Wallet


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect('wallet_list')
    return render(request, 'budget/register.html', {'form': form})


def login_view(request):
    form = LoginForm(request.POST or None)
    if form.is_valid():
        login(request, form.user)
        return redirect('wallet_list')
    return render(request, 'budget/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def wallet_list(request):
    wallets = request.user.wallets.order_by('-id')
    return render(request, 'budget/wallet_list.html', {'wallets': wallets})


@login_required
@transaction.atomic
def wallet_create(request):
    form = WalletForm(request.POST or None)
    if form.is_valid():
        form.instance.owner = request.user
        wallet = form.save()
        wallet.add_standard_categories()
        return redirect('wallet_list')
    return render(request, 'budget/wallet_create.html', {'form': form})


@login_required
def wallet_detail(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    return render(request, 'budget/wallet_detail.html', {'wallet': wallet})
