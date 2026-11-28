
from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('my-account/', views.my_account, name='my_account'),
    path('logout/', views.user_logout, name='logout'),
]
