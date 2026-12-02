# Pruebas de las funciones internas (las que no son rutas)
# Estas pruebas llaman las funciones directamente, sin hacer peticiones a la API

# date es una fecha, datetime es fecha y hora, timedelta sirve para sumar tiempo y timezone para la zona horaria
from datetime import date, datetime, timedelta, timezone
# SimpleNamespace sirve para armar objetos de mentira con los campos que necesito
from types import SimpleNamespace

# pytest sirve para revisar que una función lance un error
import pytest
# jwt sirve para fabricar un token vencido
import jwt
# HTTPException es el error que lanzan las funciones de app/core/excepciones.py
from fastapi import HTTPException

# Traigo las funciones de seguridad
from app.core.seguridad import encriptar_contrasena, verificar_contrasena, contrasena_es_segura, huella_contrasena, crear_token, datos_token, leer_token
# Traigo la clave con la que se firman los tokens
from app.core.config import clave_secreta
# Traigo el archivo del horario (para cambiarle la hora de apertura y cierre en la prueba)
from app.core import tiempo
# Traigo la función que arma los errores que salen en /docs
from app.core.errores import respuestas_error
# Traigo la función que revisa saltar y limite
from app.repositories.paginacion import validar_paginacion
# Traigo la función que calcula las fechas de cada periodo
from app.services.reporte_service import fechas_del_periodo
# Traigo la función que calcula el estado del stock
from app.services.inventario_service import calcular_estado_stock
# Traigo la función que calcula el precio según el rol
from app.services.menu_service import calcular_precio


# Función para revisar que una función lance un error con un código
def revisar_error(codigo, funcion, *datos):
    # Llamo la función esperando el error
    with pytest.raises(HTTPException) as error:
        funcion(*datos)
    # El código del error tiene que ser el esperado
    assert error.value.status_code == codigo
    # Devuelvo el error por si quiero revisar el mensaje
    return error.value


# ---------- Contraseñas ----------

# Prueba: una contraseña encriptada se puede verificar y no queda igual
def prueba_encriptar_y_verificar_contrasena():
    # Encripto la contraseña
    encriptada = encriptar_contrasena("Secreta123")
    # No se guarda el texto tal cual
    assert encriptada != "Secreta123"
    # Es un hash de bcrypt
    assert encriptada.startswith("$2b$")
    # La contraseña correcta coincide
    assert verificar_contrasena("Secreta123", encriptada) == True
    # Una contraseña diferente no coincide
    assert verificar_contrasena("Secreta124", encriptada) == False
    # Cada vez sale un hash diferente (por la sal)
    assert encriptar_contrasena("Secreta123") != encriptada


# Prueba: si el hash guardado está dañado, verificar no se cae y dice que no coincide
def prueba_verificar_con_hash_danado():
    # Verifico contra un texto que no es un hash
    assert verificar_contrasena("Secreta123", "esto-no-es-un-hash") == False


# Prueba: la política de contraseñas (8 caracteres, mayúscula, minúscula y número)
def prueba_contrasena_es_segura():
    # Cumple todo
    assert contrasena_es_segura("Segura123") == True
    # Le falta la mayúscula
    assert contrasena_es_segura("segura123") == False
    # Le falta la minúscula
    assert contrasena_es_segura("SEGURA123") == False
    # Le falta el número
    assert contrasena_es_segura("SeguraSegura") == False
    # Es muy corta
    assert contrasena_es_segura("Seg12") == False


# Prueba: la huella de la contraseña es corta y cambia si cambia el hash
def prueba_huella_contrasena():
    # Saco la huella de un hash
    huella = huella_contrasena("hash-uno")
    # Tiene 16 caracteres
    assert len(huella) == 16
    # Con el mismo hash sale la misma huella
    assert huella_contrasena("hash-uno") == huella
    # Con otro hash sale otra huella
    assert huella_contrasena("hash-dos") != huella


# ---------- Tokens ----------

# Prueba: un token creado se puede leer y trae el id del usuario
def prueba_crear_y_leer_token():
    # Creo un token de acceso para el usuario 5
    token = crear_token(5, "acceso", {"activo": True})
    # Leo todos los datos del token
    datos = datos_token(token, "acceso")
    # El id va como texto
    assert datos["usuario_id"] == "5"
    # Es de tipo acceso
    assert datos["tipo"] == "acceso"
    # leer_token devuelve el id como número
    assert leer_token(token, "acceso") == 5


# Prueba: un token de un tipo no sirve como del otro tipo
def prueba_token_de_otro_tipo():
    # Creo un token para renovar
    token = crear_token(5, "renovar")
    # No sirve como token de acceso
    revisar_error(401, datos_token, token, "acceso")


# Prueba: un token que dice que la cuenta está inactiva no sirve
def prueba_token_de_cuenta_inactiva():
    # Creo un token con activo en False
    token = crear_token(5, "acceso", {"activo": False})
    # Tiene que responder 401
    revisar_error(401, datos_token, token, "acceso")


