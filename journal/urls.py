from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('entries/', views.entry_list, name='entry_list'),
    path('entries/new/', views.new_entry, name='new_entry'),
    path('entries/<int:pk>/', views.entry_detail, name='entry_detail'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('graph/', views.graph_view, name='graph'),
    path('api/graph/', views.api_graph_data, name='api_graph'),
]
