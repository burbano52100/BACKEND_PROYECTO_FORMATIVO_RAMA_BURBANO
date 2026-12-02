# GastroSENA API

API REST para el sistema de almuerzos del SENA - Tecnoparque Agroecológico Yamboró (Pitalito, Huila).
Es el proyecto formativo del programa Análisis y Desarrollo de Software (ADSO), ficha 3312744.
Actividad **EA4: Api Rest del proyecto formativo**.

## ¿Qué hace?

Antes las reservas de almuerzo, los cobros, lo que deben los instructores y el inventario de la cocina se
llevaban a mano. Con esta API todo queda guardado en PostgreSQL y se puede consultar según el rol de cada persona.

- **Inicio de sesión** con correo y contraseña. Devuelve un token JWT.
- **Usuarios**: el encargado crea las cuentas, les pone el rol y marca a los aprendices beneficiarios (almuerzo gratis).
- **Fichas**: los grupos de los aprendices, con estadísticas de cuántos reservaron.
- **Menú del día**: el encargado crea un menú por día con su precio y cantidad de almuerzos.
- **Reservas**: los aprendices reservan, los invitados compran y los instructores cargan el almuerzo a su cuenta del mes.
- **Cartera**: cuánto debe cada instructor y los pagos que hace.
- **Inventario**: materiales de la cocina, entradas, salidas, mermas y kardex.
- **Recetas**: los ingredientes de cada plato y cuánto cuesta hacerlo.
- **Sugerencias**: todos pueden mandar sugerencias y el encargado las responde.
- **Reportes**: ventas por día, semana, mes o año e indicadores del día.

## Tecnologías

Versiones con las que se verificó el proyecto el 01/12/2026:

- Python 3.15
- FastAPI 0.163 + Uvicorn 0.54
- PostgreSQL 18.6 (esquema `gastrosena`)
- SQLAlchemy 2.1 + psycopg 3.3
- Pydantic 2.14 (con `email-validator`)
- JWT (PyJWT 2.15)
- bcrypt 5
- pytest 9.2 + httpx (para el `TestClient`)
- Postman / Newman

## Carpetas del proyecto

```
api_proyecto_formativo/
├── app/
│   ├── main.py              # Archivo principal, aquí se crea la API
│   ├── core/                # Cosas generales que usan todos los módulos
│   │   ├── config.py        # Lee las variables del archivo .env
│   │   ├── seguridad.py     # Contraseñas y tokens
│   │   ├── permisos.py      # Saber quién hace la petición y revisar su rol
│   │   ├── roles.py         # Listas de roles para los permisos
│   │   ├── excepciones.py   # Funciones para responder los errores (400, 401, 403, 404, 409, 422)
│   │   ├── errores.py       # Pone todos los errores en español con la forma {"detalle": ...}
│   │   └── tiempo.py        # Horario para reservar
│   ├── database/
│   │   └── conexion.py      # Conexión con PostgreSQL y funciones para buscar, guardar y borrar
│   ├── models/              # Las tablas de la base de datos (un archivo por módulo)
│   ├── schemas/             # Validación de los datos que llegan y de las respuestas con response_model
│   ├── repositories/        # Las consultas a la base de datos
│   ├── services/            # Las reglas del negocio
│   └── routers/             # Las rutas (endpoints) de cada módulo
├── database/
│   ├── 01_ddl.sql           # Crea las tablas
│   ├── 02_dml.sql           # Datos de prueba
│   ├── 03_dcl.sql           # Usuario y permisos de la base de datos
│   ├── 04_auditoria.sql     # Solo si la base ya existía: le agrega las columnas de auditoría
│   └── 05_compatibilidad.sql # Solo si la base ya existía: renombra columnas al esquema actual
├── docs/                    # Documento de requisitos y colección de Postman (89 peticiones)
├── tests/                   # 119 pruebas con pytest (ver la sección Pruebas)
├── ACTUALIZAR-BASE-DE-DATOS.bat # Ejecuta 04 y 05 sobre una base antigua sin borrar datos
├── pytest.ini               # Le dice a pytest que las funciones de prueba empiezan con prueba_
├── requirements.txt
├── .env.example             # Plantilla del .env
├── README.md                # Este archivo
├── GUIA_COMANDOS_API.md     # Todos los comandos (instalar, correr, probar cada ruta con curl)
└── DOCUMENTACION_COMPLETA.md # Documento de trabajo detallado (no se sube a GitHub)
```

