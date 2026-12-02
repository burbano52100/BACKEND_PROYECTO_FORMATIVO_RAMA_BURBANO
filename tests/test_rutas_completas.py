# Pruebas de las rutas que no tenían prueba en los otros archivos
# Con este archivo cada una de las 54 operaciones de la API tiene al menos una prueba

# date es una fecha
from datetime import date

# pytest sirve para marcar la prueba del error conocido de la cartera
import pytest

# Traigo las ayudas de las pruebas
from tests.ayudas import cliente, api, cabecera_encargado, cabecera_instructor, cabecera_aprendiz, cabecera_invitado, numero_al_azar, crear_usuario_prueba, crear_menu_prueba, crear_material_prueba


# ---------- General ----------

# Prueba: la API tiene 54 operaciones (53 bajo /api/v1 y GET /)
def prueba_cantidad_de_operaciones():
    # Pido la documentación de la API
    documentacion = cliente.get("/openapi.json").json()
    # Cuento las operaciones bajo /api/v1
    con_prefijo = 0
    # Cuento las rutas bajo /api/v1
    rutas_con_prefijo = 0
    # Recorro cada ruta
    for ruta, metodos in documentacion["paths"].items():
        # Si la ruta empieza con /api/v1
        if ruta.startswith(api):
            # Sumo la ruta y sus métodos
            rutas_con_prefijo = rutas_con_prefijo + 1
            con_prefijo = con_prefijo + len(metodos)
    # Son 53 operaciones en 36 rutas
    assert con_prefijo == 53
    assert rutas_con_prefijo == 36
    # Más GET / son 37 rutas en total
    assert len(documentacion["paths"]) == 37


# Prueba: la ruta de inicio es pública y responde el mensaje
def prueba_ruta_de_inicio():
    # Pido la ruta de inicio sin token
    respuesta = cliente.get("/")
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Tiene que decir que funciona
    assert "funcionando" in respuesta.json()["mensaje"]


# Prueba: los errores de rutas y métodos salen en español
def prueba_ruta_y_metodo_que_no_existen():
    # Pido una ruta que no existe
    respuesta = cliente.get("/no-existe")
    # Tiene que responder 404 en español
    assert respuesta.status_code == 404
    assert respuesta.json()["detalle"] == "La ruta no existe"
    # Uso un método que no se puede en la ruta de inicio
    respuesta = cliente.delete("/")
    # Tiene que responder 405 en español
    assert respuesta.status_code == 405
    assert respuesta.json()["detalle"] == "Ese método no se puede usar en esta ruta"


# Prueba: los datos malos (422) salen como una lista de mensajes en español
def prueba_formato_del_error_422():
    # Inicio sesión sin mandar la contraseña
    respuesta = cliente.post(api + "/autenticacion/ingresar", json={"correo": "encargado@gastrosena.com"})
    # Tiene que responder 422
    assert respuesta.status_code == 422
    # El detalle es una lista con el campo que falta
    assert respuesta.json()["detalle"] == ["Falta el campo contrasena"]


# Prueba: la paginación fuera de rango responde 422
def prueba_paginacion_fuera_de_rango():
    # saltar negativo
    respuesta = cliente.get(api + "/usuarios?saltar=-1", headers=cabecera_encargado)
    # Tiene que responder 422
    assert respuesta.status_code == 422
    # limite mayor que 100
    respuesta = cliente.get(api + "/menus?limite=101", headers=cabecera_encargado)
    # Tiene que responder 422
    assert respuesta.status_code == 422
    # limite 1 sí se puede y trae un solo registro
    respuesta = cliente.get(api + "/fichas?limite=1", headers=cabecera_encargado)
    # Tiene que traer uno
    assert len(respuesta.json()) == 1


# ---------- Autenticación ----------

# Prueba: el correo se puede escribir con mayúsculas al iniciar sesión
def prueba_ingreso_con_correo_en_mayusculas():
    # Inicio sesión con el correo en mayúsculas
    respuesta = cliente.post(api + "/autenticacion/ingresar", json={"correo": "ENCARGADO@GASTROSENA.COM", "contrasena": "Encargado123"})
    # Tiene que responder 200
    assert respuesta.status_code == 200


# Prueba: el token de acceso no sirve para renovar
def prueba_renovar_con_token_de_acceso():
    # Inicio sesión
    tokens = cliente.post(api + "/autenticacion/ingresar", json={"correo": "encargado@gastrosena.com", "contrasena": "Encargado123"}).json()
    # Intento renovar con el token de acceso
    respuesta = cliente.post(api + "/autenticacion/renovar", json={"token_renovar": tokens["token_acceso"]})
    # Tiene que responder 401
    assert respuesta.status_code == 401


# Prueba: al cambiar la contraseña los tokens anteriores dejan de servir
def prueba_token_viejo_despues_de_cambiar_contrasena():
    # Creo un usuario (ya trae su token)
    usuario = crear_usuario_prueba(4)
    # Inicio sesión otra vez para tener un token de renovar
    tokens = cliente.post(api + "/autenticacion/ingresar", json={"correo": usuario["correo"], "contrasena": usuario["contrasena"]}).json()
    # Cambio la contraseña
    respuesta = cliente.put(api + "/autenticacion/contrasena", headers=usuario["cabeceras"], json={"contrasena_actual": usuario["contrasena"], "contrasena_nueva": "OtraClave2026"})
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # El token de acceso anterior ya no sirve
    assert cliente.get(api + "/autenticacion/perfil", headers=usuario["cabeceras"]).status_code == 401
    # El token de renovar anterior tampoco
    assert cliente.post(api + "/autenticacion/renovar", json={"token_renovar": tokens["token_renovar"]}).status_code == 401


