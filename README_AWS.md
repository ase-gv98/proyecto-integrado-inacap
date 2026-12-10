# Configuración de infraestructura AWS y base de datos PostgreSQL

## 1. Descripción general

Este documento describe la configuración, integración y verificación
de la infraestructura tecnológica utilizada en el Sistema Omnicanal
de Gestión de Solicitudes Ciudadanas (OIRS) y Portal Web Institucional
del Departamento de Salud Municipal de Padre Las Casas.

La documentación se centra en la configuración del acceso mediante
Bastion Host, el alojamiento de la base de datos en Amazon RDS,
la integración con el backend Django y las pruebas de integridad
realizadas sobre PostgreSQL.

El despliegue se realizó utilizando AWS Academy Learner Lab,
en el contexto académico de Proyecto Integrado de INACAP.

**Responsable de la configuración y documentación:**
Constanza Gajardo S.

---

## 2. Tecnologías utilizadas

| Tecnología | Propósito |
|---|---|
| Amazon Web Services (AWS) | Infraestructura en la nube |
| Amazon EC2 | Alojamiento de servidores |
| Amazon VPC | Configuración de red |
| Bastion Host | Acceso administrativo mediante SSH |
| Amazon RDS | Alojamiento de la base de datos |
| PostgreSQL 18.3 | Motor de base de datos |
| Ubuntu | Sistema operativo de los servidores |
| Python | Lenguaje de programación del backend |
| Django | Framework de desarrollo backend |
| Django REST Framework | Servicios API REST |
| Gunicorn | Servidor de aplicaciones WSGI |
| Nginx | Servidor web y proxy inverso |
| Git y GitHub | Control de versiones |

---

## 3. Arquitectura de la infraestructura

La infraestructura implementada contempla los siguientes componentes:

| Recurso | Función |
|---|---|
| PI-BASTION-HOST | Punto de acceso administrativo mediante SSH |
| BACKEND_PI | Servidor de aplicaciones Django |
| FRONTENDPI | Servidor del portal institucional |
| pi-oirs-postgresql | Instancia Amazon RDS |
| oirs_db | Base de datos del sistema OIRS |

### 3.1. Flujo de acceso administrativo

```mermaid
flowchart TD
    A[Computador del administrador]
    B[Bastion Host - EC2]
    C[Backend Django - EC2]
    D[(PostgreSQL - Amazon RDS)]

    A -->|SSH - Puerto 22| B
    B -->|SSH - Puerto 22| C
    C -->|PostgreSQL - Puerto 5432| D
```

El acceso administrativo se realiza desde el computador local
hacia el Bastion Host, utilizando una clave privada SSH.

Posteriormente, el bastión permite establecer una conexión
con el servidor backend mediante su dirección IP privada.

Desde el backend se establece la conexión con PostgreSQL,
utilizando la configuración de base de datos de Django.

### 3.2. Flujo de comunicación de la aplicación

```mermaid
flowchart LR
    A[Usuario]
    B[Frontend React]
    C[API Django REST Framework]
    D[(Amazon RDS PostgreSQL)]

    A --> B
    B -->|Peticiones HTTP| C
    C -->|Django ORM| D
```

El frontend no establece conexiones directas con PostgreSQL.
Las operaciones de almacenamiento y recuperación de información
se realizan mediante los servicios proporcionados por el backend.

---

## 4. Configuración de red

### 4.1. Virtual Private Cloud (VPC)

La configuración de red considera la comunicación entre
las instancias EC2 y la base de datos Amazon RDS.

Para la configuración de RDS se contemplaron dos subredes
privadas ubicadas en diferentes zonas de disponibilidad.

El Bastion Host dispone de acceso público para permitir
las conexiones administrativas mediante SSH.

La arquitectura objetivo considera mantener los servicios
internos aislados del acceso directo desde Internet.

En la versión académica evaluada, el servidor backend
todavía dispone de una dirección IP pública. Por lo tanto,
el aislamiento completo del backend en una subred privada
se mantiene como una mejora pendiente.

### 4.2. Grupos de seguridad

Las reglas recomendadas para la comunicación entre
los componentes son las siguientes:

| Recurso | Protocolo | Puerto | Origen recomendado |
|---|---|---|---|
| Bastion Host | SSH | 22 | IP autorizada del administrador |
| Backend EC2 | SSH | 22 | Grupo de seguridad del bastión |
| Backend EC2 | HTTP | 80 | Clientes autorizados de la API |
| Frontend EC2 | HTTP | 80 | Usuarios del portal |
| Amazon RDS | PostgreSQL | 5432 | Grupo de seguridad del backend |

