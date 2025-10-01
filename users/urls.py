from django.urls import path

from . import views

urlpatterns = [
    path('send_welcome/<int:user_id>/', views.send_welcome_notification, name='send_welcome'),
    path('email-confirm/<str:token>/', views.email_confirm_view, name='email_confirm'),
    path('register/', views.registration_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
]
