from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from oirs.models import Departamento
from .catalogo import ESTABLECIMIENTOS
from .serializers import EncuestaAtencionSerializer

class EstablecimientosEncuesta(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(list(Departamento.objects.filter(nombre_depto__in=ESTABLECIMIENTOS).values('id_departamento', 'nombre_depto').order_by('nombre_depto')))

class RegistrarEncuesta(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EncuestaAtencionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Encuesta registrada.'}, status=status.HTTP_201_CREATED)
