from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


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
        return 0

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

    class Meta:
        ordering = ['id']
