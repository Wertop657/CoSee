from django.urls import path

from . import views

urlpatterns = [
    path('', views.wallet_list, name='wallet_list'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('wallets/new/', views.wallet_create, name='wallet_create'),
    path('wallets/<int:pk>/', views.wallet_detail, name='wallet_detail'),
]