Estas reglas representan la configuración de acceso objetivo.
En el entorno académico pueden existir reglas temporales
utilizadas durante las actividades de configuración y prueba.

Para una implementación institucional definitiva, se deberán
revisar y restringir los accesos conforme al principio
de mínimo privilegio.

---

## 5. Configuración del Bastion Host

### 5.1. Creación de la instancia

Desde la consola de AWS:

1. Ingresar al servicio Amazon EC2.
2. Seleccionar la opción de lanzamiento de instancias.
3. Asignar un nombre identificable al Bastion Host.
4. Seleccionar una imagen de Ubuntu.
5. Seleccionar un tipo de instancia compatible con Learner Lab.
6. Asociar un par de claves SSH.
7. Configurar la red y el grupo de seguridad.
8. Permitir el acceso SSH desde una dirección IP autorizada.
9. Lanzar la instancia.
10. Verificar su estado y comprobaciones de funcionamiento.

La instancia utilizada en el proyecto se identifica como:

```text
PI-BASTION-HOST
```

### 5.2. Conexión directa al bastión

Desde PowerShell, utilizando una clave privada autorizada:

```powershell
ssh -i "C:\AWS-Claves\clave.pem" ubuntu@IP_PUBLICA_BASTION
```

Los valores de ejemplo deben reemplazarse por la ruta real
de la clave privada y la dirección IP pública vigente
de la instancia.

### 5.3. Conexión al backend mediante el bastión

Para acceder al backend desde el computador local,
se utilizó SSH con la opción ProxyCommand.

```powershell
ssh -i "C:\AWS-Claves\clave.pem" -o "ProxyCommand=ssh -i C:\AWS-Claves\clave.pem -W %h:%p ubuntu@IP_PUBLICA_BASTION" ubuntu@IP_PRIVADA_BACKEND
```

Este comando permite establecer una conexión SSH hacia
el backend utilizando el Bastion Host como intermediario.

El procedimiento supone que la clave indicada está autorizada
en ambas instancias. Si se utilizan claves diferentes,
se deberán especificar sus respectivas rutas.

La conexión mediante este procedimiento fue verificada
correctamente durante la implementación del proyecto.

---

## 6. Configuración de Amazon RDS

### 6.1. Creación de la instancia PostgreSQL

Desde la consola de AWS:

1. Ingresar al servicio Amazon RDS.
2. Seleccionar la opción de creación de una base de datos.
3. Seleccionar el método de creación estándar.
4. Seleccionar PostgreSQL como motor.
5. Configurar el identificador de la instancia.
6. Definir las credenciales administrativas.
7. Seleccionar una clase de instancia compatible con el laboratorio.
8. Configurar la capacidad de almacenamiento.
9. Seleccionar la VPC correspondiente.
10. Configurar el grupo de subredes de la base de datos.
11. Asociar el grupo de seguridad correspondiente.
12. Configurar el acceso privado.
13. Crear la instancia y esperar que se encuentre disponible.

### 6.2. Configuración utilizada

| Parámetro | Valor |
|---|---|
| Servicio | Amazon RDS |
| Motor | PostgreSQL |
| Versión verificada | 18.3 |
| Identificador | pi-oirs-postgresql |
| Base de datos | oirs_db |
| Puerto | 5432 |
| Cliente de conexión | Django / psql |

Las credenciales, el endpoint real y las direcciones IP
no se incluyen en este documento por razones de seguridad.

### 6.3. Grupo de subredes

Para configurar el grupo de subredes de RDS:

1. Seleccionar la VPC correspondiente.
2. Incorporar al menos dos subredes ubicadas en diferentes
   zonas de disponibilidad.
3. Asociar el grupo de subredes a la instancia PostgreSQL.
4. Verificar la comunicación entre el backend y RDS.

La existencia de subredes en diferentes zonas de disponibilidad
no implica por sí sola que la instancia tenga habilitado
un despliegue Multi-AZ.

### 6.4. Conexión manual a PostgreSQL

Desde el servidor backend, es posible comprobar la conexión
utilizando el cliente PostgreSQL:

```bash
psql -h ENDPOINT_RDS -p 5432 -U USUARIO_DB -d oirs_db
```

La contraseña debe ingresarse cuando el cliente la solicite.

Si la base de datos todavía no existe, deberá crearse
previamente utilizando una cuenta con los permisos necesarios.

No se deben incluir contraseñas directamente en los comandos
ni almacenarlas en el historial de la terminal.

---

## 7. Configuración del backend Django

### 7.1. Acceso al directorio del proyecto

