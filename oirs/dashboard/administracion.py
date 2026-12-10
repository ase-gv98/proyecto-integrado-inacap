from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers, generics
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from oirs.models import Usuario, Departamento
from oirs.encuestas.catalogo import ESTABLECIMIENTOS

class SoloAdministrador(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        perfiles = Usuario.objects.filter(email__iexact=request.user.username)
        return perfiles.count() == 1 and perfiles.filter(rol=Usuario.Rol.ADMINISTRADOR).exists()

class UsuarioAdminSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False, max_length=128)
    class Meta:
        model = Usuario
        fields = ('id_usuario', 'rut', 'nombre', 'email', 'rol', 'id_departamento', 'password')
        read_only_fields = ('id_usuario',)

    def validate(self, attrs):
        obj = self.instance
        email = attrs.get('email', getattr(obj, 'email', '')).strip().lower()
        if obj and email != obj.email.lower():
            raise serializers.ValidationError({'email': 'El correo de acceso no se puede cambiar desde esta sección.'})
        qs = Usuario.objects.filter(email__iexact=email)
        if obj:
            qs = qs.exclude(pk=obj.pk)
        if qs.exists() or (not obj and User.objects.filter(username__iexact=email).exists()):
            raise serializers.ValidationError({'email': 'Correo de acceso ya registrado.'})
        attrs['email'] = obj.email if obj else email
        rol = attrs.get('rol', getattr(obj, 'rol', None))
        dept = attrs.get('id_departamento', getattr(obj, 'id_departamento', None))
        if rol in ('DIRECCION', 'OIRS_ESTABLECIMIENTO') and not dept:
            raise serializers.ValidationError({'id_departamento': 'Seleccione un establecimiento.'})
        if obj and obj.email.lower() == self.context['request'].user.username.lower() and rol != obj.rol:
            raise serializers.ValidationError({'rol': 'No puede cambiar su propio rol.'})
        password = attrs.get('password')
        if not obj and not password:
            raise serializers.ValidationError({'password': 'Ingrese una contraseña.'})
        if password:
            try:
                validate_password(password, User(username=email, email=email, first_name=attrs.get('nombre', getattr(obj, 'nombre', ''))))
            except DjangoValidationError as exc:
                raise serializers.ValidationError({'password': exc.messages})
            attrs['password'] = make_password(password, hasher='pbkdf2_sha256')
        return attrs

class DepartamentoAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = ('id_departamento', 'nombre_depto')
        read_only_fields = ('id_departamento',)
    def validate_nombre_depto(self, value):
        if value.strip().casefold() == "cesfam conunhuenu":
            raise serializers.ValidationError("Utilice CESFAM Conunhueno, nombre del catálogo existente.")
        if self.instance and self.instance.nombre_depto in ESTABLECIMIENTOS and value.strip() != self.instance.nombre_depto:
            raise serializers.ValidationError("Este nombre pertenece al catálogo público de encuestas y no se puede cambiar aquí.")
        qs = Departamento.objects.filter(nombre_depto__iexact=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe un departamento con ese nombre.')
        return value.strip()

class UsuarioLista(generics.ListCreateAPIView):
    permission_classes = [SoloAdministrador]
    queryset = Usuario.objects.all()
    serializer_class = UsuarioAdminSerializer
    pagination_class = None

class UsuarioDetalle(generics.RetrieveUpdateAPIView):
    permission_classes = [SoloAdministrador]
    queryset = Usuario.objects.all()
    serializer_class = UsuarioAdminSerializer

class DepartamentoLista(generics.ListCreateAPIView):
    permission_classes = [SoloAdministrador]
    queryset = Departamento.objects.all()
    serializer_class = DepartamentoAdminSerializer
    pagination_class = None

class DepartamentoDetalle(generics.RetrieveUpdateAPIView):
    permission_classes = [SoloAdministrador]
    queryset = Departamento.objects.all()
    serializer_class = DepartamentoAdminSerializer

class ConfiguracionAdmin(APIView):
    permission_classes = [SoloAdministrador]
    def get(self, request):
        return Response({'roles': [{'valor': v, 'nombre': n} for v,n in Usuario.Rol.choices], 'plazo_dias': 15, 'feriados': False, 'estado_usuario_disponible': False})
