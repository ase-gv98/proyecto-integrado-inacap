from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from oirs.models import Usuario, Departamento, EncuestaAtencion

class DashboardTests(APITestCase):
    def setUp(self):
        self.a = Departamento.objects.create(nombre_depto='CESFAM Pulmahue')
        self.b = Departamento.objects.create(nombre_depto='CESFAM Las Colinas')
        for dept in (self.a, self.b):
            EncuestaAtencion.objects.create(id_departamento=dept, trato_recibido=5, tiempo_espera=3, claridad_informacion=4, satisfaccion_general=4)
        self.user = User.objects.create_user(username='prueba@example.com')
        self.perfil = Usuario.objects.create(rut='12345678-9', nombre='Prueba', email=self.user.username, rol='DIRECCION', id_departamento=self.a)

    def test_anonimo(self):
        self.assertEqual(self.client.get('/api/dashboard/').status_code, 401)

    def test_alcance(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get('/api/dashboard/').data['satisfaccion']['total'], 1)
        self.assertEqual(self.client.get('/api/dashboard/', {'departamento': self.b.pk}).status_code, 403)
        self.perfil.rol = 'ADMINISTRADOR'
        self.perfil.save()
        self.assertEqual(self.client.get('/api/dashboard/').data['satisfaccion']['total'], 2)
        self.perfil.rol = 'COMUNICACIONES'
        self.perfil.save()
        self.assertNotIn('oirs', self.client.get('/api/dashboard/').data)

    def test_encuesta_publica(self):
        datos = dict(id_departamento=self.a.pk, trato_recibido=5, tiempo_espera=3, claridad_informacion=4, satisfaccion_general=4)
        self.assertEqual(self.client.post('/api/encuestas-atencion/', datos, format='json').status_code, 201)
        self.assertEqual(self.client.get('/api/encuestas-atencion/').status_code, 405)
        datos['trato_recibido'] = 6
        self.assertEqual(self.client.post('/api/encuestas-atencion/', datos, format='json').status_code, 400)

    def test_comunicaciones_sin_acceso_oirs(self):
        self.perfil.rol = 'COMUNICACIONES'
        self.perfil.save()
        self.client.force_authenticate(self.user)
        respuesta = self.client.get('/api/dashboard/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), {'rol', 'contenidos'})
        for ruta in ('solicitudes', 'estados', 'encuestas', 'departamentos', 'administracion/usuarios'):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(f'/api/{ruta}/').status_code, 403)
                self.assertEqual(self.client.post(f'/api/{ruta}/', {}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/dashboard/establecimiento/registro/', {}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/dashboard/municipal/gestionar/1/', {}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/dashboard/establecimiento/gestionar/1/', {}, format='json').status_code, 403)

    def test_permisos_y_transiciones(self):
        from oirs.models import Solicitud, EstadoSolicitud
        solicitud = Solicitud.objects.create(id_departamento=self.a, tipo_solicitud='Consulta', descripcion='Dato privado', correo='privado@example.com')
        otra = Solicitud.objects.create(id_departamento=self.b, tipo_solicitud='Consulta', descripcion='Otro')
        self.client.force_authenticate(self.user)
        ruta = f'/api/solicitudes/{solicitud.pk}/'
        self.assertNotIn('correo', self.client.get(ruta).data)
        self.assertNotIn('descripcion', self.client.get(ruta).data)
        self.assertEqual(self.client.get(f'/api/solicitudes/{otra.pk}/').status_code, 404)
        self.perfil.rol = 'OIRS_ESTABLECIMIENTO'
        self.perfil.save()
        self.assertEqual(self.client.post(f'/api/dashboard/establecimiento/gestionar/{otra.pk}/', {'departamento': self.a.pk, 'estado': 'Derivado'}, format='json').status_code, 404)
        self.perfil.rol = 'OIRS_MUNICIPAL'
        self.perfil.save()
        self.assertEqual(self.client.delete(ruta).status_code, 403)
        gestion = f'/api/dashboard/municipal/gestionar/{solicitud.pk}/'
        self.assertEqual(self.client.post(gestion, {'departamento': self.b.pk, 'estado': 'En Proceso'}, format='json').status_code, 400)
        self.assertEqual(self.client.post(gestion, {'departamento': self.a.pk, 'estado': 'Cerrado'}, format='json').status_code, 400)
        self.assertEqual(self.client.post(gestion, {'departamento': self.a.pk, 'estado': 'Respondido'}, format='json').status_code, 200)
        self.assertEqual(self.client.post(gestion, {'departamento': self.a.pk, 'estado': 'Cerrado'}, format='json').status_code, 200)
        self.assertEqual(self.client.get('/api/dashboard/').data['oirs']['tasa_respuesta'], 50.0)