Una vez establecida la conexión SSH con el backend:

```bash
cd /home/ubuntu/proyecto-integrado-inacap
```

### 7.2. Entorno virtual

Para activar el entorno virtual existente:

```bash
source venv/bin/activate
```

En una instalación nueva, si todavía no existe:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 7.3. Instalación de dependencias

En caso de preparar una instalación nueva:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 7.4. Variables de entorno

La configuración de la base de datos se administra mediante
variables de entorno, evitando incorporar credenciales
directamente en el código fuente.

El proyecto dispone de un archivo `.env.example` como referencia.

Para una instalación nueva, se puede crear un archivo `.env`
a partir de dicha plantilla:

```bash
cp .env.example .env
```

No ejecutar este comando sobre una instalación existente
sin verificar previamente su configuración.

La configuración debe contemplar:

- Activación del motor PostgreSQL.
- Nombre de la base de datos.
- Usuario de conexión.
- Contraseña de conexión.
- Endpoint de Amazon RDS.
- Puerto PostgreSQL.
- Clave secreta de Django.
- Configuración de hosts permitidos.
- Dirección autorizada del frontend.
- Desactivación del modo DEBUG para el despliegue.

Ejemplo orientativo de variables:

```dotenv
# Django
SECRET_KEY=CLAVE_SECRETA
DEBUG=False
ALLOWED_HOSTS=HOST_BACKEND
FRONTEND_URL=http://HOST_FRONTEND

# PostgreSQL RDS
USE_POSTGRES=True
DB_NAME=oirs_db
DB_USER=USUARIO_DB
DB_PASSWORD=CONTRASENA_DB
DB_HOST=ENDPOINT_RDS
DB_PORT=5432
```

Los nombres y formatos de las variables deben contrastarse
con `.env.example` y `config/settings.py` antes de configurar
una instalación nueva.

El archivo `.env` real no debe incorporarse al repositorio.

### 7.5. Verificación de la configuración

```bash
python manage.py check
```

Para verificar el motor de base de datos seleccionado:

```bash
python manage.py shell -c "from django.db import connection; print(connection.vendor)"
```

El resultado esperado es:

```text
postgresql
```

---

## 8. Implementación de la base de datos

### 8.1. Aplicación de migraciones

La estructura de la base de datos se administra mediante
los modelos y migraciones de Django.

Para consultar el estado de las migraciones:

```bash
python manage.py showmigrations
```

Para aplicar las migraciones pendientes:

```bash
python manage.py migrate
```

Este procedimiento permite crear y actualizar las tablas
correspondientes a los modelos del sistema.

Las migraciones fueron aplicadas sobre PostgreSQL en Amazon RDS
durante la configuración del entorno desplegado.

### 8.2. Entidades principales

| Tabla | Descripción |
|---|---|
| oirs_departamento | Departamentos y establecimientos |
| oirs_usuario | Usuarios y perfiles del sistema OIRS |
| oirs_solicitud | Solicitudes ciudadanas |
| oirs_estadosolicitud | Estados asociados a las solicitudes |
| oirs_encuestasatisfaccion | Estructura de encuestas de satisfacción |

Adicionalmente, Django genera tablas auxiliares destinadas
a autenticación, permisos, sesiones, administración
y control de migraciones.

La estructura verificada contiene un total de 15 tablas:

- 5 tablas correspondientes al sistema OIRS.
- 10 tablas auxiliares de Django.

### 8.3. Relaciones principales

```mermaid
erDiagram
    DEPARTAMENTO ||--o{ USUARIO : agrupa
    DEPARTAMENTO ||--o{ SOLICITUD : recibe
    USUARIO o|--o{ SOLICITUD : gestiona
    SOLICITUD ||--o{ ESTADO_SOLICITUD : registra
    SOLICITUD ||--o| ENCUESTA_SATISFACCION : relaciona
```

El diagrama representa las relaciones principales
del modelo implementado.

La relación entre usuario y departamento es opcional
desde la perspectiva del usuario.

La existencia de la tabla de encuestas no implica que
el formulario público se encuentre integrado con ella.
Actualmente, la persistencia centralizada de las encuestas
permanece pendiente.

---

## 9. Verificación de la conexión y persistencia

### 9.1. Acceso a PostgreSQL mediante Django

Desde el backend:

```bash
cd /home/ubuntu/proyecto-integrado-inacap
source venv/bin/activate
python manage.py dbshell
```

Este comando utiliza la configuración de base de datos
definida en Django para iniciar el cliente PostgreSQL.

