# Requerimientos — lidera tu ser

Documento de repaso. Ordena lo hablado hasta ahora y separa lo que la aplicación ya hace de lo que falta construir. No es el plan de ramas ni de desarrollo.

## 1. De qué se trata

**lidera tu ser** es un centro de coaching transformacional, en Bogotá. La plataforma puede alojar varios centros. Cada centro es independiente: sus personas, sus talleres y su seguimiento no se mezclan con los de otro centro.

Este centro ofrece tres procesos, en este orden:

1. Taller Básico.
2. Taller Avanzado.
3. Programa de Liderazgo.

Una persona puede hacer los tres. También puede quedarse en el camino y no inscribirse en el siguiente. Esa persona no se borra: queda como prospecto para invitarla más adelante.

### Palabras que usa el centro

| Palabra | Qué es | Ejemplo |
| --- | --- | --- |
| Programa | El contenido del proceso | Taller Básico, Taller Avanzado, Programa de Liderazgo |
| Entrenamiento o edición | Una apertura concreta de ese programa, con fechas y cupo | Básico 5, Avanzado 5, PL 5 |
| Estudiante | Quien se inscribió y pagó, o tiene un acuerdo de pago | La persona dentro de Básico 5 |
| Prospecto | Quien pudo seguir y no se inscribió en el siguiente entrenamiento | Alguien que terminó Básico y no entró a Avanzado |
| Staff | Quien acompaña a un grupo de estudiantes durante y después del entrenamiento | El mismo staff, llamado senior en Liderazgo |
| Entrenador | La persona que dirige la sala. Está en un directorio y no entra a la aplicación | Un coach del centro |
| Director del entrenamiento | El entrenador del directorio asignado a una edición | Director de Básico 5, Director de Avanzado 5, Director de PL 5 |
| Ángel | La persona que invitó al estudiante al taller | Nombre y celular |
| Carta de logros | Las declaraciones de la rueda de la vida | Una declaración por aspecto |
| Cometa | El gráfico de los puntajes de la rueda | Un eje por aspecto |
| Inspiración o enrolamiento | Lo recolectado en un legado del Programa de Liderazgo | Donación que se entrega a una fundación |

## 2. Lo que ya está desarrollado

Hoy la aplicación corre en esta máquina. El sitio está en `http://localhost:3001` y la API y el admin de Django en `http://127.0.0.1:8001`. La base es el archivo SQLite `db.sqlite3`, porque en esta máquina no hay PostgreSQL ni Docker en marcha. El centro **lidera tu ser** ya está registrado.

Esto sí se puede usar:

- Página de inicio, con acceso al centro, registro de un centro nuevo y acceso de administración.
- Registro de un centro: nombre, identificador, contacto, ciudad y administrador. Así se creó lidera tu ser.
- Configuración del centro: nombre, descripción, correo, teléfono, dirección y ciudad.
- Programas del centro: crear, editar y eliminar. Cada programa tiene nombre, descripción, tipo, duración en horas, dificultad del 1 al 5 y prerrequisitos.
- Ediciones: crear y eliminar. Cada edición tiene nombre, programa, fecha de inicio, fecha de fin y cupo. Básico 5 se crea aquí, colgando del programa Básico.
- Inscripción simple: nombre y correo del estudiante, ligados a una edición. Se puede quitar la inscripción.
- Panel del centro, con conteos de programas, ediciones y estudiantes, y los botones hacia esas pantallas.
- Acceso del administrador de la plataforma y el admin de Django.
- La ficha del centro ya guarda, aunque la pantalla casi no los usa, logo, colores, plan y estado.

Esto existe en el código, pero no cubre la operación del centro:

- El ingreso del centro pide un identificador y no valida una clave. Con el identificador se entra al panel.
- Los perfiles guardados en la base son otros: administrador, gestor, coordinador, instructor y estudiante. No son los de este documento.
- La API deja leer y escribir sin distinguir quién está entrando.
- No hay pagos, abonos, prospectos, llegada diaria, staff, mensajes, notas, llamadas, rueda de la vida, ángel, directorio de entrenadores, legados ni fundaciones.

## 3. Perfiles que entran a la aplicación

