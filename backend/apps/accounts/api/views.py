from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.authentication import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from apps.billing.services import grant_signup_credits

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer


def _session_response(user, code=status.HTTP_200_OK):
    refresh = RefreshToken.for_user(user)
    resp = Response(UserSerializer(user).data, status=code)
    set_auth_cookies(resp, access=str(refresh.access_token), refresh=str(refresh))
    return resp


class AuthBase(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


@extend_schema(request=RegisterSerializer, responses=UserSerializer)
class RegisterView(AuthBase):
    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        grant_signup_credits(user)
        return _session_response(user, status.HTTP_201_CREATED)


@extend_schema(request=LoginSerializer, responses=UserSerializer)
class LoginView(AuthBase):
    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(request, username=ser.validated_data["email"].lower(), password=ser.validated_data["password"])
        if not user or not user.is_active:
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
        return _session_response(user)


@extend_schema(request=None, responses={204: None})
class RefreshView(AuthBase):
    def post(self, request):
        token = request.COOKIES.get(REFRESH_COOKIE) or request.data.get("refresh")
        try:
            refresh = RefreshToken(token)
        except TokenError:
            return Response({"detail": "Invalid or expired session."}, status=status.HTTP_401_UNAUTHORIZED)
        resp = Response(status=status.HTTP_204_NO_CONTENT)
        set_auth_cookies(resp, access=str(refresh.access_token))
        return resp


@extend_schema(request=None, responses={204: None})
class LogoutView(AuthBase):
    def post(self, request):
        resp = Response(status=status.HTTP_204_NO_CONTENT)
        clear_auth_cookies(resp)
        return resp


class MeView(RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user
