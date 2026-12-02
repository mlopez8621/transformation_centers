# Manual de la plataforma — lidera tu ser

Manual de uso y de operación técnica de la plataforma de centros de coaching transformacional. Cubre lo construido en las fases 1 a 4: quién entra, qué ve cada perfil, cómo se hace cada tarea paso a paso, cómo correrla en local y cómo está organizada por dentro.

El documento de requerimientos original está en `REQUERIMIENTOS.md`. Este manual describe lo que la aplicación **ya hace**.

---

## Contenido

1. [Qué es la plataforma](#1-qué-es-la-plataforma)
2. [Correrla en local](#2-correrla-en-local)
3. [Usuarios de prueba](#3-usuarios-de-prueba)
4. [Perfiles y permisos](#4-perfiles-y-permisos)
5. [Ingreso y sesión](#5-ingreso-y-sesión)
6. [Administrador del sistema](#6-administrador-del-sistema)
7. [Configuración del centro](#7-configuración-del-centro)
8. [Programas, ediciones y directores](#8-programas-ediciones-y-directores)
9. [Personas, ángel y recorrido](#9-personas-ángel-y-recorrido)
10. [Inscripciones y pagos](#10-inscripciones-y-pagos)
11. [Prospectos y llamadas de invitación](#11-prospectos-y-llamadas-de-invitación)
12. [Llegada del día](#12-llegada-del-día)
13. [Alertas de deserción](#13-alertas-de-deserción)
14. [Grupos de staff y senior](#14-grupos-de-staff-y-senior)
15. [Mi grupo y notas del observador](#15-mi-grupo-y-notas-del-observador)
16. [Llamadas de seguimiento](#16-llamadas-de-seguimiento)
17. [Mensajes](#17-mensajes)
18. [Rueda de la vida, carta de logros y cometa](#18-rueda-de-la-vida-carta-de-logros-y-cometa)
19. [Piezas del Avanzado](#19-piezas-del-avanzado)
20. [Equipos y legados del Programa de Liderazgo](#20-equipos-y-legados-del-programa-de-liderazgo)
21. [La pantalla del estudiante](#21-la-pantalla-del-estudiante)
22. [Recorridos completos de prueba](#22-recorridos-completos-de-prueba)
23. [Referencia técnica](#23-referencia-técnica)
24. [Decisiones tomadas y temas abiertos](#24-decisiones-tomadas-y-temas-abiertos)
25. [Deuda técnica conocida](#25-deuda-técnica-conocida)
26. [Problemas frecuentes](#26-problemas-frecuentes)

---

## 1. Qué es la plataforma

**lidera tu ser** es un centro de coaching en Bogotá. La plataforma puede alojar varios centros; cada uno es independiente y sus datos no se mezclan con los de otro.

El centro ofrece tres procesos, en este orden:

1. **Taller Básico**
2. **Taller Avanzado**
3. **Programa de Liderazgo (PL)**: tres fines de semana de tres días cada uno.

### Palabras que usa la aplicación

| Palabra | Qué es |
| --- | --- |
| Programa | El contenido del proceso: Básico, Avanzado o PL. Tiene un **nivel**. |
| Edición, entrenamiento o curso | Una apertura concreta de un programa, con fechas y cupo. Ej.: Básico 5, PL 5. |
| Persona | La ficha única de alguien en el centro. Se conserva a lo largo de todo su camino. |
| Estudiante | Persona inscrita en una edición que puede entrar a la sala (pago completo o acuerdo). |
| Prospecto | Persona que no siguió al siguiente entrenamiento y se puede invitar. |
| Staff | Quien acompaña a un grupo de estudiantes del Básico o del Avanzado. |
| Senior | Quien acompaña a un grupo de estudiantes del Programa de Liderazgo. Es un rol aparte; una persona puede ser staff y senior. |
| Entrenador | Quien dirige la sala. Está en un directorio y **no entra** a la aplicación. Cada edición tiene su entrenador. |
| Director | Persona del área administrativa del centro asignada a una edición. Tiene usuario: hace el trabajo de oficina y gestiona los grupos y el seguimiento de las ediciones que dirige. No es el entrenador. |
| Ángel | Quien invitó al estudiante: nombre y celular. |
| Carta de logros | Las declaraciones del estudiante, una por aspecto de la rueda. |
| Cometa | El gráfico de los puntajes de la rueda de la vida. |
| Inspiración o enrolamiento | Lo recolectado en donaciones para un legado del PL. |

---

## 2. Correrla en local

### Requisitos

- Python 3.11 con el entorno virtual `venv` ya creado en `transformation_centers\venv`.
- Node.js con las dependencias del frontend instaladas (`frontend\node_modules`).
- Base de datos SQLite: archivo `transformation_centers\db.sqlite3`.

### Levantar el backend (Django) — puerto 8001

Desde PowerShell, **dentro de `transformation_centers`** (no en la carpeta `centros`):

```powershell
cd C:\Users\MichelLeonardoLopezA\Documents\centros\transformation_centers
.\venv\Scripts\python manage.py migrate
.\venv\Scripts\python manage.py runserver 8001
```

### Levantar el frontend (Next.js) — puerto 3000

En otra terminal:

```powershell
cd C:\Users\MichelLeonardoLopezA\Documents\centros\transformation_centers\frontend
npm run dev
```

El frontend sabe dónde está la API por `frontend\.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8001/api
NEXT_PUBLIC_BACKEND_URL=http://localhost:8001
API_URL=http://localhost:8001/api
```

### Direcciones

| Qué | Dirección |
| --- | --- |
| Aplicación | http://localhost:3000/login |
| API (raíz con la lista de endpoints) | http://localhost:8001/api/ |
| Admin de Django | http://localhost:8001/admin/ |

Si el puerto 3000 está ocupado, Next.js usa el siguiente libre (3001, 3002…) y lo muestra en la terminal.

### Apagar

`Ctrl + C` en cada terminal.

### El archivo `.env` local

El backend lee su configuración de `transformation_centers\.env` (no se sube al repositorio). En local debe tener al menos:

```
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
```

Sin `DEBUG=True`, la aplicación arranca en modo producción y exige `SECRET_KEY`.

### Instalar dependencias en un equipo nuevo

```powershell
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements-dev.txt
cd frontend
npm ci
```

### Publicar en internet

La guía completa para Railway está en [`DESPLIEGUE.md`](DESPLIEGUE.md).

---

## 3. Usuarios de prueba

Datos de la base **local**. Centro: `lidera-tu-ser`.

| Perfil | Correo | Clave |
| --- | --- | --- |
| Administrador del sistema (superadmin) | `admin@transformation.com` | La que se le ponga con `changepassword` |
| Administrador del centro | `MICHELINI19A@gmail.com` | La del dueño |
| Staff | `staff.prueba@lidera.com` (Laura Staff) | Clave de prueba local (no se guarda en el repositorio) |
| Oficina / Registro | `oficina.prueba@lidera.com` (Olga Oficina) | Clave de prueba local (no se guarda en el repositorio) |
| Estudiante | `julian.avendano@gmail.com` | La generada desde su ficha |

Julián está inscrito en **Básico 5** y tiene asignada a Laura Staff.

> Estos usuarios y claves son solo para la base local de pruebas. No usar estas claves en un ambiente real.

### Cambiar o recuperar una clave

El usuario se identifica por **correo**, escrito tal como está guardado:

```powershell
.\venv\Scripts\python manage.py changepassword admin@transformation.com
.\venv\Scripts\python manage.py changepassword MICHELINI19A@gmail.com
```

Pide la clave nueva dos veces (no se ve al escribir). Para un estudiante también se puede generar una clave nueva desde su ficha (ver [sección 9](#acceso-a-su-pantalla-clave-del-estudiante)); para oficina, director, staff y senior, desde *Equipo del centro* (ver [sección 7](#equipo-del-centro-equipo)).

---

## 4. Perfiles y permisos

Solo estos perfiles tienen usuario y clave. Un mismo usuario puede tener roles distintos en centros distintos (membresías).

| Perfil | Rol interno | Al entrar va a |
| --- | --- | --- |
| Administrador del sistema | superadmin | `/admin/dashboard` |
| Administrador del centro | `ADMIN_CENTRO` | `/center/{centro}/dashboard` |
| Oficina | `REGISTRO` | `/center/{centro}/dashboard` |
| Director | `DIRECTOR` | `/center/{centro}/dashboard` |
| Staff (Básico y Avanzado) | `STAFF` | `/center/{centro}/mi-grupo` |
| Senior (Programa de Liderazgo) | `SENIOR` | `/center/{centro}/mi-grupo` |
| Estudiante | `ESTUDIANTE` | `/estudiante/{centro}` |

El entrenador **no** tiene usuario: solo está en el directorio.

### Qué puede hacer cada uno

✔ = ve y modifica · 👁 = solo consulta · — = no entra

El senior tiene los mismos permisos que el staff (columna *Staff*); la diferencia es el nivel de las ediciones que acompaña.

En la columna *Director*, "sus ediciones" son las que el administrador le asignó en *Cursos*; en las demás solo consulta lo que consulta la oficina.

| Área | Admin centro | Oficina | Director | Staff | Estudiante |
| --- | --- | --- | --- | --- | --- |
| Configuración del centro | ✔ | — | — | — | — |
| Equipo del centro (oficina, director, staff, senior) | ✔ | — | — | — | — |
| Programas y ediciones (incluye asignar entrenador y director) | ✔ | 👁 | 👁 | 👁 | — |
| Directorio de entrenadores | ✔ | 👁 | 👁 | 👁 | — |
| Personas y ángel | ✔ | ✔ | ✔ | 👁 | — |
| Dar acceso a un estudiante | ✔ | ✔ | ✔ | — | — |
| Inscripciones y pagos | ✔ | ✔ | ✔ | 👁 | Solo los suyos |
| Prospectos y llamadas de invitación | ✔ | ✔ | ✔ | 👁 | — |
| Llegada del día (marcar) | ✔ | ✔ | ✔ | ✔ | — |
| Generar los días de una edición | ✔ | — | — | — | — |
| Alertas de deserción | ✔ | ✔ | ✔ | ✔ | — |
| Grupos de staff (asignar, repartir) | ✔ | 👁 | ✔ sus ediciones · 👁 las demás | 👁 | — |
| Mi grupo | Ve todos los grupos | — | — | Solo su grupo | — |
| Notas del observador | ✔ todas | — | ✔ sus ediciones | ✔ su grupo | — (nunca las ve) |
| Llamadas de seguimiento | ✔ todas | — | ✔ sus ediciones | ✔ su grupo | 👁 las suyas |
| Mensajes | 👁 todas · escribe donde participa | — | 👁 sus ediciones · escribe donde participa | ✔ su grupo | ✔ las suyas |
| Aspectos de la rueda | ✔ | 👁 | 👁 | 👁 | 👁 |
| Rueda de la vida de una persona | ✔ cualquiera | — | ✔ sus ediciones | ✔ su grupo | ✔ la suya |
| Piezas del Avanzado | ✔ | — | ✔ sus ediciones | ✔ su grupo | 👁 las suyas |
| Fundaciones, equipos y legados del PL | ✔ | 👁 | 👁 | 👁 | — |
| Recaudos de legados | ✔ | ✔ | ✔ | 👁 | — |

El superadmin puede entrar a cualquier centro con todos los permisos del administrador.

---

## 5. Ingreso y sesión

1. Entra en http://localhost:3000/login.
2. Escribe correo y clave. El correo no distingue mayúsculas.
3. La aplicación te lleva a la pantalla de tu perfil (tabla de la sección 4). Si tienes roles en varios centros, entra al primero que puedas gestionar.

**Sesión por inactividad:** la sesión se cierra sola tras **15 minutos sin uso**. Cada acción reinicia el contador. Al vencer, vuelve a pedir la clave.

**Salir:** botón *Salir* en la cabecera. Borra la sesión en el servidor.

**Cambiar la propia clave:** *Cambiar mi contraseña*, en la pantalla del estudiante, en el dashboard y en *Mi grupo*. Al cambiarla, se cierran sus otras sesiones abiertas y queda activa solo la actual. La clave nueva debe cumplir las reglas de seguridad de Django (largo mínimo, no ser demasiado común, no ser solo números, no parecerse al correo).

---

## 6. Administrador del sistema

Entra con `admin@transformation.com`.

### Panel de administración (`/admin/dashboard`)

- **Centros registrados:** lista de todos los centros, con acceso a cada uno.
- **Totales:** programas, ediciones e inscripciones de toda la plataforma.
- **Registrar centro:** crea un centro nuevo con su administrador. Solo el superadmin crea o borra centros.
- **Django Admin:** enlace al admin técnico.

### Admin de Django (http://localhost:8001/admin/)

Mismo correo y clave. Aquí están todas las tablas. Se usa sobre todo para:

- Revisar o corregir datos: membresías, pagos, asistencias, llamadas, conversaciones y mensajes, piezas del Avanzado, fundaciones, equipos, legados y recaudos.

Oficina, staff y senior ya no se crean aquí: el administrador del centro lo hace desde *Equipo del centro* ([sección 7](#equipo-del-centro-equipo)).

---

## 7. Configuración del centro

**Dashboard → Configuración** (solo administrador del centro).

Nombre, descripción, correo, teléfono, dirección y ciudad del centro.

El **dashboard** del centro muestra los conteos de programas, ediciones y estudiantes y las tarjetas de acceso a cada módulo: Programas, Cursos, Estudiantes, Personas, Prospectos, Llegada del día, Alertas de deserción, Grupos, Llamadas de seguimiento, Equipo del centro, Mensajes, Rueda de la vida, Equipos y legados, Entrenadores.

### Equipo del centro (`/equipo`)

**Dashboard → Equipo del centro** (solo administrador del centro). Aquí se crean los usuarios de **oficina**, **director**, **staff** y **senior**.

| Rol | Qué hace |
| --- | --- |
| Oficina | Personas, inscripciones, pagos, prospectos y llegada |
| Director | Lo mismo que oficina en todo el centro y, en las ediciones que dirige, asigna y reparte los grupos y ve notas, llamadas, mensajes, rueda y piezas |
| Staff | Acompaña grupos del **Básico** y del **Avanzado** |
| Senior | Acompaña grupos del **Programa de Liderazgo** |

Una persona puede tener varios roles, por ejemplo staff y senior.

**Agregar a alguien:**

1. *+ Agregar persona*: nombre, apellido, correo (con él entra), celular y uno o más roles.
2. *Crear y generar contraseña*. Aparece la contraseña temporal: **entrégasela en ese momento**, no se vuelve a mostrar.
3. La persona entra en `/login` y la cambia en *Cambiar mi contraseña* (en *Mi grupo* o en el dashboard).

Si el correo ya tiene cuenta (por ejemplo, un egresado que ahora es staff), solo se le suman los roles y sigue entrando con su contraseña de siempre. Si esa cuenta nunca tuvo contraseña, se le genera una.

**En la lista:**

- *Editar*: cambia nombre, celular y roles. El correo no se cambia.
- *Nueva contraseña*: genera otra y cierra sus sesiones abiertas.
- *Quitar roles*: le quita el acceso al centro. No se borra: sus notas, llamadas y grupos quedan en el historial, y aparece como *Sin acceso*. Para devolvérselo, *Editar* y marca el rol.

Por seguridad, si la cuenta también se usa en otro centro o es la del administrador, aquí solo se cambian sus roles: su contraseña y sus datos los cambia la persona.

---

## 8. Programas, ediciones y directores

### Programas (`/programs`)

Cada programa tiene nombre, descripción, tipo, duración, dificultad (1 a 5), prerrequisitos y **nivel**: Básico, Avanzado o Programa de Liderazgo. El nivel es lo que usa la aplicación para saber el camino de la persona y qué funciones aplican (piezas en el Avanzado, equipos en el PL).

### Ediciones o cursos (`/courses`)

1. *Nuevo curso*: elige el programa, nombre (ej. *Básico 5*), fecha de inicio, fecha de fin, cupo y **valor** en pesos.
2. La edición hereda el nivel del programa. El valor es lo que se cobra a cada inscrito y de ahí sale el saldo.

### Directorio de entrenadores (`/entrenadores`)

Nombre, teléfono, correo y notas de cada entrenador. Se crea, edita y desactiva. El entrenador no entra a la aplicación.

### Entrenador y director de cada edición

Cada edición tiene dos responsables distintos. Ambos los asigna el administrador en la tarjeta de cada curso.

- **Entrenador:** el selector *Entrenador* asigna uno del directorio. Se puede cambiar en cualquier momento, incluso con la edición en curso. El **historial** guarda quién fue entrenador y desde qué fecha; el dato anterior no se pierde.
- **Director:** el selector *Director* muestra a quienes tienen el rol de director en *Equipo del centro*. Hay uno por edición y una misma persona puede dirigir varias. Si el director pierde el rol, deja de gestionar la edición aunque siga asignado (aparece como *sin rol activo*).

---

## 9. Personas, ángel y recorrido

**Dashboard → Personas** (`/personas`). Es la ficha única de cada persona en el centro.

### Crear o editar una persona

Datos de contacto (nombre, correo, celular), documento, notas y su **ángel**: nombre y celular de quien la invitó. El ángel se pide con teléfono para poder contactarlo.

### Lo que muestra la ficha

- **Recorrido en el centro:** todas sus inscripciones en orden, y su etapa:
  - *Estudiante*: tiene una edición en curso y puede entrar (pago completo o acuerdo).
  - *Prospecto*: no siguió. Motivo: sin inscripción, no continuó la edición, no se inscribió en el siguiente nivel, o no tiene pago.
  - *Egresado*: terminó el Programa de Liderazgo.
- **Llamadas de invitación** que se le han hecho.
- **Rueda de la vida** (solo la ve el administrador desde aquí).
- **Notas del observador** de todas sus ediciones.
- **Acceso a su pantalla.**

### Acceso a su pantalla (clave del estudiante)

1. Abre la ficha de la persona.
2. En *Acceso a su pantalla*, pulsa el botón para dar acceso.
3. La aplicación:
   - crea o reutiliza su usuario con el correo de la ficha,
   - le da el rol **Estudiante** en el centro,
   - genera una **clave aleatoria** y cierra cualquier sesión que tuviera abierta.
4. La clave se muestra **una sola vez**: entrégasela en ese momento. Si se pierde, se repite el proceso y sale una clave nueva.

Por seguridad, no se puede dar acceso de estudiante a quien ya es superadmin, personal técnico o tiene otro rol en el centro (administrador, oficina, director, staff, senior).

---

## 10. Inscripciones y pagos

**Dashboard → Estudiantes** (`/students`).

### Inscribir

Nombre y correo del estudiante y la edición. La inscripción es **a una edición**, no al programa: inscribirse a Básico 5 no inscribe al Avanzado.

### Estados de pago

| Estado | Significa | ¿Entra a la sala? |
| --- | --- | --- |
| Pendiente | No hay pago ni acuerdo | No |
| Acuerdo de pago | Dio un abono y queda saldo | Sí |
| Pago completo | Pagó todo el valor | Sí |

### Registrar un pago

La aplicación **no cobra**: oficina anota el cobro que ya ocurrió.

1. En la inscripción, registra el abono: fecha y hora, medio (efectivo, transferencia, datáfono u otro), valor y nota opcional.
2. Queda guardado quién lo registró.
3. La inscripción muestra **valor, pagado y saldo**. Puede haber varios abonos. El valor de un abono no puede superar el saldo.
4. Cuando el saldo llega a cero, el estado pasa solo a **Pago completo**.

Una inscripción con pagos, notas o llamadas no se puede eliminar.

---

## 11. Prospectos y llamadas de invitación

**Dashboard → Prospectos** (`/prospectos`).

Lista las personas que quedaron en el camino, con su teléfono, el último entrenamiento en que estuvieron y el motivo. Filtros:

- por **nivel** del último entrenamiento,
- **sin llamar** todavía,
- búsqueda por nombre, correo o celular.

### Anotar una llamada de invitación

Desde el prospecto: fecha, resultado y edición a la que se le invita (botón *Invitar a …* con el siguiente nivel). Resultados posibles: *Interesado*, *Volver a llamar*, *No contesta*, *No le interesa*, *Número equivocado*. Así se sabe a quién ya se llamó.

Si el prospecto se inscribe y paga, vuelve a ser estudiante de esa edición automáticamente.

---

## 12. Llegada del día

**Dashboard → Llegada del día** (`/llegada`). Administrador, oficina y staff.

### Preparar los días de la edición

El **administrador** elige la edición y genera sus días (fechas del entrenamiento). Básico: 3 días. Avanzado: los días de esa edición. PL: los 3 días de cada uno de los 3 fines de semana.

### Marcar la llegada

Para cada día aparecen los **esperados**: quienes pueden entrar (pago completo o acuerdo) y siguen en la edición. Por persona hay dos momentos:

1. **Oficina** — llegó a la oficina.
2. **Sala** — entró a la sala. Se habilita solo después de *Oficina*.

Cada marca guarda la hora y quién la puso. Se puede desmarcar si fue un error.

El resumen del día muestra cuántos llegaron a oficina y cuántos están en sala. La sección **Faltan** lista, con nombre, quién puede entrar y no ha llegado ese día (no solo un conteo).

---

## 13. Alertas de deserción

**Dashboard → Alertas de deserción** (`/alertas`).

Personas que pueden entrar y faltaron a algún día ya cerrado de su edición. Tipos:

| Alerta | Significa |
| --- | --- |
| No volvió | Vino y faltó al último día cerrado. Típico del segundo día del Básico. |
| Nunca llegó | No vino a ningún día. |
| Intermitente | Faltó a un día y luego regresó. |

Cada alerta muestra días asistidos de días totales, los días que faltó, el último día que vino, su celular y el de su ángel para contactarla. Se filtra por edición. La ausencia no borra a la persona: si no se inscribe en otra edición, pasa a prospecto.

---

## 14. Grupos de staff y senior

**Dashboard → Grupos** (`/grupos`). Lo ajustan el administrador y el director de la edición; oficina, staff, senior y los demás directores lo consultan. Al director se le abre primero una edición que dirige.

Cada nivel tiene su acompañante: en las ediciones del **Básico** y del **Avanzado** aparecen solo los **staff**; en las del **Programa de Liderazgo**, solo los **senior**. La aplicación no deja asignar un staff a una edición del PL ni un senior a una del Básico o el Avanzado.

1. Elige la edición.
2. Ves una columna **Sin staff** (o **Sin senior**) y una por cada staff o senior activo, con sus estudiantes.
3. **Asignar:** selecciona estudiantes y elige el staff (o quítalo).
4. **Repartir:** elige varios staff y la aplicación reparte a los estudiantes sin staff de forma equilibrada. No mueve a quien ya tiene staff.

No aparecen los retirados ni los rechazados. Si un staff o senior deja de estar activo en el centro, sus estudiantes vuelven a *Sin staff* o *Sin senior*.

Los staff y senior se crean en *Equipo del centro* ([sección 7](#equipo-del-centro-equipo)).

---

## 15. Mi grupo y notas del observador

**Mi grupo** (`/mi-grupo`) es la pantalla de inicio del staff. El administrador también puede entrar y ve todos los grupos.

Por cada estudiante muestra: nombre, estado de pago, días que faltó de los cerrados, cuántas notas y faltas tiene, su celular (con enlace para llamar) y el de su ángel. Si el staff tiene varias ediciones, se elige cuál ver.

Botones por estudiante:

- **Notas** — notas del observador.
- **Rueda** — su rueda de la vida (si tiene ficha de persona).
- **Piezas** — solo si la edición es del Avanzado.

En la cabecera: accesos a *Mensajes*, *Llamadas*, *Llegada* y, si tiene estudiantes del PL, *Legados*.

### Notas del observador

1. Abre *Notas* del estudiante.
2. Elige el tipo: **Observación** o **Falta**.
3. Escribe qué observaste y guarda.

Cada nota queda con fecha, hora y autor, y no se borra al cambiar de día. Solo el autor o el administrador pueden eliminarla. El staff solo anota a estudiantes de su grupo. **El estudiante nunca ve las notas.**

---

## 16. Llamadas de seguimiento

**Llamadas** (`/llamadas`). Staff, director y administrador.

Entre un entrenamiento y el siguiente se hacen unas **dos llamadas por semana**. **La llamada la hace el estudiante**; el staff la espera a esa hora.

### Calendario semanal

Muestra la semana con las llamadas de cada día: hora, estudiante, celular y estado. Se navega semana a semana. El staff ve las de su grupo; el director, las de sus ediciones; el administrador, todas. Director y administrador pueden filtrar por staff y agendar a cualquier estudiante de las ediciones que gestionan.

### Agendar

En *Agendar*, elige el estudiante y una de dos formas:

- **Dos por semana** (serie): días de la semana (por defecto lunes y jueves), hora, desde (por defecto mañana) y hasta. Si no se indica *hasta*, la aplicación la calcula: el día antes del **siguiente encuentro** (el próximo día de la misma edición, o el inicio de la siguiente edición del nivel siguiente). Si no hay encuentro agendado, 4 semanas. Máximo 30 llamadas por serie; no duplica llamadas que ya existan a la misma hora.
- **Una llamada**: fecha y hora.

Las llamadas deben quedar en el futuro.

### Estados

| Estado | Qué hacer |
| --- | --- |
| Programada | Esperarla. Se puede cambiar la hora o eliminar. |
| Realizada | Marcarla cuando ocurrió. Se puede dejar una nota. |
| No realizada | Marcarla si no llamó. Se puede **reprogramar** una vez: crea una llamada nueva enlazada a la anterior. |

Solo se eliminan llamadas programadas, por quien las creó o el administrador. El estudiante ve sus próximas llamadas en su pantalla.

---

## 17. Mensajes

Reemplaza el WhatsApp del grupo. Staff, director y administrador en `/center/{centro}/mensajes`; el estudiante en `/estudiante/{centro}/mensajes`.

### Tipos de conversación

- **Directa:** el staff con cada estudiante de su grupo.
- **Grupo:** el staff con todo su grupo de una edición.

Las conversaciones se crean solas según la asignación de grupos.

### Uso

1. Elige la conversación en la lista (muestra el último mensaje y cuántos sin leer).
2. Escribe y envía. Máximo 4000 caracteres.
3. Los mensajes nuevos aparecen solos cada **8 segundos**. Al abrir la conversación se marcan como leídos.

Solo escriben los participantes. El administrador puede **leer todas** las conversaciones del centro (opción *Revisar todas las del centro*), y el director las de sus ediciones (opción *Revisar las de las ediciones que dirijo*, marcada por defecto si no acompaña un grupo). Ninguno de los dos escribe salvo donde participa.

---

## 18. Rueda de la vida, carta de logros y cometa

### Aspectos (`/aspectos`, solo administrador)

El centro arranca con **8 aspectos** que se pueden renombrar, reordenar, agregar, desactivar y eliminar. Un aspecto que ya tiene declaraciones o puntajes no se elimina: se desactiva y deja de pedirse en las puntuaciones nuevas.

### Carta de logros

Una **declaración por aspecto**. La escribe el estudiante desde su pantalla, o el staff y el administrador por él. Dejar el texto vacío borra esa declaración.

### Puntajes y cometa

- Cada evaluación pide un puntaje de **0 a 10** para **todos** los aspectos activos.
- Se guarda con su fecha. **No se pisa la anterior**: se pueden comparar evaluaciones en el tiempo.
- La **cometa** es un gráfico radial: un eje por aspecto; el puntaje marca qué tan lejos llega. Amplia = aspecto fuerte; corta = flojo.

Dónde está: el estudiante en `/estudiante/{centro}/rueda`; el staff en *Mi grupo → Rueda*; el administrador en la ficha de la persona.

---

## 19. Piezas del Avanzado

Cuatro piezas propias del Avanzado, por cada inscripción de esa edición:

- Contrato empoderante
- Estiramiento
- Canción de cuna
- Canción del estiramiento

### Completarlas

1. *Mi grupo* → elige la edición del Avanzado → **Piezas** del estudiante.
2. Escribe las piezas y pulsa *Guardar piezas*.
3. Se pueden **corregir** durante todo el taller; cada guardado actualiza las mismas piezas. Muestra la fecha y el autor de la última edición.

Las escribe el staff de su grupo o el administrador. Solo aplican a ediciones del **Avanzado** y a inscripciones activas. El estudiante las ve en su pantalla (*Tus piezas del Avanzado*), sin poder editarlas.

---

## 20. Equipos y legados del Programa de Liderazgo

**Dashboard → Equipos y legados** (`/legados`). El staff entra desde *Mi grupo → Legados* si tiene estudiantes del PL.

Arriba se elige la **edición del PL** (ej. PL 5).

### Fundaciones

Las que reciben los legados. Nombre (único en el centro), a qué se dedica, contacto y celular. Se pueden **desactivar**: una fundación inactiva no recibe legados nuevos. Una fundación con legados no se elimina. Cada una muestra el total recaudado para ella.

Ejemplo: *Joronimo soy muy feliz*, para dar un momento alegre a niños con diagnóstico de cáncer.

### Equipos

1. Escribe el nombre (ej. *lidera larum pl 5*). No se repite dentro de la edición.
2. Marca los **integrantes**: estudiantes activos de esa edición. Una persona está como máximo en **un equipo por edición**; los que ya están en otro aparecen deshabilitados.
3. *Crear equipo*. Con *Editar* se cambian nombre e integrantes.

Solo existen en ediciones del PL. Un equipo con legados no se elimina.

### Legados

Un equipo puede hacer **varios** legados. Para cada uno: equipo, nombre del legado, fundación y descripción. Un legado con recaudos no se elimina.

### Recaudos (inspiración o enrolamiento)

1. En el legado, pulsa **Recaudos**.
2. Registra valor en pesos, fecha (por defecto hoy; no puede ser futura) y nota opcional.
3. Queda guardado quién lo registró.

Los totales se suman solos en el **legado**, el **equipo** y la **fundación**.

Quién hace qué: el administrador crea fundaciones, equipos y legados; administrador y oficina registran recaudos; el staff consulta.

---

## 21. La pantalla del estudiante

`/estudiante/{centro}`, pensada para el **celular**. Para verla así en el computador: F12 y luego `Ctrl + Shift + M`.

Muestra:

- **Próximas llamadas** con su staff: fecha, hora y botón **Llamar** con el celular del staff. También las llamadas recientes y su estado.
- **Mensajes**, con contador de no leídos.
- **Rueda de la vida**: carta de logros, nueva evaluación y cometa.
- **Tus entrenamientos**: edición, nivel, fecha, estado de pago y cuánto le falta (solo lo suyo), su staff y, en el Avanzado, sus piezas.
- **Cambiar clave**.
- Si está en otros centros, acceso a ellos.

No ve pagos de otras personas, ni notas del staff, ni datos de otros centros.

---

## 22. Recorridos completos de prueba

Conviene usar una ventana normal y otra de incógnito para tener dos perfiles a la vez.

### A. Del Básico a la sala

1. **Admin centro:** crea el programa *Básico* (nivel Básico) y la edición *Básico 6*. Asigna su entrenador y su director.
2. **Oficina:** crea la persona con su ángel. Inscríbela en Básico 6. Registra un abono parcial → queda *Acuerdo de pago*.
3. **Admin centro:** en *Llegada del día*, genera los días de la edición.
4. **Oficina:** el primer día marca *Oficina* y luego *Sala*.
5. Al día siguiente no la marques → aparece en *Faltan* y, al cerrar el día, en *Alertas de deserción* como *No volvió*.

### B. Seguimiento del staff

1. **Admin centro:** en *Grupos de staff*, asigna a Julián a Laura Staff (ya está asignado en la base local).
2. **Staff** (`staff.prueba@lidera.com`): en *Mi grupo* abre *Notas* de Julián y deja una observación.
3. En *Llamadas*, agenda *Dos por semana*.
4. En *Mensajes*, escríbele a Julián.
5. **Estudiante** (Julián, en incógnito): ve las llamadas en su pantalla y el mensaje en unos 8 segundos. Respóndele.
6. **Staff:** marca una llamada como *No realizada* y reprográmala.

### C. Rueda de la vida

1. **Admin centro:** en *Ajustar aspectos*, revisa los 8 aspectos.
2. **Estudiante:** en *Rueda de la vida*, escribe su carta de logros y una evaluación → ve la cometa.
3. Haz una segunda evaluación con otros puntajes y compara.
4. **Staff:** *Mi grupo → Rueda* de Julián: ve lo mismo.

### D. Avanzado

1. **Admin centro:** crea el programa *Avanzado* (nivel Avanzado), la edición *Avanzado 5*, inscribe a una persona con pago y asígnale staff.
2. **Staff:** *Mi grupo* → edición Avanzado 5 → **Piezas** → completa y guarda. Corrige una y vuelve a guardar.
3. **Estudiante:** ve *Tus piezas del Avanzado* en su pantalla.

### E. Programa de Liderazgo

1. **Admin centro:** crea el programa *Programa de Liderazgo* (nivel PL), la edición *PL 5* e inscribe a varias personas.
2. En *Equipos y legados*: crea la fundación, el equipo *lidera larum pl 5* con integrantes, y un legado para esa fundación.
3. **Oficina:** registra dos recaudos con fechas distintas → los totales suben en legado, equipo y fundación.

---

## 23. Referencia técnica

### Stack

| Parte | Tecnología |
| --- | --- |
| Backend | Django 4.2 + Django REST Framework |
| Base de datos local | SQLite (`db.sqlite3`) |
| Frontend | Next.js 14 (React, TypeScript, Tailwind), carpeta `frontend/` |
| Zona horaria | `America/Bogota` (siempre UTC−5), idioma `es-co` |
| Autenticación | Token propio (`Authorization: Token …`) con vencimiento por inactividad |

### Cómo funciona el aislamiento por centro

Cada petición a datos del centro lleva el encabezado `X-Centro: {slug}`. El backend comprueba que el usuario tenga una membresía en ese centro con un rol permitido:

- sin el encabezado → 400,
- sin membresía en ese centro → 404 (no revela que existe),
- con un rol que no permite la acción → 403.

Toda consulta se filtra por centro y todo registro nuevo se guarda en el centro del encabezado. Las referencias a objetos de otro centro se rechazan.

### Carpetas principales

| Carpeta / archivo | Contenido |
| --- | --- |
| `centers/models.py` | Modelos del centro |
| `centers/serializers.py` | Validaciones y formato de la API |
| `centers/camino.py` | Etapa de la persona (estudiante, prospecto, egresado) |
| `centers/asistencia.py` | Planilla del día y alertas de deserción |
| `centers/grupos.py` | Grupos de staff y reparto |
| `centers/seguimiento.py` | Siguiente encuentro y series de llamadas |
| `centers/estudiante.py` | Acceso y pantalla del estudiante |
| `centers/rueda.py` | Rueda de la vida |
| `centers/chat.py` | Conversaciones y mensajes |
| `api/centro.py` | `CentroViewSet`: base de permisos por centro |
| `api/simple_views.py` | Endpoints |
| `api/simple_urls.py` | Rutas de la API |
| `api/auth_views.py` | Login, logout, sesión, cambio de clave |
| `tenants/` | Centros y membresías |
| `users/` | Usuario y token de sesión |
| `frontend/app/` | Pantallas |
| `frontend/lib/api.ts` | Cliente de la API y tipos |
| `frontend/lib/auth.ts` | Sesión, roles y destino inicial |
| `frontend/lib/formato.ts` | Fechas, horas y pesos en hora de Bogotá |
| `frontend/components/` | Notas, rueda, cometa, chat, piezas |

### Endpoints de la API (`/api/…`)

| Ruta | Para qué |
| --- | --- |
| `auth/login/`, `auth/logout/`, `auth/me/`, `auth/cambiar-clave/` | Sesión |
| `register/center/`, `check-slug/` | Registro de centros |
| `tenants/` | Centros |
| `programs/`, `courses/` | Programas y ediciones. `courses/{id}/grupos/`, `asignar-staff/`, `repartir-staff/`, `entrenador/` (POST asigna, DELETE quita) y `entrenadores/` (historial). El director se cambia con PATCH `courses/{id}/` y el campo `director` |
| `entrenadores/` | Directorio de entrenadores |
| `personas/` | Personas y ángel. `personas/{id}/acceso/` da acceso de estudiante |
| `enrollments/` | Inscripciones |
| `pagos/` | Abonos |
| `prospectos/` | Prospectos (filtros `nivel`, `sin_llamar`, `q`) |
| `llamadas-invitacion/` | Llamadas a prospectos |
| `dias/` | Días de la edición, planilla y marcas de llegada |
| `alertas-desercion/` | Alertas |
| `mi-grupo/` | Estudiantes del staff (`?course=`) |
| `notas/` | Notas del observador (`?persona=`, `?inscripcion=`) |
| `llamadas-seguimiento/` | Llamadas. Acciones `programar/` y `{id}/reprogramar/`. Filtros `desde`, `hasta`, `estado`, `staff`, `inscripcion`, `course` |
| `estudiante/` | Pantalla del estudiante |
| `aspectos-rueda/` | Aspectos de la rueda |
| `rueda/` | Rueda de una persona (`?persona=`). Acciones `carta/` y `evaluaciones/` |
| `conversaciones/` | Conversaciones (`?todas=1`). `{id}/mensajes/` (GET con `?despues=`, POST) |
| `piezas-avanzado/` | Piezas del Avanzado (`?inscripcion=`) |
| `fundaciones/` | Fundaciones (`?activa=1`) |
| `equipos-pl/` | Equipos del PL (`?course=`) |
| `legados/` | Legados (`?equipo=`, `?course=`, `?fundacion=`) |
| `recaudos-legado/` | Recaudos (`?legado=`) |
| `miembros/` | Equipo del centro: oficina, director, staff y senior. `{id}/clave/` genera una contraseña nueva |

La raíz http://localhost:8001/api/ devuelve esta lista.

### Migraciones

| App | Migración | Qué agrega |
| --- | --- | --- |
| centers | 0001–0002 | Programas, ediciones, inscripciones, ligados al centro |
| centers | 0003 | Nivel del programa |
| centers | 0004 | Directorio de entrenadores y su asignación a ediciones |
| centers | 0005 | Personas y ángel |
| centers | 0006 | Pagos |
| centers | 0007 | Llamadas de invitación |
| centers | 0008 | Días de la edición y asistencia |
| centers | 0009 | Staff de la inscripción y notas del observador |
| centers | 0010 | Llamadas de seguimiento |
| centers | 0011 | Rueda de la vida |
| centers | 0012 | Mensajes |
| centers | 0013 | Piezas del Avanzado |
| centers | 0014 | Fundaciones, equipos, legados y recaudos |
| centers | 0015 | El antiguo "director" de la edición pasa a llamarse entrenador (conserva el historial) y se agrega el director de la edición |
| tenants | 0001–0005 | Centros, membresías, país |
| tenants | 0006 | Rol senior |
| tenants | 0007 | Rol director |
| users | 0001–0002 | Usuario, token de sesión |

Aplicar en cualquier ambiente nuevo: `.\venv\Scripts\python manage.py migrate`.

**Respaldos locales:** antes de cada migración se copió la base como `db.sqlite3.antes-*.bak` (ignorados por git). Para volver a uno: detén el servidor y copia el `.bak` sobre `db.sqlite3`.

### Pruebas automáticas

```powershell
.\venv\Scripts\python manage.py test --noinput
```

- `--noinput` es obligatorio: sin él, la prueba se queda esperando una confirmación para borrar la base de pruebas.
- Son **334 pruebas** y tardan unos 8–9 minutos (más si el frontend está compilando al mismo tiempo).
- Un solo archivo: `.\venv\Scripts\python manage.py test centers.test_legados --noinput`.

Revisión de tipos del frontend:

```powershell
cd frontend
npx tsc --noEmit
Remove-Item tsconfig.tsbuildinfo
```

### Ramas por fase

Todas están integradas en `main`.

| Fase | Ramas |
| --- | --- |
| 1 | `feature/fase1-autenticacion-token`, `feature/fase1-membresias-roles`, `feature/fase1-aislamiento-centro`, `feature/fase1-nivel-programa-zona-horaria` |
| 2 | `feature/fase2-directorio-entrenadores`, `feature/fase2-personas-angeles`, `feature/fase2-inscripciones-pagos`, `feature/fase2-crm-prospectos` |
| 3 | `fase3-dias-checkin`, `feature/fase3-alerta-desercion`, `feature/fase3-grupos-staff-notas`, `fase3-calendario-llamadas` |
| 4 | `feature/fase4-vista-estudiante-mobile`, `feature/fase4-rueda-vida-cometa`, `feature/fase4-chat`, `feature/fase4-piezas-avanzado`, `feature/fase4-equipos-legados-pl` |
| Despliegue | `chore/despliegue-railway` |
| Mejoras | `feature/gestion-equipo-staff-senior` |

Flujo: rama de trabajo → `develop` → `stage` → `main`.

### SonarQube

Proyecto `transformation_centers`. El frontend está excluido del análisis.

---

## 24. Decisiones tomadas y temas abiertos

El §15 de `REQUERIMIENTOS.md` dejó temas sin cerrar. Se resolvieron así, de forma que se pueda cambiar después:

| Tema abierto | Decisión |
| --- | --- |
| Lista de aspectos de la rueda | Configurable por centro. Arranca con 8 aspectos editables. |
| Mensajes: staff–estudiante, grupo, o ambos | Ambos: conversación directa y chat de grupo por staff y edición. |
| Celular del staff que ve el estudiante | El de su ficha de persona; si no tiene, el teléfono de su usuario. |
| Quién marca la llegada | Administrador, oficina y staff. |
| Ángel: uno para toda la vida o uno por taller | Uno por persona, en su ficha. |
| Fecha comprometida del saldo en el acuerdo de pago | No se guarda todavía. |
| Datos del entrenador además de nombre y teléfono | Nombre, teléfono, correo, notas y si está activo. |

Conviene confirmarlos con el centro.

---

## 25. Deuda técnica conocida

- **Listados paginados de 20 en 20.** Algunas pantallas solo leen la primera página; por ejemplo, *Equipos y legados* solo ve las ediciones PL entre los primeros 20 cursos.
- **`api/views.py`** es código antiguo que ya no se usa; se puede retirar.
- **Mensajes por consulta periódica** (cada 8 s), no en tiempo real.
- **Base SQLite** para local; producción usa PostgreSQL (ver `DESPLIEGUE.md`).
- **Registro público de centros:** `/register` deja crear centros sin iniciar sesión. Conviene restringirlo antes de abrir la plataforma al público.

---

## 26. Problemas frecuentes

| Problema | Causa y solución |
| --- | --- |
| `'.\venv\Scripts\python' no se reconoce` | Estás en `centros`. Entra a `centros\transformation_centers`. |
| `changepassword`: *user does not exist* | El usuario se busca por correo, tal como está guardado. Ej.: `MICHELINI19A@gmail.com`. |
| El frontend no carga datos | El backend no está corriendo en el puerto 8001, o `frontend\.env.local` apunta a otro puerto. |
| *La sesión expiró por inactividad* | Pasaron 15 minutos sin uso. Vuelve a entrar. |
| *Indica el centro en el encabezado X-Centro* | Se llamó a la API sin el encabezado del centro. |
| Error 404 *Centro no encontrado* | El usuario no tiene membresía en ese centro. |
| Error 403 *Tu rol no permite esta acción* | El rol del usuario no tiene ese permiso (ver sección 4). |
| *No se puede eliminar porque tiene registros asociados* | Tiene pagos, notas, llamadas, legados o recaudos. Desactiva en lugar de borrar, o elimina primero lo asociado. |
| Las pruebas se quedan quietas | Falta `--noinput`. |
| `git status` marca un archivo modificado y `git diff` sale vacío | Solo cambió el fin de línea (LF/CRLF). Se descarta con `git restore <archivo>`. |
| El puerto 3000 está ocupado | Next.js usa el siguiente libre y lo muestra en la terminal. |
| `No module named 'whitenoise'` al arrancar el backend | Falta instalar las dependencias: `.\venv\Scripts\python -m pip install -r requirements-dev.txt`. |
| `Define SECRET_KEY: es obligatoria con DEBUG=False` en local | Falta `DEBUG=True` en el `.env` local. |
| Problemas en Railway | Ver la sección *Problemas frecuentes* de `DESPLIEGUE.md`. |
