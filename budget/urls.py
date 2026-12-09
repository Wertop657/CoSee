from django.urls import path

from . import views

urlpatterns = [
    path('', views.wallet_list, name='wallet_list'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('wallets/new/', views.wallet_create, name='wallet_create'),
    path('wallets/<int:pk>/', views.wallet_detail, name='wallet_detail'),
    path('wallets/<int:pk>/accounts/new/', views.account_create, name='account_create'),
    path('wallets/<int:pk>/expenses/new/', views.expense_create, name='expense_create'),
    path('wallets/<int:pk>/incomes/new/', views.income_create, name='income_create'),
    path('wallets/<int:pk>/budgets/', views.budgets, name='budgets'),
    path('wallets/<int:pk>/reports/categories/', views.category_report, name='category_report'),
    path('wallets/<int:pk>/reports/accounts/', views.account_report, name='account_report'),
    path('categories/<int:pk>/limit/', views.limit_edit, name='limit_edit'),
    path('accounts/<int:pk>/', views.account_detail, name='account_detail'),
    path('accounts/<int:pk>/delete/', views.account_delete, name='account_delete'),
    path('accounts/<int:pk>/archive/', views.account_archive, name='account_archive'),
]
