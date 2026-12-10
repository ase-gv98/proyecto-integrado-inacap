from datetime import date, timedelta
from zoneinfo import ZoneInfo
from django.db.models import Avg, Count, Q, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce, TruncMonth
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from oirs.models import Usuario, Departamento, Solicitud, EstadoSolicitud, EncuestaAtencion

GLOBAL = {'ADMINISTRADOR', 'OIRS_MUNICIPAL'}
LOCAL = {'OIRS_ESTABLECIMIENTO', 'DIRECCION'}
CHILE = ZoneInfo('America/Santiago')

def porcentaje(n, total):
    return round(n * 100 / total, 1) if total else None

class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        perfiles = list(Usuario.objects.filter(email__iexact=request.user.username)[:2])
        if len(perfiles) != 1:
            raise PermissionDenied('Perfil no disponible.')
        perfil = perfiles[0]
        rol = perfil.rol
        if rol == 'COMUNICACIONES':
            return Response({'rol': rol, 'contenidos': None})
        if rol not in GLOBAL | LOCAL:
            raise PermissionDenied()
        departamentos = Departamento.objects.all()
        if rol in LOCAL:
            if not perfil.id_departamento_id:
                raise PermissionDenied('No tiene establecimiento asignado.')
            departamentos = departamentos.filter(pk=perfil.id_departamento_id)
        opciones = list(departamentos.values('id_departamento', 'nombre_depto'))
        departamento = request.query_params.get('departamento')
        if departamento:
            try:
                departamento = int(departamento)
            except ValueError:
                raise ValidationError({'departamento': 'Identificador inválido.'})
            if not departamentos.filter(pk=departamento).exists():
                raise PermissionDenied('Establecimiento fuera de su alcance.')
            departamentos = departamentos.filter(pk=departamento)
        solicitudes = Solicitud.objects.filter(id_departamento__in=departamentos)
        encuestas = EncuestaAtencion.objects.filter(id_departamento__in=departamentos)
        fechas = {}
        for parametro, operador in [('desde', 'gte'), ('hasta', 'lte')]:
            valor = request.query_params.get(parametro)
            if valor:
                try:
                    fechas[operador] = date.fromisoformat(valor)
                except ValueError:
                    raise ValidationError({parametro: 'Use AAAA-MM-DD.'})
        if fechas.get('gte', date.min) > fechas.get('lte', date.max):
            raise ValidationError('Intervalo de fechas inválido.')
        from django.db.models.functions import TruncDate
        solicitudes = solicitudes.annotate(dia=TruncDate('fecha_ingreso', tzinfo=CHILE))
        encuestas = encuestas.annotate(dia=TruncDate('fecha_registro', tzinfo=CHILE))
        for operador, valor in fechas.items():
            solicitudes = solicitudes.filter(**{f'dia__{operador}': valor})
            encuestas = encuestas.filter(**{f'dia__{operador}': valor})
        ultimo = EstadoSolicitud.objects.filter(id_solicitud=OuterRef('pk')).order_by('-fecha_actualizacion', '-pk')
        solicitudes = solicitudes.annotate(estado=Coalesce(Subquery(ultimo.values('nombre_estado')[:1]), Value('Ingresado')))
        total = solicitudes.count()
        estados = {estado: 0 for estado in EstadoSolicitud.NombreEstado.values}
        estados.update({r['estado']: r['total'] for r in solicitudes.order_by().values('estado').annotate(total=Count('pk'))})
        tipos = {tipo: 0 for tipo in Solicitud.TipoSolicitud.values}
        tipos.update({r['tipo_solicitud']: r['total'] for r in solicitudes.order_by().values('tipo_solicitud').annotate(total=Count('pk'))})
        hoy = timezone.localtime(timezone.now(), CHILE).date()
        abiertas = solicitudes.exclude(estado__in=['Respondido', 'Cerrado'])
        n = encuestas.count()
        satisfechos = encuestas.filter(satisfaccion_general__gte=4).count()
        neutros = encuestas.filter(satisfaccion_general=3).count()
        insatisfechos = encuestas.filter(satisfaccion_general__lte=2).count()
        datos = {'rol': rol, 'establecimientos': opciones,
                 'oirs': {'total': total, 'estados': estados, 'tipos': tipos,
                          'vencidos': abiertas.filter(plazo_respuesta__lt=hoy).count(),
                          'proximos_vencer': abiertas.filter(plazo_respuesta__range=(hoy, hoy + timedelta(days=3))).count(),
                          'tasa_respuesta': None},
                 'satisfaccion': {'total': n, 'satisfechos': porcentaje(satisfechos, n), 'neutros': porcentaje(neutros, n), 'insatisfechos': porcentaje(insatisfechos, n),
                                  'promedios': encuestas.aggregate(**{c: Avg(c) for c in ('trato_recibido','tiempo_espera','claridad_informacion','satisfaccion_general')})}}
        if rol in GLOBAL | LOCAL:
            datos['oirs']['por_establecimiento'] = list(solicitudes.order_by().values('id_departamento__nombre_depto').annotate(total=Count('pk')).order_by('-total', 'id_departamento__nombre_depto'))
            datos['oirs']['requerimientos'] = list(solicitudes.order_by('-fecha_ingreso').values('id_solicitud', 'folio', 'tipo_solicitud', 'estado', 'plazo_respuesta', 'fecha_ingreso', 'id_departamento__nombre_depto')[:100])
            datos['satisfaccion']['evolucion'] = [dict(mes=r['mes'].strftime('%Y-%m'), porcentaje=porcentaje(r['buenas'], r['total'])) for r in encuestas.annotate(mes=TruncMonth('fecha_registro', tzinfo=CHILE)).values('mes').annotate(total=Count('pk'), buenas=Count('pk', filter=Q(satisfaccion_general__gte=4))).order_by('mes')]
        if rol in GLOBAL | LOCAL:
            if rol in GLOBAL | LOCAL:
                datos['oirs']['requerimientos'] = list(solicitudes.order_by('-fecha_ingreso').values('id_solicitud','folio','tipo_solicitud','estado','plazo_respuesta','fecha_ingreso','id_departamento__nombre_depto'))
            datos['oirs']['hoy'] = hoy.isoformat()
            datos['satisfaccion']['por_establecimiento'] = [dict(nombre=r['id_departamento__nombre_depto'], total=r['total'], porcentaje=porcentaje(r['buenas'],r['total'])) for r in encuestas.order_by().values('id_departamento__nombre_depto').annotate(total=Count('pk'), buenas=Count('pk',filter=Q(satisfaccion_general__gte=4))).order_by('id_departamento__nombre_depto')]
            primera = EstadoSolicitud.objects.filter(id_solicitud=OuterRef('pk'), nombre_estado='Respondido').order_by('fecha_actualizacion','pk')
            respondidas = solicitudes.annotate(respuesta=Subquery(primera.values('fecha_actualizacion')[:1])).exclude(respuesta=None)
            tiempos = [(timezone.localtime(r['respuesta'], CHILE).date(), timezone.localtime(r['fecha_ingreso'], CHILE).date(), r['plazo_respuesta']) for r in respondidas.values('respuesta','fecha_ingreso','plazo_respuesta')]
            datos['oirs']['tasa_respuesta'] = porcentaje(len(tiempos), total)
            datos['oirs']['tiempo_promedio'] = round(sum((r-i).days for r,i,p in tiempos)/len(tiempos),1) if tiempos else None
            datos['oirs']['dentro_plazo'] = porcentaje(sum(r<=p for r,i,p in tiempos),len(tiempos))
        if rol in GLOBAL | LOCAL:
            datos['oirs']['evolucion'] = [dict(mes=r['mes'].strftime('%Y-%m'), total=r['total'], reclamos=r['reclamos']) for r in solicitudes.order_by().annotate(mes=TruncMonth('fecha_ingreso', tzinfo=CHILE)).values('mes').annotate(total=Count('pk'), reclamos=Count('pk', filter=Q(tipo_solicitud='Reclamo'))).order_by('mes')]
        if rol == 'ADMINISTRADOR':
            usuarios = Usuario.objects.filter(id_departamento__in=departamentos) if departamento else Usuario.objects.all()
            filas = datos['oirs']['requerimientos']
            historiales = {r['id_solicitud']: [] for r in filas}
            for estado in EstadoSolicitud.objects.filter(id_solicitud_id__in=historiales).order_by('fecha_actualizacion', 'pk').values('id_solicitud_id', 'nombre_estado', 'fecha_actualizacion'):
                historiales[estado.pop('id_solicitud_id')].append(estado)
            for fila in filas:
                fila['historial'] = historiales[fila['id_solicitud']]
            datos['administracion'] = {'usuarios': usuarios.count(), 'departamentos': departamentos.count(), 'usuarios_por_rol': list(usuarios.order_by().values('rol').annotate(total=Count('pk')))}
        return Response(datos)