Cada módulo (usuarios, fichas, menús, reservas, cartera, inventario, recetas, sugerencias y reportes)
tiene su archivo en cada carpeta. Una petición pasa así:

`routers` (revisa el rol) → `services` (revisa las reglas) → `repositories` (consulta la base de datos)

## Nombres en el código

- Las carpetas y los archivos tienen los nombres de la estructura original (`app`, `core`, `models`, `services`...).
- Las clases, funciones y variables están en español y en minúsculas, igual que las rutas y los campos del JSON.
- Los modelos (tablas) empiezan con `modelo_`, por ejemplo `modelo_usuario`, para que no se confundan con las variables.
- Los esquemas se llaman por lo que hacen, por ejemplo `usuario_crear` o `menu_respuesta`.
- Las variables del archivo `.env` también están en minúsculas, por ejemplo `bd_contrasena` o `clave_secreta_jwt`.
- Solo quedan en inglés los nombres que vienen de las librerías (`FastAPI`, `Column`, `BaseModel`, `HTTPException`...)
  y los que Python o pytest exigen así (`__init__.py`, `conftest.py`, `__tablename__`, `model_config`).

## Cómo instalarlo (Windows)

Todos los comandos se ejecutan en **PowerShell** desde la carpeta `api_proyecto_formativo` (la que tiene `requirements.txt`), no desde `app\`.

1. Crear el entorno virtual e instalar las librerías:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

   Si PowerShell no deja activar el entorno: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` y repetir la activación.

   > **Si movió o copió la carpeta del proyecto:** los ejecutables del entorno (`uvicorn.exe`, `pytest.exe`, `pip.exe`) guardan la ruta vieja y dejan de funcionar **sin mostrar ningún error**. Use siempre la forma `python -m ...` (como en esta guía), que sí funciona, o borre la carpeta `venv` y vuelva a crearla.

2. Recrear la base de datos con el esquema actual y ejecutar los scripts **en orden** (pide la contraseña de postgres, que en este proyecto se dejó en `1234`):

   ```powershell
   $psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
   & $psql -U postgres -c "DROP DATABASE IF EXISTS gastrosena_db"
   & $psql -U postgres -c "CREATE DATABASE gastrosena_db"
   & $psql -U postgres -d gastrosena_db -f database\01_ddl.sql
   & $psql -U postgres -d gastrosena_db -f database\02_dml.sql
   & $psql -U postgres -d gastrosena_db -f database\03_dcl.sql
   ```

   `03_dcl.sql` crea `api_gastrosena` con contraseña `1234` y, si ya existía, le actualiza la contraseña.
   También se puede hacer en pgAdmin abriendo cada archivo en el Query Tool.

   **¿Ya tenía la base creada de antes y no quiere borrarla?** No ejecute el `DROP DATABASE`; ejecute los dos scripts de actualización (se pueden repetir):

   ```powershell
   & $psql -U postgres -d gastrosena_db -f database\04_auditoria.sql
   & $psql -U postgres -d gastrosena_db -f database\05_compatibilidad.sql
   ```
