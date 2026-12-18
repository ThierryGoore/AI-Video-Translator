from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication

ACCESS_COOKIE = "avt_access"
REFRESH_COOKIE = "avt_refresh"


class CookieJWTAuthentication(JWTAuthentication):
    """Reads the access token from an httpOnly cookie, falling back to the Bearer header."""

    def authenticate(self, request):
        header = self.get_header(request)
        raw = self.get_raw_token(header) if header else request.COOKIES.get(ACCESS_COOKIE)
        if raw is None:
            return None
        validated = self.get_validated_token(raw)
        return self.get_user(validated), validated

    def authenticate_header(self, request):
        return 'Bearer realm="api"'


def set_auth_cookies(response, access=None, refresh=None):
    common = dict(httponly=True, secure=settings.AUTH_COOKIE_SECURE, samesite=settings.AUTH_COOKIE_SAMESITE, path="/")
    jwt = settings.SIMPLE_JWT
    if access:
        response.set_cookie(ACCESS_COOKIE, access, max_age=int(jwt["ACCESS_TOKEN_LIFETIME"].total_seconds()), **common)
    if refresh:
        response.set_cookie(REFRESH_COOKIE, refresh, max_age=int(jwt["REFRESH_TOKEN_LIFETIME"].total_seconds()), **common)


def clear_auth_cookies(response):
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")