# Prueba: un token vencido o cambiado no sirve
def prueba_token_vencido_o_cambiado():
    # Fabrico un token que se venció hace un minuto
    vencido = jwt.encode({"usuario_id": "5", "tipo": "acceso", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, clave_secreta, algorithm="HS256")
    # Tiene que responder 401 y decir que se venció
    assert "venció" in revisar_error(401, datos_token, vencido, "acceso").detail
    # Fabrico un token firmado con otra clave (como si alguien lo falsificara)
    falso = jwt.encode({"usuario_id": "1", "tipo": "acceso", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, "otra-clave-que-no-es-la-de-la-api-1234567890", algorithm="HS256")
    # Tiene que responder 401
    revisar_error(401, datos_token, falso, "acceso")


# ---------- Horario, paginación y errores ----------

# Prueba: el horario de reservas respeta la hora de apertura y de cierre
def prueba_esta_en_horario(monkeypatch):
    # Abierto todo el día
    monkeypatch.setattr(tiempo, "hora_apertura", 0)
    monkeypatch.setattr(tiempo, "hora_cierre", 24)
    # Tiene que estar en horario
    assert tiempo.esta_en_horario() == True
    # Cerrado todo el día (de 0 a 0)
    monkeypatch.setattr(tiempo, "hora_cierre", 0)
    # No tiene que estar en horario
    assert tiempo.esta_en_horario() == False


# Prueba: saltar no puede ser negativo y limite va de 1 a 100
def prueba_validar_paginacion():
    # Los bordes buenos no lanzan error
    validar_paginacion(0, 1)
    validar_paginacion(0, 100)
    # saltar negativo responde 422
    revisar_error(422, validar_paginacion, -1, 10)
    # limite 0 responde 422
    revisar_error(422, validar_paginacion, 0, 0)
    # limite 101 responde 422
    revisar_error(422, validar_paginacion, 0, 101)


# Prueba: cada ruta documenta sus errores y siempre el 500
def prueba_respuestas_error():
    # Pido la documentación del 401 y el 404
    respuestas = respuestas_error(401, 404)
    # Salen esos dos y el 500
    assert sorted(respuestas.keys()) == [401, 404, 500]


# ---------- Reportes ----------

# Prueba: las fechas de cada periodo del reporte de ventas
def prueba_fechas_del_periodo():
    # Un jueves cualquiera
    jueves = date(2026, 12, 3)
    # El día es solo ese día
    assert fechas_del_periodo("dia", jueves) == (jueves, jueves)
    # La semana va de lunes a domingo
    assert fechas_del_periodo("semana", jueves) == (date(2026, 11, 30), date(2026, 12, 6))
    # Diciembre termina el 31 (el mes siguiente es de otro año)
    assert fechas_del_periodo("mes", jueves) == (date(2026, 12, 1), date(2026, 12, 31))
    # Febrero de un año bisiesto termina el 29
    assert fechas_del_periodo("mes", date(2028, 2, 10)) == (date(2028, 2, 1), date(2028, 2, 29))
    # El año va del 1 de enero al 31 de diciembre
    assert fechas_del_periodo("anio", jueves) == (date(2026, 1, 1), date(2026, 12, 31))
    # Un periodo que no existe responde 400
    revisar_error(400, fechas_del_periodo, "siglo", jueves)


# ---------- Inventario ----------

# Función para armar un material de mentira
def material(stock, minimo, vence=None):
    # Devuelvo un objeto con los campos que usa calcular_estado_stock
    return SimpleNamespace(stock=stock, stock_minimo=minimo, fecha_vencimiento=vence)


# Prueba: el estado del stock (VENCIENDO, CRITICO, BAJO o BUENO) en ese orden
def prueba_calcular_estado_stock():
    # Saco la fecha de hoy
    hoy = date.today()
    # Vence en 7 días o menos: VENCIENDO aunque tenga mucho stock
    assert calcular_estado_stock(material(100, 10, hoy + timedelta(days=7))) == "VENCIENDO"
    # Vence en 8 días y tiene stock: BUENO
    assert calcular_estado_stock(material(100, 10, hoy + timedelta(days=8))) == "BUENO"
    # Stock en el 50 % del mínimo: CRITICO
    assert calcular_estado_stock(material(5, 10)) == "CRITICO"
    # Stock por encima del 50 % pero no del mínimo: BAJO
    assert calcular_estado_stock(material(6, 10)) == "BAJO"
    # Stock igual al mínimo: BAJO
    assert calcular_estado_stock(material(10, 10)) == "BAJO"
    # Stock por encima del mínimo: BUENO
    assert calcular_estado_stock(material(11, 10)) == "BUENO"


# ---------- Menús ----------

# Función para armar un usuario de mentira
def usuario(rol, beneficiario=False):
    # Devuelvo un objeto con los campos que usa calcular_precio
    return SimpleNamespace(rol=SimpleNamespace(nombre=rol), es_beneficiario=beneficiario)


# Prueba: el precio que le toca a cada rol
def prueba_calcular_precio():
    # Un menú de 5000 para aprendiz y 8000 para invitado
    menu = SimpleNamespace(precio_aprendiz=5000, precio_invitado=8000)
    # El aprendiz paga el precio de aprendiz
    assert calcular_precio(usuario("aprendiz"), menu) == 5000
    # El beneficiario no paga
    assert calcular_precio(usuario("aprendiz", True), menu) == 0
    # El instructor paga el precio de aprendiz
    assert calcular_precio(usuario("instructor"), menu) == 5000
    # El invitado paga el precio de invitado
    assert calcular_precio(usuario("invitado"), menu) == 8000
    # El encargado no reserva, entonces no tiene precio
    assert calcular_precio(usuario("encargado"), menu) is None
