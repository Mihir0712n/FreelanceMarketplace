from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('api/messages/<int:contact_id>/', views.get_chat_history, name='get_chat_history'),
    path('api/messages/upload/', views.upload_attachment, name='upload_attachment'),
]
