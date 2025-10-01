import requests
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags


class NotificationService:

    def send_sms(self, to_number: str, message: str) -> bool:
        """
        Отправка SMS (заглушка).
        """
        if not to_number:
            print("Номер телефона получателя не указан. Невозможно отправить SMS.")
            return False

        print("--- Имитация отправки SMS ---")
        print(f"Провайдер: {getattr(settings, 'SMS_PROVIDER_NAME', 'Не указан')}")
        print(f"Кому: {to_number}")
        print(f"Сообщение: {message}")
        if hasattr(settings, 'SMS_API_KEY') and settings.SMS_API_KEY:
            print(f"Используется API ключ: {settings.SMS_API_KEY[:5]}...")
        if hasattr(settings, 'SMS_FROM_NUMBER') and settings.SMS_FROM_NUMBER:
            print(f"Отправитель: {settings.SMS_FROM_NUMBER}")
        print("-----------------------------")
        return True

    def send_telegram_message(self, chat_id, message):
        """
        Отправка в tg
        """
        params = {
            'text': message,
            'chat_id': chat_id,
        }
        try:
            response = requests.post(f'{settings.TELEGRAM_URL}{settings.TELEGRAM_BOT_TOKEN}/sendMessage', data=params)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при отправке Telegram сообщения: {e}")
            return False
        return True

    def send_email(self, to_emails, subject, template_name, context):
        """
        Отправка на email
        """
        if not settings.EMAIL_HOST_USER:
            print("Настройки email не полные. Невозможно отправить email.")
            return False
        try:
            html_message = render_to_string(template_name, context)
            plain_message = strip_tags(html_message)
            send_mail(subject, plain_message, settings.EMAIL_HOST_USER, to_emails, html_message=html_message)
            print(f"Email отправлен на: {', '.join(to_emails)}")
            return True
        except Exception as e:
            print(f"Ошибка при отправке email: {e}")
            return False

    def send_notification(self, user, notification_type, context):
        """
        Отправка уведомления пользователю по доступным каналам
        """
        if context is None:
            context = {}

        if notification_type == "email":
            if user.email and 'subject' in context and 'template_name' in context:
                subject = context['subject']
                template_name = context['template_name']
                success = self.send_email([user.email], subject, template_name, context)
                if not success:
                    print(f"Не удалось отправить email для {user.email}")
            else:
                print(
                    "Невозможно отправить email: email пользователя отсутствует или в контексте нет "
                    "'subject'/'template_name'.")

        elif notification_type == "telegram":
            if user.tg_chat_id and 'text' in context:
                text = context['text']
                success = self.send_telegram_message(user.tg_chat_id, text)
                if not success:
                    print(f"Не удалось отправить Telegram для {user.tg_chat_id}")

            else:
                print("Невозможно отправить Telegram сообщение: "
                      "Telegram chat ID пользователя отсутствует или в контексте нет 'text'.")

        elif notification_type == "sms":
            if user.phone_number and 'text' in context:
                text = context['text']
                success = self.send_sms(user.phone_number, text)
                if not success:
                    print(f"Не удалось отправить SMS для {user.phone_number}")
            else:
                print("Невозможно отправить SMS: номер телефона пользователя отсутствует или в контексте нет 'text'.")
        else:
            print(f"Неизвестный тип уведомления: {notification_type}")
