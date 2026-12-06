from django.urls import path
from .views import (
    RegisterView,
    LoginInitiateView,
    LoginVerifyOTPView,
    ResendOTPView,
    CustomTokenRefreshView,
    LogoutView,
    UserProfileView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('login/initiate/', LoginInitiateView.as_view(), name='auth-login-initiate'),
    path('login/verify-otp/', LoginVerifyOTPView.as_view(), name='auth-login-verify'),
    path('login/resend-otp/', ResendOTPView.as_view(), name='auth-login-resend'),
    path('token/refresh/', CustomTokenRefreshView.as_view(), name='auth-token-refresh'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('me/', UserProfileView.as_view(), name='auth-profile'),
]