3. Copiar el archivo `.env.example`, ponerle de nombre `.env` y llenar los datos.
   El ejemplo ya trae una `clave_secreta_jwt` de 64 caracteres solo para desarrollo; en producción se debe cambiar por una generada así:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Variables que lee la API (`app/core/config.py`): `bd_servidor`, `bd_puerto`, `bd_nombre`, `bd_usuario`, `bd_contrasena`,
   `clave_secreta_jwt`, `minutos_token_acceso`, `dias_token_renovar`, `origenes_cors`, `hora_apertura` y `hora_cierre`.
   Cualquier otra variable del `.env` (por ejemplo `DB_SCHEMA`, `JWT_ALGORITHM`, `MAX_LOGIN_ATTEMPTS`, `HORA_INICIO_RESERVAS`...) **se ignora**:
   esos valores están fijos en el código. Si `hora_apertura` y `hora_cierre` no están, se usan 7 y 21.
4. Correr la API:

   ```powershell
   python -m uvicorn app.main:aplicacion --reload
   ```

   Al arrancar, la API revisa que la base tenga todas las columnas actuales; si falta alguna no arranca y dice cuáles faltan.
5. Abrir **http://localhost:8000/docs**, iniciar sesión en `POST /api/v1/autenticacion/ingresar`, copiar el `token_acceso`
   y pegarlo en el botón **Authorize**. Para detener la API: `Ctrl+C`.

### Uso diario (ya instalado)

```powershell
cd "<carpeta del proyecto>\api_proyecto_formativo"
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:aplicacion --reload
```

| URL | Qué es |
| --- | --- |
| http://localhost:8000/ | Mensaje de que la API funciona (pública) |
| http://localhost:8000/docs | Swagger: probar todas las rutas con el botón **Authorize** |
| http://localhost:8000/redoc | Documentación en formato ReDoc |
| http://localhost:8000/openapi.json | Especificación OpenAPI |

> Los datos de prueba (`02_dml.sql`) usan fechas **relativas al día en que se cargaron**: el "menú de hoy" es el del día de la carga.
> Si los cargó otro día, `GET /menus/hoy` responde 404 y los indicadores de hoy salen en 0. Para tener datos "de hoy" otra vez,
> vuelva a ejecutar `01_ddl.sql`, `02_dml.sql` y `03_dcl.sql` (borra todos los datos).

## Usuarios de prueba

| Rol                            | Correo                      | Contraseña   |
| ------------------------------ | --------------------------- | ------------- |
| Encargado                      | encargado@gastrosena.com    | Encargado123  |
| Instructor (con deuda vencida) | instructor@gastrosena.com   | Instructor123 |
| Aprendiz                       | aprendiz@gastrosena.com     | Aprendiz123   |
| Aprendiz beneficiario          | beneficiario@gastrosena.com | Aprendiz123   |
| Invitado                       | invitado@gastrosena.com     | Invitado123   |
| Cuenta desactivada             | inactivo@gastrosena.com     | Aprendiz123   |

## Roles

| Rol        | Qué puede hacer                                                                                                                                       |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| encargado  | Todo lo de administrar: usuarios, fichas, menús, ver reservas, marcar pagos, cartera, inventario, recetas, sugerencias y reportes. No puede reservar. |
| instructor | Reservar almuerzos (se cargan a su cuenta del mes), ver su cuenta y mandar sugerencias.                                                                |
| aprendiz   | Reservar almuerzos, cancelarlos y mandar sugerencias. Si es beneficiario el almuerzo vale $0.                                                          |
| invitado   | Comprar almuerzos al precio de invitado y mandar sugerencias.                                                                                          |

Si no se manda el token la API responde **401** y si el rol no tiene permiso responde **403**.

## Endpoints

Hay **53 operaciones en 36 rutas bajo `/api/v1`** más `GET /` de salud (54 operaciones en total). Todas las operaciones bajo `/api/v1` necesitan token menos `ingresar` y `renovar`; `GET /` es pública y no lleva prefijo. `saltar` va de 0 en adelante y `limite` de 1 a 100.

