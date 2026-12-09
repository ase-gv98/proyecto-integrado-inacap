from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator
import django.db.models.deletion

CAMPOS = ('trato_recibido', 'tiempo_espera', 'claridad_informacion', 'satisfaccion_general')

class Migration(migrations.Migration):
    dependencies = [('oirs', '0005_gestion_estados_departamentos')]
    operations = [migrations.CreateModel(
        name='EncuestaAtencion',
        fields=[('id_encuesta', models.AutoField(primary_key=True, serialize=False)),
                ('id_departamento', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='encuestas_atencion', to='oirs.departamento')),
                *[(campo, models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])) for campo in CAMPOS],
                ('comentarios', models.TextField(blank=True, max_length=1000)),
                ('fecha_registro', models.DateTimeField(auto_now_add=True))],
        options={'constraints': [models.CheckConstraint(condition=models.Q(**{f'{campo}__gte': 1, f'{campo}__lte': 5}), name=f'atencion_{campo}_1_5') for campo in CAMPOS]},
    )]
