from django.test import TestCase
from django.urls import reverse

from .models import User, Wallet

EMAIL = 'anya@example.com'
PASSWORD = 'kotik2026'


class US01RegisterAndLogin(TestCase):
    def register(self, email=EMAIL):
        return self.client.post(reverse('register'), {'email': email, 'password': PASSWORD}, follow=True)

    def login(self, password=PASSWORD):
        return self.client.post(reverse('login'), {'email': EMAIL, 'password': password}, follow=True)

    def test_1_after_registration_wallet_list_is_empty(self):
        response = self.register()
        self.assertContains(response, 'Мои кошельки')
        self.assertContains(response, 'Пока нет кошельков')

    def test_2_after_logout_and_login_same_wallets_are_shown(self):
        self.register()
        self.client.post(reverse('wallet_create'), {'name': 'Кино', 'currency': 'RUB'})
        self.client.post(reverse('logout'))
        response = self.login()
        self.assertContains(response, 'Кино')

    def test_3_wrong_password_is_rejected(self):
        self.register()
        self.client.post(reverse('logout'))
        response = self.login(password='wrong-password')
        self.assertContains(response, 'Неверный email или пароль')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_4_duplicate_email_is_rejected(self):
        self.register()
        self.client.post(reverse('logout'))
        response = self.register()
        self.assertContains(response, 'Аккаунт с таким email уже есть')
        self.assertEqual(User.objects.count(), 1)


class US02CreateWallet(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(EMAIL, PASSWORD)
        self.client.force_login(self.user)

    def create_wallet(self, name='Кино', currency='RUB'):
        return self.client.post(reverse('wallet_create'), {'name': name, 'currency': currency}, follow=True)

    def test_name_and_currency_are_saved(self):
        self.create_wallet(name='Поездка', currency='EUR')
        wallet = Wallet.objects.get()
        self.assertEqual(wallet.name, 'Поездка')
        self.assertEqual(wallet.currency, 'EUR')

    def test_1_new_wallet_is_in_list_with_zero_balance_and_owner(self):
        response = self.create_wallet()
        self.assertContains(response, 'Кино')
        self.assertContains(response, '0 ₽')
        self.assertContains(response, 'Владелец')
        self.assertEqual(Wallet.objects.get().owner, self.user)

    def test_2_new_wallet_has_standard_categories(self):
        self.create_wallet()
        wallet = Wallet.objects.get()
        names = list(wallet.categories.values_list('name', flat=True))
        self.assertEqual(names, [
            'Продукты', 'Кафе', 'Транспорт', 'Жильё и ЖКХ', 'Связь',
            'Здоровье', 'Одежда', 'Развлечения', 'Другое',
        ])

    def test_3_empty_name_is_rejected(self):
        response = self.create_wallet(name='')
        self.assertContains(response, 'field--error')
        self.assertEqual(Wallet.objects.count(), 0)

    def test_3_name_longer_than_40_is_rejected(self):
        response = self.create_wallet(name='Б' * 41)
        self.assertContains(response, 'field--error')
        self.assertEqual(Wallet.objects.count(), 0)

    def test_3_name_of_40_characters_is_accepted(self):
        self.create_wallet(name='Б' * 40)
        self.assertEqual(Wallet.objects.count(), 1)
