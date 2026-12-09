from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Account, Operation, User, Wallet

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


class WalletTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(EMAIL, PASSWORD)
        self.client.force_login(self.user)
        self.wallet = Wallet.objects.create(owner=self.user, name='Мой', currency='RUB')
        self.wallet.add_standard_categories()
        self.cafe = self.wallet.categories.get(name='Кафе')

    def add_account(self, name='Сбер карта', initial_balance='1000'):
        return Account.objects.create(wallet=self.wallet, name=name, bank='Сбер', initial_balance=Decimal(initial_balance))

    def add_operation(self, account, kind, amount, place='', date=None):
        return Operation.objects.create(
            account=account, kind=kind, amount=amount, place=place,
            category=self.cafe if kind == Operation.EXPENSE else None,
            date=date or timezone.localdate(),
        )

    def wallet_page(self):
        return self.client.get(reverse('wallet_detail', args=[self.wallet.pk]))


class US03Accounts(WalletTestCase):
    def test_1_account_is_saved_with_name_bank_and_initial_balance(self):
        self.client.post(reverse('account_create', args=[self.wallet.pk]),
                         {'name': 'Т-Банк карта', 'bank': 'Т-Банк', 'initial_balance': '2500'})
        account = Account.objects.get()
        self.assertEqual((account.name, account.bank, account.initial_balance), ('Т-Банк карта', 'Т-Банк', 2500))
        self.assertContains(self.wallet_page(), 'Т-Банк карта')

    def test_2_wallet_balance_is_sum_of_accounts(self):
        self.add_account('Сбер карта', '1000')
        self.add_account('Наличные', '500')
        self.assertEqual(self.wallet.balance, 1500)
        self.assertContains(self.wallet_page(), '1\xa0500 ₽')

    def test_3_balance_is_initial_plus_incomes_minus_expenses(self):
        account = self.add_account(initial_balance='1000')
        self.add_operation(account, Operation.INCOME, '500')
        self.add_operation(account, Operation.EXPENSE, '200')
        self.add_operation(account, Operation.EXPENSE, '50')
        self.assertEqual(account.balance, 1250)

    def test_4_account_without_operations_can_be_deleted(self):
        account = self.add_account()
        self.client.post(reverse('account_delete', args=[account.pk]))
        self.assertFalse(Account.objects.exists())

    def test_4_account_with_operations_is_only_archived(self):
        account = self.add_account()
        self.add_operation(account, Operation.EXPENSE, '100', place='Пятёрочка')
        self.client.post(reverse('account_delete', args=[account.pk]))
        self.assertTrue(Account.objects.exists())
        self.client.post(reverse('account_archive', args=[account.pk]))
        account.refresh_from_db()
        self.assertTrue(account.archived)
        form_page = self.client.get(reverse('expense_create', args=[self.wallet.pk]))
        self.assertNotContains(form_page, 'Сбер карта')
        self.assertContains(self.wallet_page(), 'Пятёрочка')