Durante la verificación se obtuvo una conexión exitosa
con PostgreSQL 18.3, utilizando TLS 1.3.

### 9.2. Listado de tablas

Dentro de PostgreSQL:

```sql
\dt
```

Resultado verificado:

```text
                 List of tables

auth_group
auth_group_permissions
auth_permission
auth_user
auth_user_groups
auth_user_user_permissions
django_admin_log
django_content_type
django_migrations
django_session
oirs_departamento
oirs_encuestasatisfaccion
oirs_estadosolicitud
oirs_solicitud
oirs_usuario

(15 rows)
```

### 9.3. Verificación de la estructura de una tabla

```sql
\d oirs_solicitud
```

Este comando permite consultar:

- Columnas y tipos de datos.
- Clave primaria.
- Claves foráneas.
- Restricciones de unicidad.
- Restricciones CHECK.
- Índices asociados.

### 9.4. Verificación de solicitudes almacenadas

```sql
SELECT id_solicitud, folio
FROM oirs_solicitud
ORDER BY id_solicitud;
```

Durante las verificaciones se identificaron cinco solicitudes
de prueba almacenadas de manera persistente.

| ID | Folio |
|---|---|
| 2 | OIRS-2026-0001 |
| 3 | OIRS-2026-0002 |
| 4 | OIRS-2026-0003 |
| 5 | OIRS-2026-0004 |
| 6 | OIRS-2026-0005 |

Estos registros corresponden al entorno académico
evaluado el 28 de noviembre de 2026.

La cantidad de registros puede variar posteriormente.

---

## 10. Integridad y restricciones de la base de datos

La estructura implementada contempla mecanismos de integridad
destinados a proteger la consistencia de la información.

### 10.1. Restricciones implementadas

| Restricción | Propósito |
|---|---|
| PRIMARY KEY | Identificación única de los registros |
| FOREIGN KEY | Integridad referencial entre tablas |
| UNIQUE | Prevención de valores duplicados |
| NOT NULL | Obligatoriedad de determinados atributos |
| CHECK | Validación de condiciones de integridad |

### 10.2. Pruebas de integridad ejecutadas

Se realizaron cinco pruebas directamente sobre PostgreSQL,
utilizando transacciones controladas.

| ID | Prueba | Resultado |
|---|---|---|
| PI-01 | Intento de duplicar un folio | Aprobado |
| PI-02 | Intento de asignar NULL a un campo obligatorio | Aprobado |
| PI-03 | Intento de asignar un departamento inexistente | Aprobado |
| PI-04 | Intento de almacenar una descripción vacía | Aprobado |
| PI-05 | Intento de establecer un plazo anterior al ingreso | Aprobado |

Resultado: 5 de 5 pruebas aprobadas.

Las operaciones inválidas fueron rechazadas por PostgreSQL
y se comprobó la conservación de los valores originales.

### 10.3. Ejemplo de prueba controlada

El siguiente ejemplo permite comprobar la restricción
que impide almacenar una descripción vacía.

Debe ejecutarse exclusivamente sobre datos de prueba,
verificando previamente que el identificador seleccionado exista.

```sql
BEGIN;

UPDATE oirs_solicitud
SET descripcion = ''
WHERE id_solicitud = 3;

ROLLBACK;
```

Resultado esperado:

```text
ERROR: new row violates check constraint
"solicitud_descripcion_no_vacia"
```

La instrucción ROLLBACK permite finalizar la transacción
sin conservar las modificaciones realizadas durante la prueba.

### 10.4. Índices verificados

En la tabla `oirs_solicitud` se identificaron cinco índices
B-tree asociados a los siguientes atributos:

| Atributo | Función |
|---|---|
| id_solicitud | Identificación mediante clave primaria |
| folio | Restricción de unicidad |
| folio | Búsquedas mediante patrones de texto |
| id_departamento | Consultas por departamento |
| id_usuario | Consultas por usuario |

Estos índices respaldan operaciones frecuentes del sistema.

No se realizaron mediciones comparativas de rendimiento,
por lo que no se atribuyen mejoras cuantitativas
en los tiempos de respuesta.

---

## 11. Integración con el entorno desplegado

El backend Django se ejecuta mediante Gunicorn,
administrado como un servicio de systemd.

Nginx actúa como proxy inverso para recibir las solicitudes
y dirigirlas hacia la aplicación.

Para comprobar el estado de los servicios:

```bash
sudo systemctl status gunicorn-oirs
```

```bash
sudo systemctl status nginx
```

La comunicación entre el frontend y el backend requiere
que las direcciones configuradas correspondan a los recursos
actualmente disponibles en AWS.

