from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.services import balance


class BalanceView(APIView):
    def get(self, request):
        return Response({"minutes": balance(request.user)})
