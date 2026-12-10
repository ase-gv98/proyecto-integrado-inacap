from django.urls import path
from .views import EstablecimientosEncuesta, RegistrarEncuesta
urlpatterns = [path('', RegistrarEncuesta.as_view()), path('establecimientos/', EstablecimientosEncuesta.as_view())]