# Prueba: la contraseña nueva tiene que ser diferente a la actual
def prueba_contrasena_nueva_igual_a_la_actual():
    # Creo un usuario
    usuario = crear_usuario_prueba(4)
    # Intento poner la misma contraseña
    respuesta = cliente.put(api + "/autenticacion/contrasena", headers=usuario["cabeceras"], json={"contrasena_actual": usuario["contrasena"], "contrasena_nueva": usuario["contrasena"]})
    # Tiene que responder 400
    assert respuesta.status_code == 400


# ---------- Usuarios y roles ----------

# Prueba: el encargado ve los 4 roles
def prueba_listar_roles():
    # Pido los roles
    respuesta = cliente.get(api + "/roles", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Saco los nombres
    nombres = [rol["nombre"] for rol in respuesta.json()]
    # Son los 4 roles en orden
    assert nombres == ["encargado", "instructor", "aprendiz", "invitado"]
    # Un aprendiz no puede verlos
    assert cliente.get(api + "/roles", headers=cabecera_aprendiz).status_code == 403


# Prueba: los filtros de la lista de usuarios
def prueba_filtros_de_usuarios():
    # Busco a la aprendiz inactiva
    respuesta = cliente.get(api + "/usuarios?buscar=Daniela&activo=false", headers=cabecera_encargado)
    # Saco los correos
    correos = [usuario["correo"] for usuario in respuesta.json()]
    # Tiene que salir la cuenta inactiva
    assert "inactivo@gastrosena.com" in correos
    # Filtro por el rol instructor
    respuesta = cliente.get(api + "/usuarios?rol_id=2", headers=cabecera_encargado)
    # Todos tienen que ser instructores
    assert all(usuario["rol"]["nombre"] == "instructor" for usuario in respuesta.json())


# Prueba: ver un usuario por su id
def prueba_ver_usuario():
    # Pido la encargada (id 1)
    respuesta = cliente.get(api + "/usuarios/1", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Es la encargada
    assert respuesta.json()["correo"] == "encargado@gastrosena.com"
    # No muestra la contraseña
    assert "contrasena" not in respuesta.json()
    # Un usuario que no existe responde 404
    assert cliente.get(api + "/usuarios/999999", headers=cabecera_encargado).status_code == 404


# Prueba: actualizar un usuario y validar el teléfono
def prueba_actualizar_usuario():
    # Creo un invitado
    usuario = crear_usuario_prueba(4)
    # Le cambio el nombre y el teléfono
    respuesta = cliente.put(api + "/usuarios/" + str(usuario["id"]), json={"nombre": "Nombre nuevo", "telefono": "3001234567"}, headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Quedó el nombre nuevo
    assert respuesta.json()["nombre"] == "Nombre nuevo"
    # Queda guardado quién lo modificó (la encargada, id 1)
    assert respuesta.json()["modificado_por"] == 1
    # Un teléfono con letras responde 400
    respuesta = cliente.put(api + "/usuarios/" + str(usuario["id"]), json={"telefono": "300abc4567"}, headers=cabecera_encargado)
    assert respuesta.status_code == 400


# Prueba: si un aprendiz pasa a otro rol pierde la ficha y el beneficio
def prueba_aprendiz_cambia_de_rol():
    # Creo un aprendiz de la ficha 1
    aprendiz = crear_usuario_prueba(3, 1)
    # Lo vuelvo beneficiario
    cliente.patch(api + "/usuarios/" + str(aprendiz["id"]) + "/beneficiario", json={"es_beneficiario": True}, headers=cabecera_encargado)
    # Lo cambio a invitado
    respuesta = cliente.put(api + "/usuarios/" + str(aprendiz["id"]), json={"rol_id": 4}, headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Ya no tiene ficha
    assert respuesta.json()["ficha_id"] is None
    # Ya no es beneficiario
    assert respuesta.json()["es_beneficiario"] == False
    # Si lo vuelvo aprendiz sin ficha responde 400
    respuesta = cliente.put(api + "/usuarios/" + str(aprendiz["id"]), json={"rol_id": 3}, headers=cabecera_encargado)
    assert respuesta.status_code == 400


# Prueba: un usuario desactivado se puede volver a activar
def prueba_reactivar_usuario():
    # Creo un invitado
    usuario = crear_usuario_prueba(4)
    # Lo desactivo
    cliente.delete(api + "/usuarios/" + str(usuario["id"]), headers=cabecera_encargado)
    # Desactivarlo otra vez responde 400
    assert cliente.delete(api + "/usuarios/" + str(usuario["id"]), headers=cabecera_encargado).status_code == 400
    # Lo activo otra vez
    respuesta = cliente.put(api + "/usuarios/" + str(usuario["id"]), json={"activo": True}, headers=cabecera_encargado)
    # Tiene que quedar activo
    assert respuesta.json()["activo"] == True
    # Ya puede iniciar sesión
    respuesta = cliente.post(api + "/autenticacion/ingresar", json={"correo": usuario["correo"], "contrasena": usuario["contrasena"]})
    assert respuesta.status_code == 200


# Prueba: la encargada no se puede desactivar a sí misma
def prueba_no_se_desactiva_a_si_misma():
    # La encargada intenta desactivarse
    assert cliente.delete(api + "/usuarios/1", headers=cabecera_encargado).status_code == 403
    # Tampoco con el PUT
    assert cliente.put(api + "/usuarios/1", json={"activo": False}, headers=cabecera_encargado).status_code == 403


# Prueba: las reglas al crear usuarios (ficha, beneficiario, rol y documento)
def prueba_reglas_al_crear_usuario():
    # Saco un número al azar
    numero = numero_al_azar()
    # Datos de un invitado
    datos = {"documento": numero, "nombre": "Invitado de prueba", "correo": "reglas" + numero + "@gastrosena.com", "contrasena": "Prueba12345", "rol_id": 4}
    # Un invitado con ficha responde 400
    assert cliente.post(api + "/usuarios", json={**datos, "ficha_id": 1}, headers=cabecera_encargado).status_code == 400
    # Un invitado beneficiario responde 400
    assert cliente.post(api + "/usuarios", json={**datos, "es_beneficiario": True}, headers=cabecera_encargado).status_code == 400
    # Un rol que no existe responde 404
    assert cliente.post(api + "/usuarios", json={**datos, "rol_id": 99}, headers=cabecera_encargado).status_code == 404
    # Un documento repetido responde 409 (el 1083000001 es de la encargada)
    assert cliente.post(api + "/usuarios", json={**datos, "documento": "1083000001"}, headers=cabecera_encargado).status_code == 409


# ---------- Fichas ----------

# Función para crear una ficha de prueba
def crear_ficha_prueba():
    # Armo los datos con un código al azar
    datos = {"codigo": numero_al_azar()[:8], "programa": "Ficha de prueba", "jornada": "DIURNA", "cantidad_estudiantes": 10}
    # Creo la ficha y la devuelvo
    return cliente.post(api + "/fichas", json=datos, headers=cabecera_encargado).json()


# Prueba: la lista de fichas con filtros
def prueba_listar_fichas():
    # Pido las fichas nocturnas
    respuesta = cliente.get(api + "/fichas?jornada=NOCTURNA", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Hay por lo menos una (Panadería y Mesa y Bar)
    assert len(respuesta.json()) >= 1
    # Todas son nocturnas
    assert all(ficha["jornada"] == "NOCTURNA" for ficha in respuesta.json())
    # Busco por el código de la ficha de ADSO
    respuesta = cliente.get(api + "/fichas?buscar=2847251", headers=cabecera_encargado)
    # Sale la ficha de ADSO
    assert "2847251" in [ficha["codigo"] for ficha in respuesta.json()]


# Prueba: ver y actualizar una ficha
def prueba_ver_y_actualizar_ficha():
    # Creo una ficha
    ficha = crear_ficha_prueba()
    # La consulto
    respuesta = cliente.get(api + "/fichas/" + str(ficha["id"]), headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # La actualizo
    respuesta = cliente.put(api + "/fichas/" + str(ficha["id"]), json={"jornada": "MIXTA", "vocero": "Vocero nuevo", "cantidad_estudiantes": 30}, headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Quedaron los datos nuevos
    assert respuesta.json()["jornada"] == "MIXTA"
    assert respuesta.json()["cantidad_estudiantes"] == 30
    # Una jornada que no existe responde 400
    respuesta = cliente.put(api + "/fichas/" + str(ficha["id"]), json={"jornada": "MADRUGADA"}, headers=cabecera_encargado)
    assert respuesta.status_code == 400


# Prueba: los aprendices de una ficha que reservaron en una fecha
def prueba_reservas_de_ficha():
    # Creo una ficha
    ficha = crear_ficha_prueba()
    # Creo un aprendiz en esa ficha
    aprendiz = crear_usuario_prueba(3, ficha["id"])
    # Creo un menú
    menu = crear_menu_prueba()
    # El aprendiz reserva
    cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=aprendiz["cabeceras"])
    # Pido las reservas de la ficha en la fecha del menú
    respuesta = cliente.get(api + "/fichas/" + str(ficha["id"]) + "/reservas?fecha=" + menu["fecha"], headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Hay una sola reserva
    assert len(respuesta.json()) == 1
    # Es la del aprendiz
    assert respuesta.json()[0]["aprendiz_id"] == aprendiz["id"]
    # Las estadísticas de ese día cuentan el almuerzo
    estadisticas = cliente.get(api + "/fichas/estadisticas?fecha=" + menu["fecha"], headers=cabecera_encargado).json()
    assert estadisticas["almuerzos_reservados"] >= 1
    # Una ficha que no existe responde 404
    assert cliente.get(api + "/fichas/999999/reservas", headers=cabecera_encargado).status_code == 404


# Prueba: no se le asigna una ficha inactiva a un aprendiz
def prueba_ficha_inactiva():
    # Creo una ficha con un aprendiz
    ficha = crear_ficha_prueba()
    crear_usuario_prueba(3, ficha["id"])
    # La elimino (como tiene aprendiz, solo se desactiva)
    cliente.delete(api + "/fichas/" + str(ficha["id"]), headers=cabecera_encargado)
    # Eliminarla otra vez responde 400
    assert cliente.delete(api + "/fichas/" + str(ficha["id"]), headers=cabecera_encargado).status_code == 400
    # Saco un número al azar
    numero = numero_al_azar()
    # Intento crear un aprendiz en esa ficha
    datos = {"documento": numero, "nombre": "Aprendiz", "correo": "inactiva" + numero + "@gastrosena.com", "contrasena": "Prueba12345", "rol_id": 3, "ficha_id": ficha["id"]}
    # Tiene que responder 400
    assert cliente.post(api + "/usuarios", json=datos, headers=cabecera_encargado).status_code == 400


# ---------- Menús ----------

# Prueba: los próximos menús van de hoy en adelante y en orden
def prueba_proximos_menus():
    # Pido los próximos menús como invitado
    respuesta = cliente.get(api + "/menus/proximos", headers=cabecera_invitado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Saco las fechas
    fechas = [menu["fecha"] for menu in respuesta.json()]
    # Ninguna es de un día que ya pasó
    assert all(fecha >= str(date.today()) for fecha in fechas)
    # Están ordenadas
    assert fechas == sorted(fechas)
    # El invitado ve su precio
    assert all(menu["precio_para_mi"] == menu["precio_invitado"] for menu in respuesta.json())


# Prueba: el historial de menús con filtros de fecha
def prueba_listar_menus():
    # Creo un menú
    menu = crear_menu_prueba()
    # Pido los menús de ese día
    respuesta = cliente.get(api + "/menus?desde=" + menu["fecha"] + "&hasta=" + menu["fecha"], headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Sale solo ese menú
    assert [m["id"] for m in respuesta.json()] == [menu["id"]]
    # Un aprendiz no puede ver el historial
    assert cliente.get(api + "/menus", headers=cabecera_aprendiz).status_code == 403


# Prueba: ver, actualizar y eliminar un menú sin reservas
def prueba_actualizar_y_eliminar_menu():
    # Creo un menú de 50 almuerzos
    menu = crear_menu_prueba(50)
    # Un aprendiz también puede ver un menú
    assert cliente.get(api + "/menus/" + str(menu["id"]), headers=cabecera_aprendiz).status_code == 200
    # Le cambio el precio y la cantidad
    respuesta = cliente.put(api + "/menus/" + str(menu["id"]), json={"precio_invitado": 9000, "cantidad_total": 60}, headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Quedó el precio nuevo
    assert respuesta.json()["precio_invitado"] == 9000
    # Como no hay ventas, quedan los 60 disponibles
    assert respuesta.json()["cantidad_disponible"] == 60
    # Lo elimino (no tiene reservas, se borra)
    respuesta = cliente.delete(api + "/menus/" + str(menu["id"]), headers=cabecera_encargado)
    assert respuesta.json()["mensaje"] == "El menú se eliminó"
    # Ya no existe
    assert cliente.get(api + "/menus/" + str(menu["id"]), headers=cabecera_encargado).status_code == 404


# ---------- Reservas ----------

# Prueba: mis reservas con el filtro de estado
def prueba_mis_reservas():
    # Creo un menú y un invitado
    menu = crear_menu_prueba()
    invitado = crear_usuario_prueba(4)
    # El invitado reserva y cancela
    reserva = cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=invitado["cabeceras"]).json()
    cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/cancelar", headers=invitado["cabeceras"])
    # Pido mis reservas
    respuesta = cliente.get(api + "/reservas/mias", headers=invitado["cabeceras"])
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Sale la reserva
    assert respuesta.json()[0]["id"] == reserva["id"]
    # Filtro por RESERVADO: no sale nada porque la cancelé
    assert cliente.get(api + "/reservas/mias?estado=RESERVADO", headers=invitado["cabeceras"]).json() == []
    # Filtro por CANCELADA: sale la reserva
    assert len(cliente.get(api + "/reservas/mias?estado=CANCELADA", headers=invitado["cabeceras"]).json()) == 1
    # La encargada no tiene "mis reservas"
    assert cliente.get(api + "/reservas/mias", headers=cabecera_encargado).status_code == 403


# Prueba: la lista de todas las reservas con filtros
def prueba_listar_reservas():
    # Creo un menú, un invitado y un aprendiz
    menu = crear_menu_prueba()
    invitado = crear_usuario_prueba(4)
    aprendiz = crear_usuario_prueba(3, 1)
    # Los dos reservan
    cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=invitado["cabeceras"])
    cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=aprendiz["cabeceras"])
    # Pido las reservas de ese día
    respuesta = cliente.get(api + "/reservas?fecha=" + menu["fecha"], headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Hay dos reservas
    assert len(respuesta.json()) == 2
    # Filtro por tipo INVITADO
    respuesta = cliente.get(api + "/reservas?fecha=" + menu["fecha"] + "&tipo=INVITADO", headers=cabecera_encargado)
    # Sale solo la del invitado
    assert [reserva["usuario_id"] for reserva in respuesta.json()] == [invitado["id"]]
    # Un día sin menú no tiene reservas
    assert cliente.get(api + "/reservas?fecha=1999-01-01", headers=cabecera_encargado).json() == []
    # Un aprendiz no puede ver todas las reservas
    assert cliente.get(api + "/reservas", headers=cabecera_aprendiz).status_code == 403


# Prueba: el beneficiario reserva gratis, queda pagado y puede cancelar
def prueba_reserva_de_beneficiario():
    # Creo un menú y un aprendiz
    menu = crear_menu_prueba(5)
    aprendiz = crear_usuario_prueba(3, 1)
    # Lo vuelvo beneficiario
    cliente.patch(api + "/usuarios/" + str(aprendiz["id"]) + "/beneficiario", json={"es_beneficiario": True}, headers=cabecera_encargado)
    # Reserva
    reserva = cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=aprendiz["cabeceras"]).json()
    # Es de tipo BENEFICIARIO, vale 0 y ya está pagada
    assert reserva["tipo"] == "BENEFICIARIO"
    assert reserva["valor"] == 0
    assert reserva["estado"] == "PAGADO"
    # La encargada no le puede marcar el pago
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/pago", json={"estado": "NO_PAGADO"}, headers=cabecera_encargado).status_code == 400
    # El beneficiario sí la puede cancelar
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/cancelar", headers=aprendiz["cabeceras"]).status_code == 200


# Prueba: el precio lo pone la API aunque manden otro valor
def prueba_reserva_ignora_el_valor_enviado():
    # Creo un menú y un invitado
    menu = crear_menu_prueba()
    invitado = crear_usuario_prueba(4)
    # El invitado manda valor 0 y estado PAGADO
    respuesta = cliente.post(api + "/reservas", json={"menu_id": menu["id"], "valor": 0, "estado": "PAGADO"}, headers=invitado["cabeceras"])
    # Se crea igual
    assert respuesta.status_code == 201
    # Pero con el precio de invitado y sin pagar
    assert respuesta.json()["valor"] == 8000
    assert respuesta.json()["estado"] == "RESERVADO"


# Prueba: no se cancela una reserva ajena ni una ya cancelada
def prueba_reglas_al_cancelar():
    # Creo un menú y un invitado
    menu = crear_menu_prueba()
    invitado = crear_usuario_prueba(4)
    # El invitado reserva
    reserva = cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=invitado["cabeceras"]).json()
    # Otra persona no la puede cancelar
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/cancelar", headers=cabecera_aprendiz).status_code == 403
    # El invitado la cancela
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/cancelar", headers=invitado["cabeceras"]).status_code == 200
    # Cancelarla otra vez responde 400
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/cancelar", headers=invitado["cabeceras"]).status_code == 400
    # Marcar el pago de una cancelada responde 400
    assert cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/pago", json={"estado": "PAGADO"}, headers=cabecera_encargado).status_code == 400
    # Después de cancelar puede volver a reservar el mismo menú
    assert cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=invitado["cabeceras"]).status_code == 201


# Prueba: no se reserva un menú que no existe o que está desactivado
def prueba_reservar_menu_no_disponible():
    # Un menú que no existe responde 404
    assert cliente.post(api + "/reservas", json={"menu_id": 999999}, headers=cabecera_invitado).status_code == 404
    # Creo un menú con una reserva y lo elimino (queda desactivado)
    menu = crear_menu_prueba()
    invitado = crear_usuario_prueba(4)
    cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=invitado["cabeceras"])
    cliente.delete(api + "/menus/" + str(menu["id"]), headers=cabecera_encargado)
    # Reservar un menú desactivado responde 400
    assert cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=cabecera_invitado).status_code == 400


# Prueba: el consumo de un instructor no se marca como pagado desde reservas
def prueba_pago_de_instructor_va_por_cartera():
    # Creo un menú y un instructor
    menu = crear_menu_prueba()
    instructor = crear_usuario_prueba(2)
    # El instructor reserva
    reserva = cliente.post(api + "/reservas", json={"menu_id": menu["id"]}, headers=instructor["cabeceras"]).json()
    # La encargada intenta marcar el pago
    respuesta = cliente.patch(api + "/reservas/" + str(reserva["id"]) + "/pago", json={"estado": "PAGADO"}, headers=cabecera_encargado)
    # Tiene que responder 400 y decir que va por la cartera
    assert respuesta.status_code == 400
    assert "cartera" in respuesta.json()["detalle"]


# ---------- Cartera ----------

# Prueba: el filtro de solo deudas vencidas
def prueba_cartera_solo_vencidas():
    # Pido solo las vencidas
    respuesta = cliente.get(api + "/cartera?solo_vencidas=true", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Saco los deudores
    deudores = respuesta.json()["deudores"]
    # Todas están vencidas
    assert all(deuda["estado"] == "VENCIDA" for deuda in deudores)
    # El resumen cuenta los mismos deudores
    assert respuesta.json()["resumen"]["total_deudores"] == len(deudores)


# Prueba: la cuenta de alguien que no es instructor o que no existe
def prueba_cuenta_de_quien_no_es_instructor():
    # La aprendiz (id 5) no tiene cuenta
    assert cliente.get(api + "/cartera/5", headers=cabecera_encargado).status_code == 400
    # Un usuario que no existe responde 404
    assert cliente.get(api + "/cartera/999999", headers=cabecera_encargado).status_code == 404
    # Un pago a alguien que no existe responde 404
    assert cliente.post(api + "/cartera/999999/pagos", json={"valor": 1000, "metodo": "EFECTIVO"}, headers=cabecera_encargado).status_code == 404
    # Un método de pago que no existe responde 400
    assert cliente.post(api + "/cartera/2/pagos", json={"valor": 1000, "metodo": "BITCOIN"}, headers=cabecera_encargado).status_code == 400


# Prueba: un abono deja el resto de la deuda y los consumos siguen pendientes
def prueba_abono_parcial():
    # Creo un instructor y dos menús
    instructor = crear_usuario_prueba(2)
    menu1 = crear_menu_prueba()
    menu2 = crear_menu_prueba()
    # Almuerza dos veces (10000)
    cliente.post(api + "/reservas", json={"menu_id": menu1["id"]}, headers=instructor["cabeceras"])
    cliente.post(api + "/reservas", json={"menu_id": menu2["id"]}, headers=instructor["cabeceras"])
    # Abona 4000
    respuesta = cliente.post(api + "/cartera/" + str(instructor["id"]) + "/pagos", json={"valor": 4000, "metodo": "TRANSFERENCIA", "observacion": "Abono"}, headers=cabecera_encargado)
    # Tiene que responder 201
    assert respuesta.status_code == 201
    # Debía 10000 y quedó debiendo 6000
    assert respuesta.json()["saldo_anterior"] == 10000
    assert respuesta.json()["saldo_actual"] == 6000
    # Su cuenta sigue ACTIVA con 2 almuerzos pendientes
    cuenta = cliente.get(api + "/cartera/" + str(instructor["id"]), headers=cabecera_encargado).json()
    assert cuenta["estado"] == "ACTIVA"
    assert cuenta["almuerzos_pendientes"] == 2
    # El pago queda en su historial
    assert cuenta["pagos"][0]["valor"] == 4000
    # El instructor ve lo mismo en su cuenta
    mi_cuenta = cliente.get(api + "/cartera/mi-cuenta", headers=instructor["cabeceras"]).json()
    assert mi_cuenta["saldo"] == 6000


# Prueba: si un instructor pagó todo y vuelve a almorzar, tiene que deber ese almuerzo
# ERROR CONOCIDO: calcular_deuda suma solo los consumos sin pagar, pero resta TODOS los pagos de la historia,
# entonces lo que ya pagó se vuelve "saldo a favor" y el almuerzo nuevo no aparece como deuda.
# Cuando se corrija (contar también los consumos PAGADO en cartera_repository.listar_consumos) hay que quitar el xfail.
@pytest.mark.xfail(strict=True, reason="Error conocido en la cartera: los pagos viejos tapan los consumos nuevos")
def prueba_deuda_nueva_despues_de_pagar_todo():
    # Creo un instructor y dos menús
    instructor = crear_usuario_prueba(2)
    menu1 = crear_menu_prueba()
    menu2 = crear_menu_prueba()
    # Almuerza una vez y paga todo
    cliente.post(api + "/reservas", json={"menu_id": menu1["id"]}, headers=instructor["cabeceras"])
    cliente.post(api + "/cartera/" + str(instructor["id"]) + "/pagos", json={"valor": 5000, "metodo": "EFECTIVO"}, headers=cabecera_encargado)
    # Vuelve a almorzar
    cliente.post(api + "/reservas", json={"menu_id": menu2["id"]}, headers=instructor["cabeceras"])
    # Consulto su cuenta
    cuenta = cliente.get(api + "/cartera/" + str(instructor["id"]), headers=cabecera_encargado).json()
    # Tiene 1 almuerzo pendiente
    assert cuenta["almuerzos_pendientes"] == 1
    # Tiene que deber ese almuerzo
    assert cuenta["saldo"] == 5000


# ---------- Inventario ----------

# Prueba: la lista de materiales con filtros
def prueba_listar_materiales():
    # Pido los granos
    respuesta = cliente.get(api + "/inventario/materiales?categoria=GRANO", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Todos son granos
    assert all(material["categoria"] == "GRANO" for material in respuesta.json())
    # Pido los que están en estado crítico
    respuesta = cliente.get(api + "/inventario/materiales?estado=CRITICO", headers=cabecera_encargado)
    # Todos están críticos
    assert all(material["estado_stock"] == "CRITICO" for material in respuesta.json())
    # Busco el arroz por su código de barras
    respuesta = cliente.get(api + "/inventario/materiales?buscar=7702001000011", headers=cabecera_encargado)
    # Sale el arroz
    assert respuesta.json()[0]["nombre"] == "Arroz blanco"


# Prueba: actualizar un material (el stock no se cambia por aquí)
def prueba_actualizar_material():
    # Creo un material con 10 de stock
    material = crear_material_prueba(10)
    # Le cambio el nombre, el costo y el mínimo, y le mando un stock
    respuesta = cliente.put(api + "/inventario/materiales/" + str(material["id"]), json={"nombre": "Material cambiado", "costo_unitario": 2500, "stock_minimo": 20, "stock": 999}, headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Quedaron los datos nuevos
    assert respuesta.json()["nombre"] == "Material cambiado"
    assert respuesta.json()["costo_unitario"] == 2500
    # El stock no cambió (solo cambia con movimientos)
    assert respuesta.json()["stock"] == 10
    # Con mínimo 20 y stock 10 quedó crítico
    assert respuesta.json()["estado_stock"] == "CRITICO"
    # Una categoría que no existe responde 400
    assert cliente.put(api + "/inventario/materiales/" + str(material["id"]), json={"categoria": "DULCE"}, headers=cabecera_encargado).status_code == 400
    # Una fecha de vencimiento pasada responde 400
    assert cliente.put(api + "/inventario/materiales/" + str(material["id"]), json={"fecha_vencimiento": "2020-01-01"}, headers=cabecera_encargado).status_code == 400


# Prueba: las reglas al crear materiales
def prueba_reglas_al_crear_material():
    # Datos de un material
    datos = {"codigo_barras": "77" + numero_al_azar(), "nombre": "Material", "categoria": "GRANO", "unidad_medida": "KG", "costo_unitario": 1000}
    # Un código de barras con letras responde 400
    assert cliente.post(api + "/inventario/materiales", json={**datos, "codigo_barras": "77ABC1234567"}, headers=cabecera_encargado).status_code == 400
    # Una unidad que no existe responde 400
    assert cliente.post(api + "/inventario/materiales", json={**datos, "unidad_medida": "LB"}, headers=cabecera_encargado).status_code == 400
    # Un costo de 0 responde 422
    assert cliente.post(api + "/inventario/materiales", json={**datos, "costo_unitario": 0}, headers=cabecera_encargado).status_code == 422


# Prueba: eliminar un material sin historial lo borra y con historial lo desactiva
def prueba_eliminar_materiales():
    # Creo un material sin stock (no tiene movimientos)
    sin_historial = crear_material_prueba(0)
    # Lo elimino
    respuesta = cliente.delete(api + "/inventario/materiales/" + str(sin_historial["id"]), headers=cabecera_encargado)
    # Se borra
    assert respuesta.json()["mensaje"] == "El material se eliminó"
    # Ya no existe
    assert cliente.get(api + "/inventario/materiales/" + str(sin_historial["id"]), headers=cabecera_encargado).status_code == 404
    # Creo un material con stock (tiene la entrada inicial)
    con_historial = crear_material_prueba(5)
    # Lo elimino
    respuesta = cliente.delete(api + "/inventario/materiales/" + str(con_historial["id"]), headers=cabecera_encargado)
    # Solo se desactiva
    assert "desactivó" in respuesta.json()["mensaje"]
    # Eliminarlo otra vez responde 400
    assert cliente.delete(api + "/inventario/materiales/" + str(con_historial["id"]), headers=cabecera_encargado).status_code == 400
    # A un material inactivo no se le hacen movimientos
    respuesta = cliente.post(api + "/inventario/movimientos", json={"material_id": con_historial["id"], "tipo": "ENTRADA", "cantidad": 1, "concepto": "Prueba"}, headers=cabecera_encargado)
    assert respuesta.status_code == 400


# Prueba: una entrada sube el stock y queda en el kardex
def prueba_entrada_de_inventario():
    # Creo un material con 10
    material = crear_material_prueba(10)
    # Registro una entrada de 5
    respuesta = cliente.post(api + "/inventario/movimientos", json={"material_id": material["id"], "tipo": "ENTRADA", "cantidad": 5, "concepto": "Compra"}, headers=cabecera_encargado)
    # Tiene que responder 201
    assert respuesta.status_code == 201
    # Quedaron 15
    assert respuesta.json()["saldo"] == 15
    # El responsable es la encargada
    assert respuesta.json()["responsable"] == "Marta Lucía Rojas"
    # El kardex del material tiene 2 movimientos (el inicial y este)
    kardex = cliente.get(api + "/inventario/kardex?material_id=" + str(material["id"]), headers=cabecera_encargado).json()
    assert len(kardex) == 2
    # El más nuevo sale primero
    assert kardex[0]["entrada"] == 5


# Prueba: los errores al registrar movimientos y el filtro del kardex
def prueba_movimientos_con_errores_y_filtro_del_kardex():
    # Un tipo que no existe responde 400
    assert cliente.post(api + "/inventario/movimientos", json={"material_id": 1, "tipo": "REGALO", "cantidad": 1, "concepto": "Prueba"}, headers=cabecera_encargado).status_code == 400
    # Un material que no existe responde 404
    assert cliente.post(api + "/inventario/movimientos", json={"material_id": 999999, "tipo": "ENTRADA", "cantidad": 1, "concepto": "Prueba"}, headers=cabecera_encargado).status_code == 404
    # Filtro el kardex por mermas
    respuesta = cliente.get(api + "/inventario/kardex?tipo=MERMA", headers=cabecera_encargado)
    # Hay mermas en los datos de prueba
    assert len(respuesta.json()) >= 1
    # Todas son mermas
    assert all(movimiento["tipo"] == "MERMA" for movimiento in respuesta.json())


# ---------- Recetas ----------

# Prueba: la lista de recetas con su costo
def prueba_listar_recetas():
    # Pido las recetas que tienen pollo
    respuesta = cliente.get(api + "/recetas?buscar=pollo", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Hay por lo menos una
    assert len(respuesta.json()) >= 1
    # Todas tienen pollo en el nombre y traen el costo
    for receta in respuesta.json():
        assert "pollo" in receta["nombre"].lower()
        assert "costo_produccion" in receta
    # Un aprendiz no puede ver las recetas
    assert cliente.get(api + "/recetas", headers=cabecera_aprendiz).status_code == 403


# Prueba: las reglas al crear y actualizar recetas
def prueba_reglas_de_recetas():
    # Un material que no existe responde 404
    datos = {"nombre": "Receta " + numero_al_azar(), "precio_venta": 5000, "ingredientes": [{"material_id": 999999, "cantidad": 1}]}
    assert cliente.post(api + "/recetas", json=datos, headers=cabecera_encargado).status_code == 404
    # Una receta sin ingredientes responde 422
    assert cliente.post(api + "/recetas", json={**datos, "ingredientes": []}, headers=cabecera_encargado).status_code == 422
    # Un nombre repetido (sin importar mayúsculas) responde 409
    assert cliente.post(api + "/recetas", json={**datos, "nombre": "FRIJOLADA", "ingredientes": [{"material_id": 1, "cantidad": 1}]}, headers=cabecera_encargado).status_code == 409
    # Creo una receta
    receta = cliente.post(api + "/recetas", json={**datos, "ingredientes": [{"material_id": 1, "cantidad": 1}]}, headers=cabecera_encargado).json()
    # Cambiarle el nombre por uno que ya existe responde 409
    assert cliente.put(api + "/recetas/" + str(receta["id"]), json={"nombre": "Frijolada"}, headers=cabecera_encargado).status_code == 409
    # La desactivo
    respuesta = cliente.put(api + "/recetas/" + str(receta["id"]), json={"activo": False}, headers=cabecera_encargado)
    assert respuesta.json()["activo"] == False
    # Sale en la lista de inactivas
    inactivas = cliente.get(api + "/recetas?activo=false&buscar=" + datos["nombre"], headers=cabecera_encargado).json()
    assert receta["id"] in [r["id"] for r in inactivas]
    # Una receta que no existe responde 404
    assert cliente.put(api + "/recetas/999999", json={"precio_venta": 1000}, headers=cabecera_encargado).status_code == 404
    assert cliente.delete(api + "/recetas/999999", headers=cabecera_encargado).status_code == 404


# ---------- Sugerencias ----------

# Prueba: el buzón filtrado por estado y las reglas de las sugerencias
def prueba_buzon_por_estado():
    # El invitado manda una sugerencia
    respuesta = cliente.post(api + "/sugerencias", json={"asunto": "Prueba invitado", "mensaje": "Mensaje del invitado"}, headers=cabecera_invitado)
    # Tiene que responder 201
    assert respuesta.status_code == 201
    # Pido solo las pendientes
    respuesta = cliente.get(api + "/sugerencias?estado=PENDIENTE", headers=cabecera_encargado)
    # Todas están pendientes
    assert all(sugerencia["estado"] == "PENDIENTE" for sugerencia in respuesta.json()["sugerencias"])
    # Un asunto muy corto responde 422
    assert cliente.post(api + "/sugerencias", json={"asunto": "Ho", "mensaje": "Mensaje"}, headers=cabecera_invitado).status_code == 422
    # Atender una sugerencia que no existe responde 404
    assert cliente.patch(api + "/sugerencias/999999/atender", json={"respuesta": "Hola"}, headers=cabecera_encargado).status_code == 404
    # Un aprendiz no puede ver el buzón
    assert cliente.get(api + "/sugerencias", headers=cabecera_aprendiz).status_code == 403
    # Un aprendiz no puede atender
    assert cliente.patch(api + "/sugerencias/1/atender", json={"respuesta": "Hola"}, headers=cabecera_aprendiz).status_code == 403


# ---------- Reportes ----------

# Prueba: el reporte de ventas por día, semana y año con los totales cuadrados
def prueba_reporte_por_periodo():
    # Pido el reporte de hoy
    respuesta = cliente.get(api + "/reportes/ventas?periodo=dia", headers=cabecera_encargado)
    # Tiene que responder 200
    assert respuesta.status_code == 200
    # Desde y hasta son hoy
    assert respuesta.json()["desde"] == respuesta.json()["hasta"] == str(date.today())
    # Pido el reporte de una semana
    respuesta = cliente.get(api + "/reportes/ventas?periodo=semana&fecha=2026-12-03", headers=cabecera_encargado)
    # Va de lunes a domingo
    assert respuesta.json()["desde"] == "2026-11-30"
    assert respuesta.json()["hasta"] == "2026-12-06"
    # Pido el reporte del año
    reporte = cliente.get(api + "/reportes/ventas?periodo=anio", headers=cabecera_encargado).json()
    # Los almuerzos por día suman el total
    assert sum(dia["almuerzos"] for dia in reporte["por_dia"]) == reporte["total_almuerzos"]
    # Los ingresos por tipo suman el total
    assert sum(tipo["ingresos"] for tipo in reporte["por_tipo"].values()) == reporte["total_ingresos"]
    # Salen los 4 tipos de cliente
    assert sorted(reporte["por_tipo"].keys()) == ["APRENDIZ", "BENEFICIARIO", "INSTRUCTOR", "INVITADO"]
    # Un aprendiz no puede ver los reportes
    assert cliente.get(api + "/reportes/ventas", headers=cabecera_aprendiz).status_code == 403


# Prueba: los indicadores coinciden con el buzón y la cartera
def prueba_indicadores_cuadran():
    # Pido los indicadores
    indicadores = cliente.get(api + "/reportes/indicadores", headers=cabecera_encargado).json()
    # Pido el buzón
    buzon = cliente.get(api + "/sugerencias", headers=cabecera_encargado).json()
    # Las sugerencias pendientes son las mismas
    assert indicadores["sugerencias_pendientes"] == buzon["contadores"]["pendientes"]
    # Pido la cartera
    cartera = cliente.get(api + "/cartera", headers=cabecera_encargado).json()
    # Los instructores con deuda son los mismos
    assert indicadores["instructores_con_deuda"] == cartera["resumen"]["total_deudores"]
    # Un instructor no puede ver los indicadores
    assert cliente.get(api + "/reportes/indicadores", headers=cabecera_instructor).status_code == 403
