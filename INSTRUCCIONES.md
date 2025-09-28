# Instrucciones de Configuración

## Paso 1: Crear la base de datos en PostgreSQL

### Opción A: Usando psql (recomendado)
```bash
# Conectarse a PostgreSQL
psql -U postgres

# Crear la base de datos
CREATE DATABASE transformation_centers;

# Salir de psql
\q
```

### Opción B: Usando el archivo SQL
```bash
# Ejecutar el script SQL
psql -U postgres -f create_database.sql
```

## Paso 2: Configurar las variables de entorno

El archivo `env.local` ya está configurado con:
- Usuario: postgres
- Contraseña: Adm1nCortos
- Base de datos: transformation_centers

## Paso 3: Activar el entorno virtual

```bash
# En Windows
venv\Scripts\activate

# En Linux/Mac
source venv/bin/activate
```

## Paso 4: Instalar dependencias

```bash
pip install -r requirements-dev.txt
```

## Paso 5: Configurar Django

```bash
# Crear migraciones
python manage.py makemigrations

# Aplicar migraciones
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser

# Crear datos de ejemplo
python manage.py create_sample_data
```

## Paso 6: Ejecutar el servidor

```bash
python manage.py runserver
```

## Acceso al sistema

- **Admin Django**: http://localhost:8000/admin
- **API REST**: http://localhost:8000/api/
- **Frontend**: http://localhost:3000 (después de configurar Next.js)

## Solución de problemas

### Error de conexión a PostgreSQL
1. Verifica que PostgreSQL esté ejecutándose
2. Confirma que el usuario y contraseña sean correctos
3. Verifica que la base de datos exista

### Error de entorno virtual
1. Asegúrate de que el entorno virtual esté activado
2. Verifica que las dependencias estén instaladas
3. Recrea el entorno virtual si es necesario

### Error de migraciones
1. Verifica que la base de datos exista
2. Confirma que el usuario tenga permisos
3. Revisa la configuración en `env.local`