Durante el despliegue se realizaron ajustes para restablecer
la comunicación entre ambos componentes, debido al cambio
de las direcciones IP públicas de las instancias.

Posteriormente, se verificó el acceso de los siguientes perfiles:

- Administrador OIRS.
- Funcionario OIRS Municipal.
- Funcionario OIRS de Establecimiento.

También se verificó el almacenamiento y recuperación
de solicitudes ciudadanas mediante PostgreSQL.

---

## 12. Cierre de conexiones

Para salir de PostgreSQL:

```sql
\q
```

Para desactivar el entorno virtual:

```bash
deactivate
```

Para cerrar la conexión SSH:

```bash
exit
```

Estos comandos finalizan la sesión administrativa
sin detener los servicios desplegados.

---

## 13. Consideraciones de seguridad

- No incorporar archivos `.pem` al repositorio.
- No publicar contraseñas ni claves secretas.
- No incorporar el archivo `.env` real al control de versiones.
- Restringir las conexiones SSH a usuarios autorizados.
- Limitar el acceso a PostgreSQL a los componentes necesarios.
- Utilizar datos ficticios durante las pruebas académicas.
- Mantener actualizadas las dependencias y los servidores.
- Revisar los permisos de los usuarios de la base de datos.
- Utilizar conexiones cifradas.
- Implementar HTTPS antes de una puesta en producción.

---

## 14. Limitaciones y mejoras pendientes

La infraestructura fue implementada en un entorno académico,
por lo que existen restricciones y oportunidades de mejora.

Entre ellas:

- Dependencia de direcciones IP públicas dinámicas.
- Aislamiento completo del backend en una subred privada.
- Revisión definitiva de los grupos de seguridad.
- Configuración de HTTPS y certificados digitales.
- Evaluación de rendimiento y escalabilidad.
- Verificación de procedimientos de respaldo y recuperación.
- Persistencia centralizada de las encuestas de satisfacción.
- Corrección de las operaciones de actualización y derivación
  de solicitudes.
- Validación integral de las funcionalidades pendientes.

Estas actividades corresponden a una siguiente etapa
y no se presentan como mejoras ya implementadas.

---

## 15. Resultado de la implementación

Durante la configuración y verificación de la infraestructura
se obtuvieron los siguientes resultados:

- Acceso exitoso al backend mediante Bastion Host.
- Conexión exitosa entre Django y Amazon RDS.
- Implementación de la estructura relacional en PostgreSQL.
- Aplicación de las migraciones de Django.
- Verificación de las 15 tablas de la base de datos.
- Comprobación de la persistencia de solicitudes ciudadanas.
- Ejecución satisfactoria de cinco pruebas de integridad.
- Verificación de la comunicación entre frontend y backend.
- Comprobación del acceso de tres perfiles de funcionarios.

Estos resultados proporcionan una base tecnológica funcional
para la continuidad del desarrollo del sistema OIRS
y su futura adecuación a un entorno institucional.

---

## 16. Referencias técnicas

- [Documentación de Amazon EC2](https://docs.aws.amazon.com/ec2/)
- [Documentación de Amazon RDS](https://docs.aws.amazon.com/rds/)
- [Documentación de Amazon VPC](https://docs.aws.amazon.com/vpc/)
- [Documentación de PostgreSQL](https://www.postgresql.org/docs/)
- [Documentación de Django](https://docs.djangoproject.com/)
- [Documentación de Django REST Framework](https://www.django-rest-framework.org/)
- [Documentación de Gunicorn](https://docs.gunicorn.org/)
- [Documentación de Nginx](https://nginx.org/en/docs/)

---

**Proyecto Integrado - INACAP**

**Responsable de la documentación:** Constanza Gajardo S.

**Fecha de verificación:** 28 de noviembre de 2026.
### Dashboard Comunicaciones
Configurar `VITE_WP_ADMIN_URL` en frontend/.env.local (desarrollo) o .env.production (AWS), por ejemplo `http://52.20.213.230/cms/wp-admin/` (IP histórica, actualizar). Configurar `WP_BASE_URL` en el entorno del proceso Django, por ejemplo `http://52.20.213.230/cms`. Para métricas privadas configurar HTTPS y `WP_API_USER` / `WP_API_PASSWORD` (contraseña de aplicación de WordPress, nunca en Vite ni Git). Reiniciar Django y recompilar Vite tras cambios. La API usa `?rest_route=/wp/v2/posts`. El total corresponde a los tres estados mostrados, no a páginas ni papelera. Sin conexión no se muestran cifras inventadas.