| Método | Ruta                        | Qué hace                                                          | Quién                         |
| ------- | --------------------------- | ------------------------------------------------------------------ | ------------------------------ |
| POST    | /autenticacion/ingresar     | Iniciar sesión                                                    | todos                          |
| POST    | /autenticacion/renovar      | Pedir tokens nuevos                                                | todos                          |
| GET     | /autenticacion/perfil       | Ver mi perfil                                                      | todos                          |
| PUT     | /autenticacion/contrasena   | Cambiar mi contraseña                                             | todos                          |
| GET     | /roles                      | Ver los roles                                                      | encargado                      |
| GET     | /usuarios                   | Ver los usuarios (filtros: buscar, rol_id, activo, saltar, limite) | encargado                      |
| GET     | /usuarios/{id}              | Ver un usuario                                                     | encargado                      |
| POST    | /usuarios                   | Crear un usuario                                                   | encargado                      |
| PUT     | /usuarios/{id}              | Actualizar un usuario                                              | encargado                      |
| DELETE  | /usuarios/{id}              | Desactivar un usuario                                              | encargado                      |
| PATCH   | /usuarios/{id}/beneficiario | Poner o quitar beneficiario                                        | encargado                      |
| GET     | /fichas                     | Ver las fichas                                                     | encargado                      |
| GET     | /fichas/estadisticas        | Estadísticas de los grupos                                        | encargado                      |
| GET     | /fichas/{id}                | Ver una ficha                                                      | encargado                      |
| GET     | /fichas/{id}/reservas       | Aprendices de la ficha que reservaron                              | encargado                      |
| POST    | /fichas                     | Crear una ficha                                                    | encargado                      |
| PUT     | /fichas/{id}                | Actualizar una ficha                                               | encargado                      |
| DELETE  | /fichas/{id}                | Eliminar una ficha                                                 | encargado                      |
| GET     | /menus/hoy                  | Menú de hoy con mi precio                                         | todos                          |
| GET     | /menus/proximos             | Menús de hoy en adelante                                          | todos                          |
| GET     | /menus                      | Ver todos los menús                                               | encargado                      |
| GET     | /menus/{id}                 | Ver un menú                                                       | todos                          |
| POST    | /menus                      | Crear un menú                                                     | encargado                      |
| PUT     | /menus/{id}                 | Actualizar un menú                                                | encargado                      |
| DELETE  | /menus/{id}                 | Eliminar un menú                                                  | encargado                      |
| POST    | /reservas                   | Reservar o comprar                                                 | aprendiz, instructor, invitado |
| GET     | /reservas/mias              | Ver mis reservas                                                   | aprendiz, instructor, invitado |
| GET     | /reservas                   | Ver todas las reservas                                             | encargado                      |
| GET     | /reservas/{id}              | Ver una reserva (403 si es ajena)                                  | autenticado; el encargado ve todas |
| PATCH   | /reservas/{id}/cancelar     | Cancelar mi reserva                                                | aprendiz, instructor, invitado |
| PATCH   | /reservas/{id}/pago         | Marcar PAGADO o NO_PAGADO                                          | encargado                      |
| GET     | /cartera                    | Instructores que deben                                             | encargado                      |
| GET     | /cartera/mi-cuenta          | Mi cuenta del mes                                                  | instructor                     |
| GET     | /cartera/{id}               | Cuenta de un instructor                                            | encargado                      |
| POST    | /cartera/{id}/pagos         | Registrar un pago                                                  | encargado                      |
| GET     | /inventario/materiales      | Ver los materiales                                                 | encargado                      |
| GET     | /inventario/materiales/{id} | Ver un material                                                    | encargado                      |
| POST    | /inventario/materiales      | Crear un material                                                  | encargado                      |
| PUT     | /inventario/materiales/{id} | Actualizar un material                                             | encargado                      |
| DELETE  | /inventario/materiales/{id} | Eliminar un material                                               | encargado                      |
| POST    | /inventario/movimientos     | Entrada, salida o merma                                            | encargado                      |
| GET     | /inventario/kardex          | Ver el kardex                                                      | encargado                      |
| GET     | /recetas                    | Ver las recetas con su costo                                       | encargado                      |
| GET     | /recetas/{id}               | Ver una receta                                                     | encargado                      |
| POST    | /recetas                    | Crear una receta                                                   | encargado                      |
| PUT     | /recetas/{id}               | Actualizar una receta                                              | encargado                      |
| DELETE  | /recetas/{id}               | Eliminar una receta                                                | encargado                      |
| POST    | /sugerencias                | Mandar una sugerencia                                              | todos                          |
| GET     | /sugerencias/mias           | Ver mis sugerencias                                                | todos                          |
| GET     | /sugerencias                | Ver el buzón con contadores                                       | encargado                      |
| PATCH   | /sugerencias/{id}/atender   | Atender una sugerencia                                             | encargado                      |
| GET     | /reportes/ventas            | Ventas por periodo (dia, semana, mes, anio)                        | encargado                      |
| GET     | /reportes/indicadores       | Indicadores de hoy                                                 | encargado                      |