def validar_transicion(solicitud, estado, destino):
    ultimo = solicitud.estados.order_by("-fecha_actualizacion", "-pk").first()
    actual = ultimo.nombre_estado if ultimo else "Ingresado"
    if destino != solicitud.id_departamento_id and estado != "Derivado":
        raise ValidationError("Para transferir a otro establecimiento seleccione Derivado.")
    if actual == "Cerrado" and (estado != actual or destino != solicitud.id_departamento_id):
        raise ValidationError("Una solicitud cerrada no puede modificarse.")
    if estado == "Cerrado" and actual != "Cerrado" and actual != "Respondido":
        raise ValidationError("Registre el estado Respondido antes de cerrar.")
    if estado == "Ingresado" and actual != "Ingresado":
        raise ValidationError("No se puede volver al estado inicial.")
    return ultimo


class GestionMunicipalView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        from django.db import transaction
        from django.shortcuts import get_object_or_404
        perfiles = list(Usuario.objects.filter(email__iexact=request.user.username)[:2])
        if len(perfiles) != 1 or perfiles[0].rol not in GLOBAL:
            raise PermissionDenied()
        estado = request.data.get('estado')
        if estado not in EstadoSolicitud.NombreEstado.values:
            raise ValidationError({'estado': 'Estado inválido.'})
        try:
            dept = int(request.data.get('departamento'))
        except (ValueError, TypeError):
            raise ValidationError({'departamento': 'Identificador inválido.'})
        departamento = get_object_or_404(Departamento, pk=dept)
        with transaction.atomic():
            solicitud = get_object_or_404(Solicitud.objects.select_for_update(), pk=pk)
            ultimo = validar_transicion(solicitud, estado, dept)
            cambio = solicitud.id_departamento_id != dept
            solicitud.id_departamento = departamento
            solicitud.save(update_fields=['id_departamento'])
            ultimo = solicitud.estados.order_by('-fecha_actualizacion','-pk').first()
            if not ultimo or ultimo.nombre_estado != estado or cambio:
                EstadoSolicitud.objects.create(id_solicitud=solicitud, nombre_estado=estado)
        return Response({'estado': estado, 'departamento': dept})


