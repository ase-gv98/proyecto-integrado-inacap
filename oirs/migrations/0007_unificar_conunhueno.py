from django.db import migrations

def unificar(apps, schema_editor):
    Departamento = apps.get_model('oirs', 'Departamento')
    db = schema_editor.connection.alias
    qs = Departamento.objects.using(db)
    anterior = qs.filter(nombre_depto='CESFAM Conunhuenu').first()
    if not anterior:
        return
    destino = qs.filter(nombre_depto='CESFAM Conunhueno').first()
    if not destino:
        anterior.nombre_depto = 'CESFAM Conunhueno'
        anterior.save(using=db, update_fields=['nombre_depto'])
        return
    for nombre in ('Usuario', 'Solicitud', 'EncuestaAtencion'):
        apps.get_model('oirs', nombre).objects.using(db).filter(id_departamento_id=anterior.pk).update(id_departamento_id=destino.pk)
    anterior.delete(using=db)

class Migration(migrations.Migration):
    dependencies = [('oirs', '0006_encuesta_atencion')]
    operations = [migrations.RunPython(unificar)]
