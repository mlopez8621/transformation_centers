# Despliegue en Railway

Guía paso a paso para publicar la plataforma en [Railway](https://railway.com) con tres servicios dentro de un mismo proyecto:

| Servicio | Qué es | Carpeta del repositorio |
| --- | --- | --- |
| **Postgres** | Base de datos PostgreSQL administrada por Railway | — |
| **backend** | Django + gunicorn (API y admin de Django) | `/` (raíz del repositorio) |
| **frontend** | Next.js compilado | `/frontend` |

La base arranca **vacía**: en el primer arranque se crean solo el superadmin y el centro `lidera-tu-ser` con su administrador, a partir de variables de entorno.

---

## Contenido

1. [Lo que ya trae el repositorio](#1-lo-que-ya-trae-el-repositorio)
2. [Antes de empezar](#2-antes-de-empezar)
3. [Paso 1 — Crear el proyecto y la base de datos](#3-paso-1--crear-el-proyecto-y-la-base-de-datos)
4. [Paso 2 — Servicio backend](#4-paso-2--servicio-backend)
5. [Paso 3 — Servicio frontend](#5-paso-3--servicio-frontend)
6. [Paso 4 — Conectar frontend y backend](#6-paso-4--conectar-frontend-y-backend)
7. [Paso 5 — Comprobar que todo funciona](#7-paso-5--comprobar-que-todo-funciona)
8. [Referencia de variables](#8-referencia-de-variables)
9. [Despliegues siguientes](#9-despliegues-siguientes)
10. [Dominio propio](#10-dominio-propio)
11. [Operación](#11-operación)
12. [Problemas frecuentes](#12-problemas-frecuentes)

---

## 1. Lo que ya trae el repositorio

| Archivo | Para qué |
| --- | --- |
| `Dockerfile` | Imagen del backend. Instala dependencias, recoge los estáticos y, al arrancar, corre `migrate`, `preparar_produccion` y gunicorn en el puerto `PORT` que da Railway. |
| `.dockerignore` | Deja fuera de la imagen el `venv`, la base local, el `.env` y el frontend. |
| `railway.json` | Configuración del backend: construir con el `Dockerfile`, chequeo de salud en `/api/`, reinicio si falla. No vuelve a desplegar el backend si solo cambia el frontend. |
| `frontend/Dockerfile` | Imagen del frontend en dos etapas: compila con `npm run build` (recibe `NEXT_PUBLIC_API_URL`) y arranca con `next start` en el puerto `PORT`. |
| `frontend/.dockerignore` | Deja fuera `node_modules`, `.next` y los `.env`. |
| `frontend/railway.json` | Configuración del frontend: chequeo de salud en `/login`. |
| `tenants/management/commands/preparar_produccion.py` | Crea el superadmin y el primer centro si no existen. Nunca cambia lo que ya existe, ni las claves. |
| `transformation_centers/settings.py` | Lee toda la configuración de variables de entorno, con valores seguros por defecto. |

### Cómo se comporta `settings.py`

- `DEBUG` es `False` si no se define. En local, el `.env` lo pone en `True`.
- Con `DEBUG=False`, `SECRET_KEY` es **obligatoria**: sin ella el servidor no arranca.
- `DATABASE_URL` por defecto es SQLite local. En Railway se usa la de PostgreSQL.
- `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` agregan solos el dominio de Railway (`RAILWAY_PUBLIC_DOMAIN`) y el host del chequeo de salud.
- CORS solo acepta los orígenes de `CORS_ALLOWED_ORIGINS`. En local (`DEBUG=True`) acepta cualquiera.
- Los estáticos (el admin de Django) los sirve WhiteNoise. Los archivos subidos (logos) se guardan en `MEDIA_ROOT`, que en Railway es un volumen.
- Con `DEBUG=False`: cookies seguras, encabezado de HTTPS del proxy de Railway y errores en los logs.

---

## 2. Antes de empezar

1. **Cuenta en Railway** con un plan que permita varios servicios y volúmenes (revisa los planes vigentes en railway.com/pricing).
2. **Railway conectado a GitHub** con acceso al repositorio `mlopez8621/Transformation_centers`.
3. **La rama `chore/despliegue-railway` integrada en `main`.** Railway despliega desde `main`.
4. **Una `SECRET_KEY` nueva.** Genérala en tu máquina:

   ```powershell
   cd C:\Users\MichelLeonardoLopezA\Documents\centros\transformation_centers
   .\venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

5. **Claves de producción** para el superadmin y el administrador del centro. Deben cumplir las reglas de Django: al menos 8 caracteres, no ser comunes, no ser solo números y no parecerse al correo. Si no las cumplen, el arranque falla con un mensaje claro y no crea nada.

---

## 3. Paso 1 — Crear el proyecto y la base de datos

1. En Railway: **New Project** → **Deploy PostgreSQL** (o **Empty Project** y luego **+ Create** → **Database** → **PostgreSQL**).
2. Railway crea el servicio **Postgres** con sus variables (`DATABASE_URL`, `PGHOST`, etc.). No hay que tocar nada.

---

## 4. Paso 2 — Servicio backend

### 4.1 Crear el servicio

1. **+ Create** → **GitHub Repo** → elige `Transformation_centers`.
2. En el servicio nuevo, **Settings**:
   - **Service name:** `backend`. El nombre importa: las variables del frontend lo usan.
   - **Source → Root Directory:** déjalo vacío o `/`.
   - **Source → Branch:** `main`.
   - **Config-as-code → Railway Config File:** `/railway.json` (Railway suele detectarlo solo).
   - **Deploy → Replicas:** `1`. Las migraciones corren al arrancar; con varias réplicas se pisarían.

### 4.2 Volumen para archivos subidos

1. Sobre el servicio `backend`: clic derecho → **Attach Volume** (o **+ Create** → **Volume** y elegir `backend`).
2. **Mount path:** `/app/media`.

### 4.3 Variables

En `backend` → **Variables** → **Raw Editor**, pega y completa:

```
DEBUG=False
SECRET_KEY=<la clave que generaste>
DATABASE_URL=${{Postgres.DATABASE_URL}}
MEDIA_ROOT=/app/media
CORS_ALLOWED_ORIGINS=https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}

SUPERADMIN_EMAIL=<correo del administrador del sistema>
SUPERADMIN_PASSWORD=<clave del administrador del sistema>
SUPERADMIN_NOMBRE=Administrador

CENTRO_SLUG=lidera-tu-ser
CENTRO_NOMBRE=lidera tu ser
CENTRO_CIUDAD=Bogotá
CENTRO_ADMIN_EMAIL=<correo del dueño del centro>
CENTRO_ADMIN_PASSWORD=<clave del dueño del centro>
CENTRO_ADMIN_NOMBRE=<nombre del dueño>
```

- `${{Postgres.DATABASE_URL}}` es una **referencia**: Railway la reemplaza por la URL real de la base. Si tu servicio de base se llama distinto, cambia `Postgres` por su nombre.
- `${{frontend.RAILWAY_PUBLIC_DOMAIN}}` se llenará cuando el frontend tenga dominio (paso 3). Mientras tanto puede quedar así.
- Opcionales del centro: `CENTRO_DESCRIPCION`, `CENTRO_EMAIL` (por defecto el del dueño), `CENTRO_TELEFONO`, `CENTRO_DIRECCION`. Se editan después desde *Configuración* del centro.

### 4.4 Dominio público

**Settings → Networking → Generate Domain.** Railway da algo como `backend-production-xxxx.up.railway.app`. Si pregunta el puerto, usa el que muestran los logs de gunicorn (`Listening at: http://0.0.0.0:<puerto>`), normalmente `8080`.

### 4.5 Desplegar

**Deploy** (o el despliegue arranca solo al guardar variables). En **Deployments → View logs** deberías ver:

```
Operations to perform: ... Applying centers.0014_equipos_legados_pl... OK
Superadmin <correo>: creado.
Centro lidera-tu-ser: creado, con <correo> como administrador.
[INFO] Listening at: http://0.0.0.0:8080
```

El despliegue queda **Active** cuando `/api/` responde 200.

---

## 5. Paso 3 — Servicio frontend

1. **+ Create** → **GitHub Repo** → el mismo `Transformation_centers`.
2. **Settings**:
   - **Service name:** `frontend`.
   - **Source → Root Directory:** `/frontend`.
   - **Source → Branch:** `main`.
   - **Config-as-code → Railway Config File:** `/frontend/railway.json`. La ruta se escribe desde la raíz del repositorio, no desde la carpeta del servicio.
   - **Source → Watch Paths:** `/frontend/**`, para que solo se redespliegue cuando cambia el frontend.
3. **Variables:**

   ```
   NEXT_PUBLIC_API_URL=https://${{backend.RAILWAY_PUBLIC_DOMAIN}}/api
   NEXT_PUBLIC_BACKEND_URL=https://${{backend.RAILWAY_PUBLIC_DOMAIN}}
   ```

   Estas variables se graban **al compilar**. Si cambian (por ejemplo, al poner un dominio propio al backend), hay que **volver a desplegar** el frontend.

4. **Settings → Networking → Generate Domain.** Si pregunta el puerto, usa el que muestran los logs (`- Local: http://0.0.0.0:<puerto>`), normalmente `8080`.

---

## 6. Paso 4 — Conectar frontend y backend

Ahora que el frontend tiene dominio, el backend debe aceptarlo:

1. Abre `backend` → **Variables**. `CORS_ALLOWED_ORIGINS` ya apunta a `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}`; comprueba que en la vista previa salga el dominio real.
2. **Redeploy** del backend para que tome el valor.

Si más adelante hay varios orígenes, se separan con coma: `https://app.liderataser.com,https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}`.

---

## 7. Paso 5 — Comprobar que todo funciona

| Comprobación | Resultado esperado |
| --- | --- |
| `https://<backend>/api/` | JSON con la lista de endpoints |
| `https://<backend>/admin/` | Admin de Django **con estilos** |
| Entrar al admin con `SUPERADMIN_EMAIL` | Ver las tablas |
| `https://<frontend>/login` con `SUPERADMIN_EMAIL` | Panel de administración con el centro `lidera-tu-ser` |
| `https://<frontend>/login` con `CENTRO_ADMIN_EMAIL` | Dashboard del centro |
| Crear un programa desde el dashboard | Se guarda sin errores de CORS (F12 → Consola limpia) |

Luego, desde el admin de Django, crea los usuarios de staff y oficina y sus membresías (ver `MANUAL.md`, sección 6).

---

## 8. Referencia de variables

### Backend

| Variable | Obligatoria | Ejemplo / valor | Qué hace |
| --- | --- | --- | --- |
| `DEBUG` | Sí | `False` | Modo producción |
| `SECRET_KEY` | Sí | 50+ caracteres aleatorios | Firma sesiones y tokens. No la compartas ni la cambies sin motivo: invalida las sesiones |
| `DATABASE_URL` | Sí | `${{Postgres.DATABASE_URL}}` | Conexión a PostgreSQL |
| `CORS_ALLOWED_ORIGINS` | Sí | `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}` | Desde dónde puede llamar el navegador a la API |
| `MEDIA_ROOT` | Sí | `/app/media` | Carpeta del volumen para logos |
| `SUPERADMIN_EMAIL` | Primer arranque | `admin@...` | Correo del administrador del sistema |
| `SUPERADMIN_PASSWORD` | Primer arranque | — | Su clave inicial |
| `SUPERADMIN_NOMBRE` | No | `Administrador` | Nombre visible |
| `CENTRO_SLUG` | No | `lidera-tu-ser` | Si se define, crea el centro |
| `CENTRO_NOMBRE` | No | `lidera tu ser` | Nombre del centro |
| `CENTRO_ADMIN_EMAIL` | Con `CENTRO_SLUG` | — | Dueño del centro |
| `CENTRO_ADMIN_PASSWORD` | Con `CENTRO_SLUG` | — | Su clave inicial |
| `CENTRO_ADMIN_NOMBRE` | No | — | Nombre y apellido del dueño |
| `CENTRO_DESCRIPCION`, `CENTRO_EMAIL`, `CENTRO_TELEFONO`, `CENTRO_DIRECCION`, `CENTRO_CIUDAD` | No | — | Datos del centro |
| `ALLOWED_HOSTS` | No | `api.midominio.com` | Hosts extra (el de Railway se agrega solo) |
| `CSRF_TRUSTED_ORIGINS` | No | `https://api.midominio.com` | Orígenes extra para el admin (el de Railway se agrega solo) |
| `SESSION_COOKIE_AGE` | No | `900` | Segundos de inactividad antes de cerrar sesión (15 min) |
| `LOGIN_THROTTLE_RATE` | No | `10/min` | Intentos de login permitidos |
| `WEB_CONCURRENCY` | No | `2` | Procesos de gunicorn |
| `LOG_LEVEL` | No | `INFO` | Nivel de los logs |

Railway define solas `PORT`, `RAILWAY_PUBLIC_DOMAIN` y `RAILWAY_ENVIRONMENT_NAME`.

Las variables `SUPERADMIN_*` y `CENTRO_*` solo actúan **cuando el usuario o el centro no existen**. Después del primer arranque se pueden borrar de Railway; cambiarlas no cambia las claves existentes.

### Frontend

| Variable | Valor |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `https://${{backend.RAILWAY_PUBLIC_DOMAIN}}/api` |
| `NEXT_PUBLIC_BACKEND_URL` | `https://${{backend.RAILWAY_PUBLIC_DOMAIN}}` (enlace al admin de Django) |

---

## 9. Despliegues siguientes

El flujo de siempre: rama → PR → `develop` → `stage` → `main`. Al llegar a `main`, Railway despliega solo:

- Cambios fuera de `frontend/` → se redespliega el **backend**. Las migraciones nuevas se aplican al arrancar.
- Cambios en `frontend/` → se redespliega el **frontend**.

**Volver atrás:** en el servicio → **Deployments** → el despliegue anterior → **Redeploy**. Ojo: no deshace migraciones ya aplicadas a la base.

---

## 10. Dominio propio

Por ejemplo `app.liderataser.com` para el frontend y `api.liderataser.com` para el backend:

1. En cada servicio: **Settings → Networking → Custom Domain**, y crea en tu proveedor de DNS el registro `CNAME` que indica Railway.
2. Backend → **Variables**:
   - `ALLOWED_HOSTS=api.liderataser.com`
   - `CSRF_TRUSTED_ORIGINS=https://api.liderataser.com`
   - `CORS_ALLOWED_ORIGINS=https://app.liderataser.com`
3. Frontend → **Variables**:
   - `NEXT_PUBLIC_API_URL=https://api.liderataser.com/api`
   - `NEXT_PUBLIC_BACKEND_URL=https://api.liderataser.com`
4. Redespliega los dos servicios.

---

## 11. Operación

### Logs

Cada servicio → **Deployments** → **View logs**. El backend muestra cada petición (gunicorn) y los errores de Django con su detalle.

### Correr un comando de Django en producción

Con la [CLI de Railway](https://docs.railway.com/guides/cli):

```powershell
npm i -g @railway/cli
railway login
railway link            # elige el proyecto y el servicio backend
railway ssh             # abre una terminal dentro del contenedor
python manage.py changepassword correo@ejemplo.com
python manage.py createsuperuser
```

### Respaldos de la base

- En el servicio **Postgres** → **Backups**, si tu plan lo incluye.
- O manual, desde tu máquina, con la URL pública de la base (Postgres → **Variables** → `DATABASE_PUBLIC_URL`):

  ```powershell
  pg_dump "<DATABASE_PUBLIC_URL>" -Fc -f respaldo-AAAA-MM-DD.dump
  ```

### Costos

Railway cobra por consumo de CPU, memoria, volumen y salida de datos. Con un centro y este volumen de uso el consumo es bajo; revisa el panel **Usage** el primer mes y define un límite de gasto en **Settings → Usage limits**.

### Seguridad, a tener en cuenta

- **Registro público de centros:** la página `/register` y el endpoint `/api/register/center/` permiten que **cualquiera** cree un centro nuevo. Si no se quiere eso en producción, hay que restringirlo (por ejemplo, solo al superadmin) antes de publicar.
- **HSTS:** no está activado. Cuando el dominio definitivo esté estable, se puede agregar `SECURE_HSTS_SECONDS`.
- No subas el `.env` al repositorio; las claves de producción viven solo en las variables de Railway.

---

## 12. Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| El backend no arranca: `Define SECRET_KEY` | Falta `SECRET_KEY` en las variables del backend. |
| `CommandError: La clave de … no es válida` | La clave de `SUPERADMIN_PASSWORD` o `CENTRO_ADMIN_PASSWORD` es débil. Cámbiala por una más fuerte y redespliega. |
| `Define CENTRO_ADMIN_EMAIL…` | Se definió `CENTRO_SLUG` sin el correo del dueño. Agrégalo o borra `CENTRO_SLUG`. |
| El despliegue se queda en *Healthcheck failed* | Mira los logs: casi siempre es un error de variables o de conexión a la base. Comprueba `DATABASE_URL=${{Postgres.DATABASE_URL}}`. |
| `DisallowedHost` en los logs | Entraste por un host no permitido (dominio propio). Agrégalo a `ALLOWED_HOSTS`. |
| El frontend carga pero no trae datos; en la consola dice *CORS* | `CORS_ALLOWED_ORIGINS` del backend no tiene el dominio exacto del frontend, con `https://` y sin `/` final. Corrige y redespliega el backend. |
| El frontend llama a `localhost:8000` | `NEXT_PUBLIC_API_URL` no existía al compilar. Defínela y redespliega el frontend. |
| El admin de Django se ve sin estilos | La imagen no corrió `collectstatic`. Revisa el log de construcción del backend. |
| *CSRF verification failed* al entrar al admin | Falta el dominio en `CSRF_TRUSTED_ORIGINS` (solo con dominio propio). |
| Los logos desaparecen tras un despliegue | El volumen no está montado en `/app/media` o falta `MEDIA_ROOT=/app/media`. |
| *La sesión expiró por inactividad* | Normal tras 15 minutos sin uso. Se ajusta con `SESSION_COOKIE_AGE`. |