def perfil_local(request):
    perfiles = list(Usuario.objects.filter(email__iexact=request.user.username)[:2])
    if len(perfiles) != 1 or perfiles[0].rol != 'OIRS_ESTABLECIMIENTO' or not perfiles[0].id_departamento_id:
        raise PermissionDenied('Se requiere un funcionario con establecimiento asignado.')
    return perfiles[0]


class RegistroPresencialView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.db import transaction, IntegrityError
        from rest_framework import serializers
        from oirs.serializers import PublicSolicitudSerializer
        perfil = perfil_local(request)
        class Registro(PublicSolicitudSerializer):
            establecimiento = serializers.CharField(required=False, write_only=True)
        serializer = Registro(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = dict(serializer.validated_data)
        datos.pop('establecimiento', None)
        datos['nombre_solicitante'] = datos.pop('nombre')
        datos['rut_solicitante'] = datos.pop('rut')
        try:
            with transaction.atomic():
                solicitud = Solicitud.objects.create(**datos, id_departamento_id=perfil.id_departamento_id, id_usuario=perfil)
                EstadoSolicitud.objects.create(id_solicitud=solicitud, nombre_estado='Ingresado')
        except IntegrityError:
            raise ValidationError('No fue posible registrar la solicitud. Intente nuevamente.')
        return Response({'folio': solicitud.folio, 'plazo_respuesta': solicitud.plazo_respuesta}, status=201)


class GestionEstablecimientoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from django.shortcuts import get_object_or_404
        from oirs.serializers import SolicitudSerializer, EstadoSolicitudSerializer
        perfil = perfil_local(request)
        solicitud = get_object_or_404(Solicitud, pk=pk, id_departamento_id=perfil.id_departamento_id)
        return Response({'detalle': SolicitudSerializer(solicitud).data,
                         'historial': EstadoSolicitudSerializer(solicitud.estados.all(), many=True).data,
                         'destinos': list(Departamento.objects.values('id_departamento','nombre_depto'))})

    def post(self, request, pk):
        from django.db import transaction
        from django.shortcuts import get_object_or_404
        perfil = perfil_local(request)
        estado = request.data.get('estado')
        if estado not in EstadoSolicitud.NombreEstado.values:
            raise ValidationError({'estado': 'Estado inválido.'})
        try:
            dept = int(request.data.get('departamento'))
        except (ValueError, TypeError):
            raise ValidationError({'departamento': 'Identificador inválido.'})
        if dept != perfil.id_departamento_id and estado != 'Derivado':
            raise ValidationError('Para transferir a otro establecimiento seleccione Derivado.')
        destino = get_object_or_404(Departamento, pk=dept)
        with transaction.atomic():
            solicitud = get_object_or_404(Solicitud.objects.select_for_update(), pk=pk, id_departamento_id=perfil.id_departamento_id)
            validar_transicion(solicitud, estado, dept)
            solicitud.id_departamento = destino
            solicitud.save(update_fields=['id_departamento'])
            ultimo = solicitud.estados.order_by('-fecha_actualizacion','-pk').first()
            if not ultimo or ultimo.nombre_estado != estado or dept != perfil.id_departamento_id:
                EstadoSolicitud.objects.create(id_solicitud=solicitud, nombre_estado=estado)
        return Response({'estado': estado, 'departamento': dept})
