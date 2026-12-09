from datetime import date, datetime

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AccountForm, ExpenseForm, IncomeForm, LimitForm, LoginForm, RegisterForm, WalletForm
from .models import Account, Category, Operation, Wallet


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
    return render(request, 'budget/wallet_detail.html', {
        'wallet': wallet,
        'accounts': wallet.accounts.all(),
        'has_active_accounts': wallet.accounts.filter(archived=False).exists(),
        'days': group_by_day(operations),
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


@login_required
def budgets(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    month = timezone.localdate()
    rows = []
    for category in wallet.categories.all():
        row = {'category': category, 'spent': category.spent_in_month(month)}
        if category.limit:
            row['left'] = category.limit - row['spent']
            row['percent'] = min(100, round(row['spent'] * 100 / category.limit))
        rows.append(row)
    return render(request, 'budget/budgets.html', {'wallet': wallet, 'month': month, 'rows': rows})


@login_required
def limit_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, wallet__owner=request.user)
    form = LimitForm(request.POST or None, instance=category)
    if form.is_valid():
        form.save()
        return redirect('budgets', pk=category.wallet_id)
    return render(request, 'budget/limit_edit.html', {'form': form, 'category': category, 'wallet': category.wallet})


CHART_COLORS = [
    '#0f2470', '#2047d0', '#5b7de6', '#97afef', '#c8d4f6',
    '#3d4766', '#5e6a88', '#98a2bb', '#cfd5e2',
]


def shift_month(month, step):
    index = month.year * 12 + month.month - 1 + step
    return date(index // 12, index % 12 + 1, 1)


def month_from(request):
    current = timezone.localdate().replace(day=1)
    try:
        month = datetime.strptime(request.GET.get('month', ''), '%Y-%m').date()
    except ValueError:
        return current
    return min(month, current)


@login_required
def category_report(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    month = month_from(request)
    expenses = Operation.objects.filter(
        account__wallet=wallet, kind=Operation.EXPENSE, date__year=month.year, date__month=month.month,
    )
    rows = list(expenses.values('category__name').annotate(total=Sum('amount')).order_by('-total'))
    total = sum(row['total'] for row in rows)
    start = 0
    for row, color in zip(rows, CHART_COLORS):
        part = float(row['total'] * 100 / total)
        row['color'] = color
        row['percent'] = round(part)
        row['dash'] = f'{part:.3f} {100 - part:.3f}'
        row['offset'] = f'{-start:.3f}'
        start += part
    next_month = shift_month(month, 1)
    return render(request, 'budget/category_report.html', {
        'wallet': wallet,
        'month': month,
        'rows': rows,
        'total': total,
        'previous': shift_month(month, -1),
        'next': next_month if next_month <= timezone.localdate() else None,
    })


@login_required
def account_report(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, owner=request.user)
    month = timezone.localdate()
    rows = []
    for account in wallet.accounts.all():
        expenses = account.operations.filter(kind=Operation.EXPENSE, date__year=month.year, date__month=month.month)
        rows.append({'account': account, 'spent': expenses.aggregate(total=Sum('amount'))['total'] or 0})
    total = sum(row['spent'] for row in rows)
    for row in rows:
        row['share'] = round(row['spent'] * 100 / total) if total else 0
    rows.sort(key=lambda row: row['spent'], reverse=True)
    return render(request, 'budget/account_report.html', {'wallet': wallet, 'month': month, 'rows': rows, 'total': total})


@login_required
def account_detail(request, pk):
    account = get_object_or_404(Account, pk=pk, wallet__owner=request.user)
    operations = account.operations.select_related('account', 'category')
    return render(request, 'budget/account_detail.html', {
        'account': account,
        'wallet': account.wallet,
        'days': group_by_day(operations),
    })
