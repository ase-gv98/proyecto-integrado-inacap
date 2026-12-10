from .dashboard.comunicaciones import ComunicacionesView
from .dashboard import administracion as adm
from .dashboard.views import DashboardView, GestionMunicipalView, RegistroPresencialView, GestionEstablecimientoView
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import (
    DepartamentoViewSet,
    EncuestaSatisfaccionViewSet,
    EstadoSolicitudViewSet,
    OIRSTokenView,
    PublicSolicitudViewSet,
    SolicitudViewSet,
)


router = DefaultRouter()
router.register(
    r"solicitudes-publicas",
    PublicSolicitudViewSet,
    basename="solicitud-publica",
)
router.register(
    r"solicitudes",
    SolicitudViewSet,
    basename="solicitud",
)
router.register(
    r"departamentos",
    DepartamentoViewSet,
    basename="departamento",
)
router.register(
    r"estados",
    EstadoSolicitudViewSet,
    basename="estado-solicitud",
)
router.register(
    r"encuestas",
    EncuestaSatisfaccionViewSet,
    basename="encuesta-satisfaccion",
)

urlpatterns = [
    path("dashboard/comunicaciones/", ComunicacionesView.as_view()),
    path("administracion/usuarios/", adm.UsuarioLista.as_view()),
    path("administracion/usuarios/<int:pk>/", adm.UsuarioDetalle.as_view()),
    path("administracion/establecimientos/", adm.DepartamentoLista.as_view()),
    path("administracion/establecimientos/<int:pk>/", adm.DepartamentoDetalle.as_view()),
    path("administracion/configuracion/", adm.ConfiguracionAdmin.as_view()),
    path("dashboard/establecimiento/registro/", RegistroPresencialView.as_view()),
    path("dashboard/establecimiento/gestionar/<int:pk>/", GestionEstablecimientoView.as_view()),
    path("dashboard/", DashboardView.as_view()),
    path("dashboard/municipal/gestionar/<int:pk>/", GestionMunicipalView.as_view()),
    path("encuestas-atencion/", include("oirs.encuestas.urls")),
    path("", include(router.urls)),
    path("token/", OIRSTokenView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]