Solo estas personas tienen usuario y clave.

| Perfil | Quién es | Qué puede hacer |
| --- | --- | --- |
| Administrador del sistema | Quien opera la plataforma | Ver y administrar todos los centros |
| Administrador del centro | El dueño de ese centro | Ver solo su centro: programas, ediciones, pagos, directorio de entrenadores, staff, estudiantes y prospectos |
| Staff | Quien acompaña a un grupo | Ver sus estudiantes, anotar, escribirles y esperar sus llamadas. En Liderazgo se le dice senior, y el trabajo es el mismo |
| Estudiante | Quien está inscrito en una edición | Ver sus llamadas, su rueda de la vida y su carta de logros, desde el celular |

El dueño del centro no es el director del entrenamiento. Un centro puede tener un dueño y varios entrenadores.

## 4. Directorio de entrenadores

El entrenador no tiene acceso a la aplicación. No tiene clave ni pantalla.

El centro mantiene un directorio de entrenadores. De cada uno se guarda, como mínimo, el nombre y el teléfono, para poder asignarlo y cambiarlo.

Cada entrenamiento tiene un director, elegido de ese directorio:

- Director de Básico 5.
- Director de Avanzado 5.
- Director de PL 5.

La asignación se puede cambiar en cualquier momento, incluso si el entrenamiento ya empezó. El historial debe conservar quién fue director y desde qué fecha, para no perder el dato anterior.

## 5. La persona a lo largo del camino

La misma persona se conserva. No se crea alguien nuevo cada vez que cambia de estado.

El camino esperado es Básico, luego Avanzado, luego Programa de Liderazgo. En cada paso la inscripción es aparte y tiene su propio pago.

Si la persona no se inscribe en el siguiente entrenamiento, queda como **prospecto**. También queda como prospecto quien empezó un entrenamiento y no lo continuó, por ejemplo quien no volvió el segundo día del Básico y después no se inscribió en otra edición.

Del prospecto se guarda el teléfono, el último entrenamiento en el que estuvo y que no siguió. Sirve para llamarlo después e invitarlo al próximo taller. Una llamada de invitación se puede anotar con fecha y resultado, para saber a quién ya se llamó.

Si el prospecto se inscribe y paga, vuelve a ser estudiante de esa edición.

## 6. Inscripción y pago

La inscripción es a una edición, no al programa en general. Inscribirse a Básico 5 no inscribe a Avanzado ni a Liderazgo.

La inscripción queda en uno de estos estados:

- **Pago completo.** Pagó todo el valor. Puede pasar al registro de llegada.
- **Acuerdo de pago.** Dio un abono y queda un saldo. También puede pasar al registro de llegada.
- **Pendiente.** No hay pago ni acuerdo. No entra a la sala.

La aplicación no cobra. No hay pasarela de pagos. Oficina registra el cobro que ya ocurrió en el datáfono, en efectivo o por transferencia.

De cada pago se guarda:

- fecha y hora
- medio: efectivo, transferencia, datáfono u otro
- valor
- quién lo registró

Puede haber varios abonos hasta completar el valor. La inscripción muestra cuánto va pagado y cuánto falta. Cuando el saldo llega a cero, el estado pasa a pago completo.

## 7. Llegada de cada día

Quien tiene pago completo o acuerdo de pago pasa por el registro de oficina el día del entrenamiento.

Cada día del entrenamiento se anotan dos momentos:

1. Llegó a la oficina.
2. Entró a la sala.

En el Básico son tres días. En el Avanzado, los días de esa edición. En el Programa de Liderazgo, los tres días de cada uno de los tres fines de semana.

Si alguien no llega un día, queda registrado ese día y esa persona. En el Básico muchos no vuelven el segundo día: el registro de ese día debe mostrar quién faltó, no solo un conteo. Esa ausencia no borra a la persona. Si después no se inscribe en otro entrenamiento, pasa a prospecto.

## 8. Staff, grupos, notas y mensajes

El director del entrenamiento dirige la sala. El staff acompaña a las personas.

Cada staff tiene a su cargo una cantidad de estudiantes de esa edición. La asignación se puede ver y ajustar.

