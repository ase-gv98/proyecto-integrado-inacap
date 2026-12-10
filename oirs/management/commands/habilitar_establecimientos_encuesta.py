from django.core.management.base import BaseCommand
from oirs.models import Departamento
from oirs.encuestas.catalogo import ESTABLECIMIENTOS

class Command(BaseCommand):
    help = 'Agrega establecimientos del formulario existente sin renombrar ni eliminar departamentos.'
    def handle(self, *args, **options):
        for nombre in ESTABLECIMIENTOS:
            _, creado = Departamento.objects.get_or_create(nombre_depto=nombre)
            self.stdout.write(f'{nombre}: {"creado" if creado else "existente"}')