Todos los errores salen con la misma forma: `{"detalle": "El menú no existe"}`. Si los datos que se mandan no son válidos sale el error 422 con la lista de campos malos, por ejemplo `{"detalle": ["Falta el campo contrasena"]}`.

| Código | Cuándo sale                                                                                                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 400     | No se cumple una regla del negocio (por ejemplo, reservar un menú agotado)                                                                                                                       |
| 401     | No mandaron el token, es falso o ya se venció                                                                                                                                                    |
| 403     | El rol no tiene permiso; al iniciar sesión también sale si la cuenta está bloqueada o inactiva (en rutas con token esos casos salen 401)                                                     |
| 404     | El registro no existe                                                                                                                                                                             |
| 409     | Ya existe un registro con un valor que no se puede repetir (correo, documento, código de la ficha, menú del día, código de barras, nombre de la receta o una segunda reserva del mismo menú) |
| 422     | Datos inválidos: falta un campo, tipo incorrecto, correo mal formado, precio negativo, `saltar < 0` o `limite` fuera de 1..100. Los enums inválidos que se revisan en el servicio salen 400. Los campos que no existen en el esquema **se ignoran** (no dan 422): por ejemplo, mandar `valor` al reservar no cambia el precio      |
| 500     | Error interno. Al usuario solo le sale "Ocurrió un error interno, intente más tarde"; el detalle técnico queda en la consola del servidor. Si la BD tiene columnas antiguas, arranca fallando con la lista de columnas faltantes                     |

En **/docs** cada ruta dice qué hace, qué rol necesita y qué errores puede responder.

## Auditoría

Las tablas principales (usuarios, fichas, menús, reservas, pagos, materiales, recetas y sugerencias) guardan **quién creó el registro** (`creado_por`), **cuándo** (`fecha_creacion` o `fecha_pago`), **quién lo modificó por última vez** (`modificado_por`) y **cuándo** (`fecha_modificacion`).
No hay que hacer nada en cada servicio: `core/permisos.py` guarda en la sesión el id de quien hace la petición y la función `poner_auditoria` de `database/conexion.py` llena esas columnas antes de guardar. Los movimientos del kardex guardan el usuario en `usuario_id`.

## Reglas del negocio