Hoy el contacto del grupo va por WhatsApp. La aplicación debe reemplazar ese uso con mensajes que se puedan leer y escribir desde el celular. Cada staff conversa con las personas de su grupo.

El staff escribe notas de cada estudiante. Cada nota tiene fecha y hora, el autor y el texto. Sirve como observador: cómo se comportó y si cometió una falta. La nota no se borra al cambiar de día.

## 9. Llamadas de seguimiento

No es una sola llamada al cerrar el taller.

Entre un entrenamiento y el siguiente, el seguimiento es de unas dos llamadas por semana. Empieza al terminar el Básico, sigue al terminar el Avanzado y también va entre los fines de semana del Programa de Liderazgo, hasta que empieza el siguiente encuentro.

Cada llamada se agenda en un calendario, con fecha, hora, estudiante y staff. La llamada la hace el estudiante. El staff la espera a esa hora.

De cada llamada queda el estado: programada, realizada o no realizada. Si no se realizó, se puede reprogramar.

## 10. Vista del estudiante

El estudiante entra a su propia pantalla, pensada para el celular.

Ahí ve:

- las llamadas que tiene pendientes con su staff
- su rueda de la vida y la cometa
- su carta de logros

No ve los pagos de otras personas, ni las notas internas del staff, ni los datos de otros centros.

## 11. Rueda de la vida y carta de logros

La rueda tiene ocho o más aspectos de la vida. La lista exacta de aspectos todavía no está cerrada.

En cada aspecto el estudiante escribe una declaración. El conjunto de esas declaraciones es la carta de logros.

Cada aspecto tiene un puntaje. Al unir los puntajes se dibuja una cometa: un eje por aspecto, y el puntaje marca qué tan lejos llega ese eje. Una cometa amplia en un aspecto muestra ese aspecto fuerte. Una cometa corta lo muestra flojo.

Cada puntaje se guarda con su fecha. Se puede volver a puntuar más adelante y ver cómo cambió la cometa. No se pisa el puntaje anterior.

## 12. Avanzado

El Avanzado usa todo lo anterior: inscripción, pago, llegada diaria, staff, notas, mensajes y llamadas.

Además, de cada estudiante se registran cuatro piezas propias de este taller:

- contrato empoderante
- estiramiento
- canción de cuna
- canción de estiramiento

Esas piezas se pueden completar y corregir durante el taller. Las notas y los eventos del observador siguen igual, con fecha y hora.

## 13. Programa de Liderazgo

El Programa de Liderazgo dura tres fines de semana. Cada fin de semana tiene tres días. La llegada se registra cada uno de esos días.

El staff de este programa es senior. Hace el mismo seguimiento: grupo, notas, mensajes y unas dos llamadas por semana hasta el siguiente fin de semana.

Dentro de una edición, por ejemplo PL 5, hay equipos. Cada equipo tiene nombre. Ejemplo: «lidera larum pl 5».

Un equipo hace legados. Puede hacer más de uno. De cada legado se registra:

- el equipo
- el nombre del legado
- la fundación que lo recibe
- lo recolectado en donaciones, llamado inspiración o enrolamiento
- la fecha de cada recaudo

Ejemplo ya contado: la fundación «Joronimo soy muy feliz», para dar un momento alegre a niños con diagnóstico de cáncer.

## 14. Ángel

Cada estudiante tiene un ángel: la persona que lo invitó al taller.

Del ángel se registra el nombre y el celular. Queda ligado al estudiante. Si más adelante se confirma que el ángel cambia en cada taller, se guarda uno por edición. Hoy se pide al menos uno, con teléfono, para poder contactarlo.

## 15. Lo que todavía no está cerrado

- La lista de los ocho o más aspectos de la rueda de la vida.
- Si los mensajes son solo entre el staff y su estudiante, un grupo por staff, o los dos.
- Si el ángel es uno para toda la vida de la persona en el centro, o uno distinto por taller.
- Si el acuerdo de pago guarda también la fecha en que se comprometió a pagar el saldo.
- Quién marca la llegada en oficina: alguien de oficina del centro, el staff o ambos.
- Qué datos exactos lleva la ficha de un entrenador, además del nombre y el teléfono.
