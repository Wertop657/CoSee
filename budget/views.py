from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AccountForm, ExpenseForm, IncomeForm, LoginForm, RegisterForm, WalletForm
from .models import Account, Operation, Wallet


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


def group_by_day(operations):
    days = []
    for operation in operations:
        if not days or days[-1]['date'] != operation.date:
            days.append({'date': operation.date, 'operations': [], 'spent': 0})
        days[-1]['operations'].append(operation)
        if operation.kind == Operation.EXPENSE:
            days[-1]['spent'] += operation.amount
    return days


@login_required
def wallet_detail(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    operations = Operation.objects.filter(account__wallet=wallet).select_related('account', 'category')
    operation_filters = {
        '': 'Все',
        Operation.EXPENSE: 'Траты',
        Operation.INCOME: 'Пополнения',
    }
    operation_kind = request.GET.get('kind', '')
    if operation_kind not in operation_filters:
        operation_kind = ''
    if operation_kind:
        operations = operations.filter(kind=operation_kind)
    return render(request, 'budget/wallet_detail.html', {
        'wallet': wallet,
        'accounts': wallet.accounts.all(),
        'has_active_accounts': wallet.accounts.filter(archived=False).exists(),
        'days': group_by_day(operations),
        'operation_filters': operation_filters,
        'operation_kind': operation_kind,
    })


@login_required
def account_create(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    form = AccountForm(request.POST or None)
    if form.is_valid():
        form.instance.wallet = wallet
        form.save()
        return redirect('wallet_detail', pk=wallet.pk)
    return render(request, 'budget/account_create.html', {'form': form, 'wallet': wallet})


@login_required
@require_POST
def account_delete(request, pk):
    account = get_object_or_404(Account, pk=pk, wallet__owner=request.user)
    if not account.operations.exists():
        account.delete()
    return redirect('wallet_detail', pk=account.wallet_id)


@login_required
@require_POST
def account_archive(request, pk):
    account = get_object_or_404(Account, pk=pk, wallet__owner=request.user)
    account.archived = True
    account.save()
    return redirect('wallet_detail', pk=account.wallet_id)


@login_required
def expense_create(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    form = ExpenseForm(wallet, request.POST or None)
    if form.is_valid():
        form.instance.kind = Operation.EXPENSE
        expense = form.save()
        if expense.account.balance < 0:
            messages.warning(request, 'Остаток уйдёт в минус')
        return redirect('wallet_detail', pk=wallet.pk)
    return render(request, 'budget/expense_create.html', {'form': form, 'wallet': wallet})


@login_required
def income_create(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    form = IncomeForm(wallet, request.POST or None)
    if form.is_valid():
        form.instance.kind = Operation.INCOME
        form.save()
        return redirect('wallet_detail', pk=wallet.pk)
    return render(request, 'budget/income_create.html', {'form': form, 'wallet': wallet})