- Solo se puede reservar o cancelar entre las 7:00 a. m. y las 9:00 p. m., hora de Colombia (UTC-5).
- Una persona solo puede tener una reserva por menú.
- No se puede reservar un menú agotado, desactivado o de un día que ya pasó. Cada reserva descuenta un almuerzo.
- El precio lo pone la API según el rol: aprendiz $5.000, beneficiario $0, instructor $5.000 (a su cuenta) e invitado $8.000.
- Solo puede haber un menú por día y la cantidad no puede quedar menor que lo que ya se vendió.
- El pago de un instructor no puede ser mayor que lo que debe. Si paga todo, sus consumos quedan PAGADOS.
- La deuda de un instructor queda VENCIDA si tiene un consumo sin pagar de hace más de 30 días.
- Una salida o merma no puede dejar el stock en negativo. Cada movimiento queda guardado en el kardex.
- No se puede eliminar un material que usa una receta activa.
- Solo los aprendices tienen ficha y pueden ser beneficiarios.
- Nadie puede cambiar su propio rol ni desactivar su propia cuenta.
- Después de 5 intentos fallidos la cuenta se bloquea 15 minutos. Al cambiar la contraseña, los tokens anteriores dejan de servir.
- Los usuarios no se borran, se desactivan. Las fichas, menús y materiales que tienen datos relacionados también se desactivan en vez de borrarse.

## Pruebas

