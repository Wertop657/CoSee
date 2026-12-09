from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password):
        user = self.model(email=email)
        user.set_password(password)
        user.save()
        return user


class User(AbstractBaseUser):
    email = models.EmailField(unique=True)

    USERNAME_FIELD = 'email'

    objects = UserManager()


class Wallet(models.Model):
    CURRENCIES = [('RUB', 'Рубль'), ('USD', 'Доллар'), ('EUR', 'Евро')]
    SYMBOLS = {'RUB': '₽', 'USD': '$', 'EUR': '€'}
    STANDARD_CATEGORIES = [
        'Продукты', 'Кафе', 'Транспорт', 'Жильё и ЖКХ', 'Связь',
        'Здоровье', 'Одежда', 'Развлечения', 'Другое',
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wallets')
    name = models.CharField(max_length=40)
    currency = models.CharField(max_length=3, choices=CURRENCIES, default='RUB')

    @property
    def balance(self):
        return sum(account.balance for account in self.accounts.all())

    @property
    def symbol(self):
        return self.SYMBOLS[self.currency]

    def add_standard_categories(self):
        Category.objects.bulk_create(
            Category(wallet=self, name=name) for name in self.STANDARD_CATEGORIES
        )


class Category(models.Model):
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=40)
    limit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name

    def spent_in_month(self, month):
        expenses = Operation.objects.filter(
            category=self, kind=Operation.EXPENSE, date__year=month.year, date__month=month.month,
        )
        return expenses.aggregate(total=Sum('amount'))['total'] or 0


class Account(models.Model):
    BANKS = [
        ('Сбер', 'Сбер'), ('Т-Банк', 'Т-Банк'), ('ВТБ', 'ВТБ'), ('Альфа-Банк', 'Альфа-Банк'),
        ('Наличные', 'Наличные'), ('Другой', 'Другой'),
    ]

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='accounts')
    name = models.CharField(max_length=40)
    bank = models.CharField(max_length=20, choices=BANKS)
    initial_balance = models.DecimalField(max_digits=12, decimal_places=2)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name

    @property
    def balance(self):
        total = self.initial_balance
        for operation in self.operations.all():
            if operation.kind == Operation.INCOME:
                total += operation.amount
            else:
                total -= operation.amount
        return total


class Operation(models.Model):
    EXPENSE = 'expense'
    INCOME = 'income'
    KINDS = [(EXPENSE, 'Трата'), (INCOME, 'Пополнение')]

    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='operations')
    kind = models.CharField(max_length=7, choices=KINDS)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, null=True, blank=True)
    place = models.CharField(max_length=60, blank=True)
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['-date', '-id']
