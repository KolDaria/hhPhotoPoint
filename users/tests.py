from unittest.mock import call, patch

from django.test import RequestFactory, TestCase
from django.urls import reverse

from . import views
from .models import User
from .services import NotificationService


class NotificationTests(TestCase):

    def setUp(self):
        """
        Настройка перед каждым тестом.
        """
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpassword',
            phone_number='1234567890',
            tg_chat_id='12345'
        )
        self.factory = RequestFactory()

    @patch('users.services.NotificationService.send_notification')
    def test_send_welcome_notification_view(self, mock_send_notification):
        """
        Тестирование представления send_welcome_notification.
        """
        url = reverse('send_welcome', kwargs={'user_id': self.user.pk})
        request = self.factory.get(url)
        response = views.send_welcome_notification(request, user_id=self.user.pk)

        self.assertEqual(response.status_code, 200)

        mock_send_notification.assert_called()

        expected_calls = [
            call(self.user, 'email', context={'subject': 'Добро пожаловать!',
                                              'template_name': 'users/welcome.html',
                                              'user': self.user, 'greeting': 'Здравствуйте',
                                              'message_body': 'Добро пожаловать на наш замечательный сайт! '
                                                              'Мы рады вас видеть.',
                                              'signature': 'Команда вашего сайта'}),
            call(self.user, 'telegram', context={'text': f'Привет, {self.user.email}! Добро пожаловать!'}),
            call(self.user, 'sms', context={'text': f'Добро пожаловать, {self.user.email}! Рады вас видеть!'})
        ]
        self.assertEqual(mock_send_notification.call_count, 3)
        mock_send_notification.assert_has_calls(expected_calls, any_order=True)

    def test_email_confirm_view_valid_token(self):
        """
        Тестирование представления email_confirm_view с валидным токеном.
        """
        self.user.is_active = False
        self.user.token = 'valid_token'
        self.user.save()

        url = reverse('email_confirm', kwargs={'token': 'valid_token'})
        request = self.factory.get(url)
        response = views.email_confirm_view(request, token='valid_token')

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)

    def test_email_confirm_view_invalid_token(self):
        """
        Тестирование представления email_confirm_view с невалидным токеном.
        """
        url = reverse('email_confirm', kwargs={'token': 'invalid_token'})
        request = self.factory.get(url)
        response = views.email_confirm_view(request, token='invalid_token')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Недействительный токен.')

    @patch('users.services.NotificationService.send_email')
    @patch('users.services.NotificationService.send_telegram_message')
    @patch('users.services.NotificationService.send_sms')
    def test_notification_service_send_notification(self, mock_send_sms, mock_send_telegram, mock_send_email):
        """
        Тестирование метода send_notification в NotificationService.
        """
        service = NotificationService()

        email_context = {'subject': 'Test Email', 'template_name': 'users/test.html',
                         'user': self.user, 'greeting': 'Привет', 'message_body': 'Текст письма'}
        service.send_notification(self.user, 'email', email_context)
        mock_send_email.assert_called_once()

        telegram_context = {'text': 'Test Telegram'}
        service.send_notification(self.user, 'telegram', telegram_context)
        mock_send_telegram.assert_called_once()

        sms_context = {'text': 'Test SMS'}
        service.send_notification(self.user, 'sms', sms_context)
        mock_send_sms.assert_called_once()
