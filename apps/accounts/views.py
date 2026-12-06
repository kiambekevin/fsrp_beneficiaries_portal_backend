from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.utils import extend_schema, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from django.contrib.auth import get_user_model
from django.utils import timezone
from .serializers import (
    LoginInitiateSerializer,
    LoginChallengeResponseSerializer,
    OTPVerifySerializer,
    RegistrationSerializer,
    UserSerializer,
)
from .services import OTPDispatcher
from .models import LoginOTP

User = get_user_model()


def _issue_jwt_pair(user):
    refresh = RefreshToken.for_user(user)
    refresh['role'] = user.role
    refresh['full_name'] = user.full_name
    refresh['county_code'] = user.county_code
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'user': UserSerializer(user).data,
    }


class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=['Auth'],
        summary='Register a new account',
        responses={201: OpenApiTypes.OBJECT},
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': 'Registration submitted. Await admin approval.',
            'email': user.email,
            'account_status': user.account_status,
        }, status=status.HTTP_201_CREATED)


class LoginInitiateView(APIView):
    """
    STEP 1 | Passwordless login: submit identifier only.
    An OTP is sent via email or SMS.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=['Auth'],
        summary='Step 1: Passwordless login | submit identifier → OTP sent',
        request=LoginInitiateSerializer,
        responses={200: LoginChallengeResponseSerializer},
        examples=[
            OpenApiExample(
                'Login with Email',
                value={'identifier': 'user@fsrp.go.ke'},
                request_only=True,
            ),
            OpenApiExample(
                'Login with Phone',
                value={'identifier': '+254712345678'},
                request_only=True,
            ),
            OpenApiExample(
                'Login with National ID',
                value={'identifier': '28451902'},
                request_only=True,
            ),
            OpenApiExample(
                'OTP Sent',
                value={
                    'channel': 'EMAIL',
                    'destination': 'kev***@gmail.com',
                    'expires_in_seconds': 300,
                    'message': 'OTP sent via email.',
                },
                response_only=True,
            ),
        ],
    )
    def post(self, request):
        serializer = LoginInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.user

        try:
            otp_record = OTPDispatcher.issue_otp(user, request)
        except Exception as e:
            return Response(
                {'error': f'Could not send OTP: {str(e)}'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response({
            'channel': otp_record.channel,
            'destination': otp_record.destination,
            'expires_in_seconds': 300,
            'message': f'OTP sent via {otp_record.channel.lower()}.',
        })


class LoginVerifyOTPView(APIView):
    """
    STEP 2 | Verify OTP → issue JWT tokens.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=['Auth'],
        summary='Step 2: Verify OTP → JWT tokens',
        request=OTPVerifySerializer,
        responses={200: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                'Verify Request',
                value={'identifier': 'user@fsrp.go.ke', 'otp': '482913'},
                request_only=True,
            ),
            OpenApiExample(
                'Verify Success',
                value={
                    'access': 'eyJ0eXAiOiJKV1Qi...',
                    'refresh': 'eyJ0eXAiOiJKV1Qi...',
                    'user': {
                        'id': 'uuid',
                        'email': 'user@fsrp.go.ke',
                        'full_name': 'Kevin Kiambe',
                        'role': 'ANALYST',
                    },
                },
                response_only=True,
            ),
        ],
    )
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']
        otp = serializer.validated_data['otp']

        if not OTPDispatcher.verify_otp(user, otp):
            return Response(
                {'error': 'Invalid or expired OTP.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(_issue_jwt_pair(user))


class ResendOTPView(APIView):
    """Resend OTP (rate-limited to 1 per 60s)."""
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=['Auth'],
        summary='Resend OTP',
        request={'application/json': {'type': 'object', 'properties': {'identifier': {'type': 'string'}}}},
    )
    def post(self, request):
        identifier = request.data.get('identifier', '').strip()
        user = User.find_by_identifier(identifier)
        if not user or not user.has_valid_access_window:
            return Response({'error': 'Account not found or inactive.'}, status=404)

        recent = LoginOTP.objects.filter(
            user=user, purpose=LoginOTP.Purpose.LOGIN
        ).order_by('-created_at').first()
        if recent and (timezone.now() - recent.created_at).total_seconds() < 60:
            return Response({'error': 'Please wait before requesting another OTP.'}, status=429)

        try:
            otp_record = OTPDispatcher.issue_otp(user, request)
        except Exception as e:
            return Response({'error': f'Could not send OTP: {str(e)}'}, status=503)

        return Response({
            'channel': otp_record.channel,
            'destination': otp_record.destination,
            'expires_in_seconds': 300,
            'message': f'New OTP sent via {otp_record.channel.lower()}.',
        })


class CustomTokenRefreshView(TokenRefreshView):
    @extend_schema(tags=['Auth'], summary='Refresh access token')
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Auth'],
        summary='Logout (blacklist refresh token)',
        request={'application/json': {'type': 'object', 'properties': {'refresh': {'type': 'string'}}}},
    )
    def post(self, request):
        try:
            token = RefreshToken(request.data.get('refresh'))
            token.blacklist()
            return Response({'message': 'Logged out.'}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Auth'], summary='Get or update current user profile')
    def get_object(self):
        return self.request.user