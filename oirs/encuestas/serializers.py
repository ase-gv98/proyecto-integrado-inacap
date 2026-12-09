import re
from rest_framework import serializers
from oirs.models import EncuestaAtencion
from .catalogo import ESTABLECIMIENTOS

class EncuestaAtencionSerializer(serializers.ModelSerializer):
    class Meta:
        model = EncuestaAtencion
        fields = ('id_departamento', 'trato_recibido', 'tiempo_espera', 'claridad_informacion', 'satisfaccion_general', 'comentarios')

    def validate_id_departamento(self, value):
        if value.nombre_depto not in ESTABLECIMIENTOS:
            raise serializers.ValidationError('Seleccione un establecimiento habilitado.')
        return value

    def validate_comentarios(self, value):
        if re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:\+?56[\s.-]?)?9[\s.-]?\d{4}[\s.-]?\d{4}|\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b', value, re.I):
            raise serializers.ValidationError('Elimine datos personales de sus comentarios.')
        return value
