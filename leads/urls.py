from django.urls import path
from .views import *

urlpatterns = [
    path('leads', LeadView.as_view(), name='lead-view'),
]