class US04Expense(WalletTestCase):
    def setUp(self):
        super().setUp()
        self.account = self.add_account(initial_balance='1000')

    def add_expense(self, amount='250', date=None):
        return self.client.post(reverse('expense_create', args=[self.wallet.pk]), {
            'amount': amount, 'category': self.cafe.pk, 'account': self.account.pk,
            'place': 'Шоколадница', 'date': date or timezone.localdate().isoformat(),
        }, follow=True)

    def test_1_expense_is_first_in_feed_and_balance_decreases(self):
        self.add_operation(self.account, Operation.EXPENSE, '10', place='Старая трата')
        response = self.add_expense('250')
        content = response.content.decode()
        self.assertLess(content.index('Шоколадница'), content.index('Старая трата'))
        self.assertEqual(self.account.balance, 740)

    def test_2_date_is_today_by_default(self):
        response = self.client.get(reverse('expense_create', args=[self.wallet.pk]))
        self.assertContains(response, f'value="{timezone.localdate().isoformat()}"')

    def test_2_past_date_is_accepted(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        self.add_expense(date=yesterday.isoformat())
        self.assertEqual(Operation.objects.get().date, yesterday)

    def test_2_future_date_is_rejected(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        self.add_expense(date=tomorrow.isoformat())
        self.assertFalse(Operation.objects.exists())

    def test_3_empty_zero_or_negative_amount_is_rejected(self):
        for amount in ['', '0', '-100']:
            response = self.add_expense(amount)
            self.assertContains(response, 'Введите сумму больше 0')
        self.assertFalse(Operation.objects.exists())

    def test_4_expense_bigger_than_balance_is_saved_with_warning(self):
        response = self.add_expense('1500')
        self.assertContains(response, 'Остаток уйдёт в минус')
        self.assertEqual(self.account.balance, -500)


class US05Income(WalletTestCase):
    def setUp(self):
        super().setUp()
        self.account = self.add_account(initial_balance='1000')

    def add_income(self, amount='5000'):
        return self.client.post(reverse('income_create', args=[self.wallet.pk]), {
            'amount': amount, 'account': self.account.pk, 'place': 'Стипендия',
        }, follow=True)

    def test_1_balance_increases_and_feed_shows_green_plus(self):
        response = self.add_income('5000')
        self.assertEqual(self.account.balance, 6000)
        self.assertContains(response, 'item__sum--plus">+5\xa0000 ₽')

    def test_2_income_is_not_counted_in_expenses_of_the_day(self):
        self.add_operation(self.account, Operation.EXPENSE, '300')
        response = self.add_income('5000')
        self.assertContains(response, 'Траты за день: 300 ₽')

    def test_3_empty_zero_or_negative_amount_is_rejected(self):
        for amount in ['', '0', '-100']:
            self.add_income(amount)
        self.assertFalse(Operation.objects.exists())


class US06Feed(WalletTestCase):
    def test_1_new_operations_first_grouped_by_day_with_total(self):
        account = self.add_account()
        today = timezone.localdate()
        self.add_operation(account, Operation.EXPENSE, '100', place='Вчерашняя', date=today - timedelta(days=1))
        self.add_operation(account, Operation.EXPENSE, '200', place='Первая сегодня')
        self.add_operation(account, Operation.EXPENSE, '300', place='Вторая сегодня')
        content = self.wallet_page().content.decode()
        self.assertLess(content.index('Вторая сегодня'), content.index('Первая сегодня'))
        self.assertLess(content.index('Первая сегодня'), content.index('Вчерашняя'))
        self.assertIn('Траты за день: 500 ₽', content)
        self.assertIn('Траты за день: 100 ₽', content)

    def test_3_empty_wallet_shows_hint(self):
        self.assertContains(self.wallet_page(), 'Пока нет операций — добавьте первую трату')


class US09CategoryLimit(WalletTestCase):
    def set_limit(self, value):
        return self.client.post(reverse('limit_edit', args=[self.cafe.pk]), {'limit': value}, follow=True)

    def budgets_page(self):
        return self.client.get(reverse('budgets', args=[self.wallet.pk]))

    def test_1_progress_and_rest_count_only_current_month_expenses(self):
        account = self.add_account(initial_balance='10000')
        self.set_limit('5000')
        last_month = timezone.localdate().replace(day=1) - timedelta(days=1)
        self.add_operation(account, Operation.EXPENSE, '4000')
        self.add_operation(account, Operation.EXPENSE, '700', date=last_month)
        self.add_operation(account, Operation.INCOME, '3000')
        response = self.budgets_page()
        self.assertContains(response, '4\xa0000 / 5\xa0000 ₽')
        self.assertContains(response, 'Остаток: 1\xa0000 ₽')

    def test_2_new_month_starts_from_zero_and_limit_is_kept(self):
        account = self.add_account(initial_balance='10000')
        self.set_limit('5000')
        last_month = timezone.localdate().replace(day=1) - timedelta(days=1)
        self.add_operation(account, Operation.EXPENSE, '4000', date=last_month)
        response = self.budgets_page()
        self.assertContains(response, '0 / 5\xa0000 ₽')
        self.cafe.refresh_from_db()
        self.assertEqual(self.cafe.limit, 5000)

    def test_3_zero_negative_or_not_a_number_is_rejected(self):
        for value in ['0', '-100', 'много', '']:
            response = self.set_limit(value)
            self.assertContains(response, 'field--error')
            self.assertContains(response, 'Введите лимит больше 0')
        self.cafe.refresh_from_db()
        self.assertIsNone(self.cafe.limit)


class US11CategoryReport(WalletTestCase):
    def report(self, month=None):
        query = {'month': month.strftime('%Y-%m')} if month else {}
        return self.client.get(reverse('category_report', args=[self.wallet.pk]), query)

    def test_1_sectors_sum_equals_month_expenses_without_incomes(self):
        account = self.add_account(initial_balance='10000')
        food = self.wallet.categories.get(name='Продукты')
        self.add_operation(account, Operation.EXPENSE, '300')
        Operation.objects.create(account=account, kind=Operation.EXPENSE, amount='200', category=food)
        self.add_operation(account, Operation.INCOME, '5000')
        self.add_operation(account, Operation.EXPENSE, '999', date=timezone.localdate().replace(day=1) - timedelta(days=1))
        response = self.report()
        self.assertEqual(response.context['total'], 500)
        self.assertEqual(sum(row['total'] for row in response.context['rows']), 500)
        self.assertContains(response, '60 %')
        self.assertContains(response, '40 %')
        self.assertContains(response, '500 ₽')

    def test_2_month_switches_with_arrows_and_future_is_unavailable(self):
        current = timezone.localdate().replace(day=1)
        previous = (current - timedelta(days=1)).replace(day=1)
        account = self.add_account(initial_balance='10000')
        self.add_operation(account, Operation.EXPENSE, '700', date=previous)
        response = self.report()
        self.assertContains(response, f'href="?month={previous:%Y-%m}"')
        self.assertContains(response, 'month__arrow--off')
        response = self.report(previous)
        self.assertEqual(response.context['total'], 700)
        self.assertContains(response, f'href="?month={current:%Y-%m}"')
        future = (current + timedelta(days=40)).replace(day=1)
        self.assertEqual(self.report(future).context['month'], current)

    def test_3_month_without_expenses_shows_text(self):
        self.assertContains(self.report(), 'За этот месяц трат нет')


class US16AccountReport(WalletTestCase):
    def report(self):
        return self.client.get(reverse('account_report', args=[self.wallet.pk]))

    def test_1_each_account_has_sum_and_share_and_total_matches(self):
        card = self.add_account('Сбер карта', '10000')
        cash = self.add_account('Наличные', '5000')
        self.add_operation(card, Operation.EXPENSE, '400')
        self.add_operation(card, Operation.EXPENSE, '200')
        self.add_operation(cash, Operation.EXPENSE, '400')
        self.add_operation(card, Operation.INCOME, '3000')
        self.add_operation(cash, Operation.EXPENSE, '999', date=timezone.localdate().replace(day=1) - timedelta(days=1))
        response = self.report()
        spent = {row['account'].name: (row['spent'], row['share']) for row in response.context['rows']}
        self.assertEqual(spent, {'Сбер карта': (600, 60), 'Наличные': (400, 40)})
        self.assertEqual(response.context['total'], 1000)
        self.assertContains(response, 'Сбер · 60 %')
        self.assertContains(response, '1\xa0000 ₽')

    def test_2_account_opens_feed_of_only_this_account(self):
        card = self.add_account('Сбер карта', '10000')
        cash = self.add_account('Наличные', '5000')
        self.add_operation(card, Operation.EXPENSE, '400', place='Пятёрочка')
        self.add_operation(cash, Operation.EXPENSE, '300', place='Шаурма')
        url = reverse('account_detail', args=[card.pk])
        self.assertContains(self.report(), f'href="{url}"')
        response = self.client.get(url)
        self.assertContains(response, 'Пятёрочка')
        self.assertNotContains(response, 'Шаурма')
