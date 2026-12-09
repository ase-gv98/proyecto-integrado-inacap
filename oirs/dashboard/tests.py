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
