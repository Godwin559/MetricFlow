"""
URL configuration for metricflow_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
"""


from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    # Admin Interface
    path('admin/', admin.site.urls),

    # Frontend & Authentication Routes
    path('', views.landing_page, name='landing_page'),
    path('login/', views.login_page, name='login_page'),
    path('submit-request/', views.submit_request, name='submit_request'),
    path('admin-login-check/', views.admin_login_check, name='admin_login_check'),
    path('user-login-check/', views.user_login_check, name='user_login_check'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('approve-request/<int:req_id>/', views.approve_request, name='approve_request'),
    path('reject-request/<int:req_id>/', views.reject_request, name='reject_request'),
    path('dashboard/', views.dashboard_page, name='dashboard_page'),
    path('delete-request/<int:req_id>/', views.delete_request, name='delete_request'),
    # API & Integration Endpoints
    path('api/connect-store/', views.connect_store_api, name='connect_store_api'),
    path('api/disconnect-store/', views.disconnect_store, name='disconnect_store'),
    path('api/orders/', views.order_list_create, name='order_list_create'),
    path('api/predict/', views.predict_sales_view, name='predict_sales'),
    path('get-dashboard-data/', views.get_dashboard_data, name='get_dashboard_data'),
    path('api/chat-advisor/', views.chat_advisor, name='chat_advisor'),
]