**Estado verificado (01/12/2026):** **119 pruebas: 118 pasan y 1 está marcada como error conocido (`xfail`)**, ver [Errores conocidos](#errores-conocidos).
Se corrieron dos veces seguidas contra una base de prueba recién creada y dieron lo mismo. La API también arrancó con
`python -m uvicorn` contra `gastrosena_db` y respondió `/`, `/docs`, el inicio de sesión y los indicadores.

| Archivo | Pruebas | Qué revisa |
| --- | ---: | --- |
| `test_auth.py` | 10 | Inicio de sesión, tokens (falso, vencido, renovar), perfil, bloqueo por 5 intentos y cambio de contraseña |
| `test_usuarios.py` | 14 | Usuarios (crear, repetidos, validaciones, desactivar, beneficiario) y fichas (crear, eliminar, estadísticas) |
| `test_menus_reservas.py` | 13 | Menú de hoy según el rol, un menú por día, cupos, agotado, reservar, cancelar, ver ajena y marcar pago |
| `test_cartera.py` | 5 | Deuda vencida, pago mayor que la deuda, pago completo y mi cuenta |
| `test_inventario.py` | 5 | Stock inicial en el kardex, salidas, mermas, estados del stock y material usado por una receta |
| `test_recetas_sugerencias_reportes.py` | 7 | Costo y margen de recetas, sugerencias, buzón, reportes e indicadores |
| `test_auditoria_y_errores.py` | 5 | Quién crea y modifica (auditoría), 409, 500 sin detalles técnicos y que cada ruta esté documentada |
| `test_funciones_internas.py` | 14 | Funciones sin base de datos: contraseñas, huella, tokens, horario, paginación, periodos del reporte, estado del stock y precio por rol |
| `test_rutas_completas.py` | 46 | Al menos una prueba para **cada una de las 54 operaciones** y los casos de error que faltaban (404, 405, 409, 422, filtros, abonos, etc.) |

Las pruebas **crean datos**, así que lo mejor es correrlas en una base aparte (`gastrosena_pruebas`) para no llenar `gastrosena_db`.
La variable `bd_nombre` que se pone en la consola tiene prioridad sobre la del `.env`:

```powershell
# 1. Crear (o reiniciar) la base de pruebas con los mismos scripts
$env:PGPASSWORD = "1234"
$psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
& $psql -h localhost -U postgres -c "DROP DATABASE IF EXISTS gastrosena_pruebas"
& $psql -h localhost -U postgres -c "CREATE DATABASE gastrosena_pruebas"
& $psql -h localhost -U postgres -d gastrosena_pruebas -f database\01_ddl.sql
& $psql -h localhost -U postgres -d gastrosena_pruebas -f database\02_dml.sql
& $psql -h localhost -U postgres -d gastrosena_pruebas -f database\03_dcl.sql
Remove-Item Env:PGPASSWORD

# 2. Correr las pruebas contra esa base
$env:bd_nombre = "gastrosena_pruebas"
python -m pytest -v
Remove-Item Env:bd_nombre   # para volver a usar gastrosena_db
```

Otros ejemplos: `python -m pytest tests\test_auth.py -v` (un archivo) o `python -m pytest -k reserva -v` (por nombre).
Varias pruebas usan los datos de `02_dml.sql` (por ejemplo, que Carlos deba $10.000 o que exista el menú de hoy), por eso
**fallan si se corren contra una base cargada otro día o modificada a mano**.

- **Postman**: importar `docs/GastroSENA_API.postman_collection.json` y correrla con el Collection Runner (89 peticiones).
  Las peticiones de iniciar sesión guardan los tokens solas en las variables.
  Trae casos que salen bien y casos que fallan a propósito: datos inválidos (422), registros repetidos (409), registros que no existen (404),
  sin token o con token vencido (401), rol sin permiso (403) y las reglas del negocio (400).
  También se puede correr desde la consola con Newman: `newman run docs/GastroSENA_API.postman_collection.json`

## Errores conocidos

Encontrados al probar todas las funciones el 01/12/2026. No se cambió el código de la API; quedan anotados para corregirlos.

1. **La cartera no cobra los almuerzos nuevos de un instructor que ya pagó todo.**
   `calcular_deuda` (en `services/cartera_service.py`) suma solo los consumos **sin pagar**
   (`cartera_repository.listar_consumos` filtra `PENDIENTE` y `NO_PAGADO`), pero resta **todos** los pagos que el instructor ha hecho.
   Cuando un pago salda la deuda, sus consumos pasan a `PAGADO` y dejan de sumarse, pero el pago se sigue restando:
   el instructor queda con "saldo a favor" y los almuerzos siguientes no aparecen como deuda.
   Ejemplo comprobado: consume $5.000, paga $5.000, vuelve a consumir $5.000 → la API muestra `saldo: 0` y `AL_DIA` con 1 almuerzo pendiente.
   En los datos de prueba se ve con Jorge (id 4): `total_consumido: 0`, `total_pagado: 10000`, `saldo: -10000`.
   **Arreglo sugerido:** que `listar_consumos` traiga todos los consumos de tipo `INSTRUCTOR` que no estén `CANCELADA`
   (incluidos los `PAGADO`). La prueba `prueba_deuda_nueva_despues_de_pagar_todo` está marcada con `xfail(strict=True)`:
   cuando se corrija, pytest avisará y habrá que quitarle la marca.
2. **Los ejecutables del entorno virtual no funcionan si la carpeta se movió** (ver el paso 1 de la instalación). Use `python -m uvicorn` y `python -m pytest`.
3. **El `.env` actual trae variables que la API no lee** (`DB_SCHEMA`, `JWT_ALGORITHM`, `MAX_LOGIN_ATTEMPTS`, `LOCKOUT_MINUTES`,
   `HORA_INICIO_RESERVAS`, `HORA_FIN_RESERVAS`, `DIAS_ALERTA_VENCIMIENTO`, `PORCENTAJE_STOCK_CRITICO`, `DIAS_PLAZO_PAGO`).
   Cambiarlas no hace nada; el horario se cambia con `hora_apertura` y `hora_cierre` (ver `.env.example`).

## Integrantes

Equipo **"Los Extraditables"**:

| Nombre                            | Rol en el equipo              |
| --------------------------------- | ----------------------------- |
| Breyner Julián Calderón Garcés | Desarrollador del sistema     |
| Johan Sebastián Burbano Vargas   | Responsable de la API         |
|                                   | Líder del proyecto           |
|                                   | Responsable de base de datos  |
|                                   | Responsable de pruebas        |
|                                   | Responsable de documentación |

## Documentos

- Requisitos: [`docs/Especificacion_Requisitos_GastroSENA.docx`](docs/Especificacion_Requisitos_GastroSENA.docx)
- Colección de Postman: [`docs/GastroSENA_API.postman_collection.json`](docs/GastroSENA_API.postman_collection.json)
- Repositorio del proyecto principal: https://github.com/burbano52100/Poryecto-Fromativo-
#   b a c k e n d _ r a m a - A P I R E S T  
 