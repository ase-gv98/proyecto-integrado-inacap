from datetime import date, timedelta
from zoneinfo import ZoneInfo
from django.db.models import Avg, Count, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce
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
                          'tasa_respuesta': porcentaje(estados['Respondido'] + estados['Cerrado'], total)},
                 'satisfaccion': {'total': n, 'satisfechos': porcentaje(satisfechos, n), 'neutros': porcentaje(neutros, n), 'insatisfechos': porcentaje(insatisfechos, n),
                                  'promedios': encuestas.aggregate(**{c: Avg(c) for c in ('trato_recibido','tiempo_espera','claridad_informacion','satisfaccion_general')})}}
        if rol == 'ADMINISTRADOR':
            usuarios = Usuario.objects.filter(id_departamento__in=departamentos) if departamento else Usuario.objects.all()
            datos['administracion'] = {'usuarios': usuarios.count(), 'departamentos': departamentos.count(), 'usuarios_por_rol': list(usuarios.order_by().values('rol').annotate(total=Count('pk')))}
        return Response(datos)
