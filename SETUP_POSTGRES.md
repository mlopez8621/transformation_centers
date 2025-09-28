# Configuración de PostgreSQL

## Pasos para configurar PostgreSQL

### 1. Crear la base de datos
```sql
-- Conectarse a PostgreSQL como superusuario
psql -U postgres

-- Crear la base de datos
CREATE DATABASE transformation_centers;

-- Crear un usuario específico (opcional)
CREATE USER transformation_user WITH PASSWORD 'tu_password';
GRANT ALL PRIVILEGES ON DATABASE transformation_centers TO transformation_user;

-- Salir de psql
\q
```

### 2. Configurar las variables de entorno

Edita el archivo `env.local` y actualiza las siguientes variables:

```env
# Database Configuration - PostgreSQL
DB_NAME=transformation_centers
DB_USER=postgres  # o transformation_user si creaste un usuario específico
DB_PASSWORD=tu_password_aqui
DB_HOST=localhost
DB_PORT=5432
```

### 3. Ejecutar el setup

```bash
# Activar entorno virtual
venv\Scripts\activate

# Ejecutar setup de base de datos
python setup_database.py
```

### 4. Verificar la configuración

```bash
# Ejecutar el servidor de desarrollo
python manage.py runserver
```

## Alternativa: Usar SQLite para desarrollo

Si prefieres usar SQLite para desarrollo rápido, simplemente comenta las líneas de PostgreSQL en `env.local`:

```env
# Database Configuration - SQLite (desarrollo)
# DB_NAME=transformation_centers
# DB_USER=postgres
# DB_PASSWORD=tu_password_aqui
# DB_HOST=localhost
# DB_PORT=5432
```

Y Django usará SQLite por defecto.

## Solución de problemas

### Error de conexión a PostgreSQL
- Verifica que PostgreSQL esté ejecutándose
- Confirma que el usuario y contraseña sean correctos
- Verifica que la base de datos exista

### Error de permisos
- Asegúrate de que el usuario tenga permisos en la base de datos
- Ejecuta: `GRANT ALL PRIVILEGES ON DATABASE transformation_centers TO tu_usuario;`

### Error de autenticación
- Verifica el archivo `pg_hba.conf` en PostgreSQL
- Asegúrate de que el método de autenticación sea correcto

