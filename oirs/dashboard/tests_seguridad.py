from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from oirs.models import EncuestaAtencion
from oirs.models import Solicitud, EstadoSolicitud, Departamento, Usuario
from django.contrib.auth.hashers import make_password


class SeguridadTests(APITestCase):

    def setUp(self):
        self.a = Departamento.objects.create(nombre_depto='CESFAM Pulmahue')
        self.b = Departamento.objects.create(nombre_depto='CESFAM Las Colinas')
        for dept in (self.a, self.b):
            EncuestaAtencion.objects.create(id_departamento=dept, trato_recibido=5, tiempo_espera=3, claridad_informacion=4, satisfaccion_general=4)
        self.user = User.objects.create_user(username='prueba@example.com')
        self.perfil = Usuario.objects.create(rut='12345678-9', nombre='Prueba', email=self.user.username, rol='DIRECCION', id_departamento=self.a)
        self.solicitud = Solicitud.objects.create(
            id_departamento=self.a,
            tipo_solicitud="Consulta",
            descripcion="Informacion privada",
            correo="privado@example.com"
        )
        self.otra = Solicitud.objects.create(
            id_departamento=self.b,
            tipo_solicitud="Reclamo",
            descripcion="Otro establecimiento"
        )
        self.ruta = f"/api/solicitudes/{self.solicitud.pk}/"

    def activar(self, rol):
        self.perfil.rol = rol
        self.perfil.save()
        self.client.force_authenticate(self.user)

    def test_cp86_administrador_gestion_controlada(self):
        self.activar("ADMINISTRADOR")
        self.assertEqual(self.client.patch(self.ruta, {}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(self.ruta).status_code, 403)
        self.assertEqual(self.client.post(
            f"/api/dashboard/municipal/gestionar/{self.solicitud.pk}/",
            {"departamento": self.b.pk, "estado": "Derivado"}, format="json"
        ).status_code, 200)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.id_departamento_id, self.b.pk)
        self.assertEqual(self.client.post(f"/api/dashboard/municipal/gestionar/{self.solicitud.pk}/", {"departamento": self.b.pk, "estado": "Cerrado"}, format="json").status_code, 400)

    def test_cp87_direccion_solo_lectura(self):
        self.activar("DIRECCION")
        self.assertEqual(self.client.patch(self.ruta, {}, format="json").status_code, 403)
        self.assertEqual(self.client.post(
            "/api/dashboard/establecimiento/registro/",
            {}, format="json"
        ).status_code, 403)
        self.assertEqual(self.client.post(
            f"/api/dashboard/establecimiento/gestionar/{self.solicitud.pk}/",
            {}, format="json"
        ).status_code, 403)

    def test_cp88_detalle_operativo_administrador(self):
        self.activar("ADMINISTRADOR")
        respuesta = self.client.get(self.ruta)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data["correo"], "privado@example.com")
        self.assertEqual(respuesta.data["descripcion"], "Informacion privada")

    def test_cp89_privacidad_dashboard_direccion(self):
        self.activar("DIRECCION")
        respuesta = self.client.get("/api/dashboard/")
        self.assertEqual(respuesta.status_code, 200)
        contenido = str(respuesta.data)
        self.assertNotIn("privado@example.com", contenido)
        self.assertNotIn("Informacion privada", contenido)
        self.assertNotIn(self.otra.folio, contenido)

    def test_cp90_aislamiento_solicitudes(self):
        self.activar("OIRS_ESTABLECIMIENTO")
        self.assertEqual(self.client.get(
            f"/api/solicitudes/{self.otra.pk}/"
        ).status_code, 404)

    def test_cp91_registro_en_establecimiento_propio(self):
        self.activar("OIRS_ESTABLECIMIENTO")
        respuesta = self.client.post(
            "/api/dashboard/establecimiento/registro/",
            {
                "establecimiento": self.b.nombre_depto,
                "nombre": "Ciudadano Prueba",
                "rut": "11111111-1",
                "tipo_solicitud": "Consulta",
                "descripcion": "Prueba de aislamiento",
                "correo": "ciudadano@example.com",
                "telefono": "+56912345678"
            }, format="json"
        )
        self.assertEqual(respuesta.status_code, 201)
        solicitud = Solicitud.objects.get(folio=respuesta.data["folio"])
        self.assertEqual(solicitud.id_departamento_id, self.a.pk)

    def test_cp92_administracion_usuarios(self):
        for rol in ("OIRS_MUNICIPAL", "OIRS_ESTABLECIMIENTO",
                    "DIRECCION", "COMUNICACIONES"):
            with self.subTest(rol=rol):
                self.activar(rol)
                ruta = "/api/administracion/usuarios/"
                self.assertEqual(self.client.get(ruta).status_code, 403)
                self.assertEqual(self.client.post(ruta, {}, format="json").status_code, 403)

    def test_cp93_administracion_establecimientos(self):
        for rol in ("OIRS_MUNICIPAL", "OIRS_ESTABLECIMIENTO",
                    "DIRECCION", "COMUNICACIONES"):
            with self.subTest(rol=rol):
                self.activar(rol)
                ruta = "/api/administracion/establecimientos/"
                self.assertEqual(self.client.get(ruta).status_code, 403)
                self.assertEqual(self.client.post(ruta, {}, format="json").status_code, 403)

    def test_cp94_bloqueo_estados_antiguos(self):
        for rol in ("OIRS_MUNICIPAL", "OIRS_ESTABLECIMIENTO",
                    "ADMINISTRADOR", "DIRECCION"):
            with self.subTest(rol=rol):
                self.activar(rol)
                self.assertEqual(self.client.post(
                    "/api/estados/", {}, format="json"
                ).status_code, 403)

    def test_cp95_conservacion_tipo(self):
        self.activar("OIRS_MUNICIPAL")
        self.assertEqual(self.client.patch(
            self.ruta, {"tipo_solicitud": "Sugerencia"}, format="json"
        ).status_code, 403)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.tipo_solicitud, "Consulta")

    def test_cp96_aislamiento_encuestas(self):
        for rol in ("DIRECCION", "OIRS_ESTABLECIMIENTO"):
            with self.subTest(rol=rol):
                self.activar(rol)
                respuesta = self.client.get("/api/dashboard/")
                self.assertEqual(respuesta.data["satisfaccion"]["total"], 1)
                self.assertEqual(self.client.get(
                    "/api/dashboard/", {"departamento": self.b.pk}
                ).status_code, 403)

    def test_cp97_jwt_real(self):
        self.perfil.rol = "DIRECCION"
        self.perfil.password = make_password("PruebaSeguridad2026!")
        self.perfil.save()
        respuesta = self.client.post("/api/token/", {
            "correo": self.perfil.email,
            "password": "PruebaSeguridad2026!"
        }, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + respuesta.data["access"]
        )
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 200)
        self.assertEqual(self.client.get(
            f"/api/solicitudes/{self.otra.pk}/"
        ).status_code, 404)

    def test_cor02_establecimiento_inexistente(self):
        nombre = "Establecimiento No Autorizado E4"
        respuesta = self.client.post("/api/solicitudes-publicas/", {
            "establecimiento": nombre,
            "nombre": "Ciudadano Prueba",
            "rut": "11111111-1",
            "tipo_solicitud": "Consulta",
            "descripcion": "Prueba de validacion",
            "correo": "ciudadano@example.com",
            "telefono": "+56912345678"
        }, format="json")
        self.assertFalse(Departamento.objects.filter(nombre_depto=nombre).exists())
        self.assertEqual(respuesta.status_code, 400)

    def test_cor03_folio_inexistente(self):
        respuesta = self.client.get(
            "/api/solicitudes-publicas/estado/OIRS-INEXISTENTE/"
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_cor04_nombres_duplicados(self):
        Usuario.objects.create(
            rut="22222222-2",
            nombre=self.perfil.nombre,
            email="duplicado@example.com",
            rol="DIRECCION",
            id_departamento=self.b
        )
        self.client.raise_request_exception = False
        respuesta = self.client.post("/api/token/", {
            "correo": self.perfil.nombre,
            "password": "ClaveIncorrecta2026!"
        }, format="json")
        self.assertIn(respuesta.status_code, (400, 401))


    def test_cor01_detalle_administrador(self):
        self.activar("ADMINISTRADOR")
        EstadoSolicitud.objects.create(id_solicitud=self.solicitud, nombre_estado="Ingresado")
        filas = self.client.get("/api/dashboard/").data["oirs"]["requerimientos"]
        fila = next(r for r in filas if r["id_solicitud"] == self.solicitud.pk)
        self.assertEqual(fila["historial"][0]["nombre_estado"], "Ingresado")
        self.assertIn("fecha_ingreso", fila)
        self.assertNotIn("correo", fila)
        self.assertNotIn("descripcion", fila)
