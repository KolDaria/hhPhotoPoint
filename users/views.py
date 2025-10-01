import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import UserRegisterForm
from .models import Profile
from .services import NotificationService

User = get_user_model()


def registration_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.is_active = False
            token = secrets.token_hex(16)
            user.token = token
            user.save()

            # Отправка email-подтверждения
            notification_service = NotificationService()
            email_confirm_context = {
                'subject': 'Подтверждение вашей электронной почты',
                'template_name': 'confirm_email.html',
                'user': user,
                'confirmation_url': request.build_absolute_uri(reverse('email_confirm',
                                                                       kwargs={'token': token})),
            }
            if user.email:
                notification_service.send_notification(user, 'email', email_confirm_context)

            messages.success(request, "Пожалуйста, подтвердите свою электронную почту.")
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Ошибка в поле {field}: {error}")

    else:
        form = UserRegisterForm()

    return render(request, 'register.html', {'form': form})


@login_required
def profile_view(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = Profile.objects.create(user=request.user)

    return render(request, 'profile.html', {'profile': profile})


def send_welcome_notification(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    notification_service = NotificationService()

    email_context = {
        'subject': 'Добро пожаловать!',
        'template_name': 'users/welcome.html',
        'user': user,
        'greeting': 'Здравствуйте',
        'message_body': 'Добро пожаловать на наш замечательный сайт! Мы рады вас видеть.',
        'signature': 'Команда вашего сайта',
    }

    telegram_context = {
        'text': f'Привет, {user.email}! Добро пожаловать!',
    }

    sms_context = {
        'text': f'Добро пожаловать, {user.email}! Рады вас видеть!',
    }

    if user.email and settings.EMAIL_HOST_USER:
        success = notification_service.send_notification(
            user,
            'email',
            context=email_context
        )
        if success:
            print(f"Успешно отправлено email пользователю {user.email}")
        else:
            print(f"Не удалось отправить email пользователю {user.email}")

    if user.tg_chat_id and settings.TELEGRAM_BOT_TOKEN:
        success = notification_service.send_notification(
            user,
            'telegram',
            context=telegram_context
        )
        if success:
            print(f"Успешно отправлено Telegram пользователю {user.email}")
        else:
            print(f"Не удалось отправить Telegram пользователю {user.email}")

    if user.phone_number:
        success = notification_service.send_notification(
            user,
            'sms',
            context=sms_context
        )
        if success:
            print(f"Успешно отправлено SMS пользователю {user.email}")
        else:
            print(f"Не удалось отправить SMS пользователю {user.email}")

    return render(request, 'notification_success.html', {})


def email_confirm_view(request, token):
    try:
        user = User.objects.get(token=token)
        if not user.is_active:
            user.is_active = True
            user.token = None
            user.save()
            return render(request, 'email_confirm_success.html', {'username': user.email})
        else:
            return render(request, 'email_confirm_error.html',
                          {'message': 'Ваша почта уже подтверждена.'})
    except User.DoesNotExist:
        return render(request, 'email_confirm_error.html',
                      {'message': 'Недействительный токен.'})
