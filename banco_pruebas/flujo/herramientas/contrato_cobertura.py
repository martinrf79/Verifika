"""LA TABLA DE COBERTURA DEL CONTRATO CERRADO, 2-dic-2026. Orden de Martin, punto 1 del curso de accion.

La pregunta que contesta: ¿alcanza un idioma cerrado de operaciones, sacado de la fuente, para expresar todo lo que piden
los clientes, incluidas la condicion, la compatibilidad y las preguntas que mezclan rubros? Cada cosa que pide cada
mensaje, no solo las lineas del oro, se escribe a mano como una operacion del contrato. Lo que no se puede escribir queda
como HUECO, con el motivo. Sin modelo y sin embeddings.

Los mensajes: los 54 de `navegante74` y los 66 reales de las 80 preguntas nuevas, `luna_lotes.mensajes`.

EL CONTRATO. Cada campo es cerrado: sale del indice de la tienda, de la lista de temas de la FAQ, del padron de
localidades o de una lista fija. Nada que el codigo tenga que interpretar.

  producto   buscar(rubro, filtros, orden, nombre)   rubro y columnas del indice; nombre: el modelo que nombro el cliente
             filtro: (campo, es | no_es | entre | igual_a, valor), con el valor del indice del rubro
  condicion  filtro sobre una columna; evaluar(sobre, campo, comparacion, valor): el codigo dice si o no
             no_confirmable(lo pedido): lo que no es columna de la fuente
  relacion   compatibles(ref, rubro); filtro igual_a(ref, campo): "de la misma marca que el mouse";
             equipo(rubro, provee): lo que va con un equipo del cliente, dicho con valores de conecta_por o plataformas;
             comparar(refs, campo, mayor | menor); leer(ref, campos): un dato de la fila
  pedido     cuentas(renglones, pago, tope): un producto, una cantidad y un solo destino por renglon; medios de la FAQ
  tienda     faq(temas): temas de la lista; contar(rubro, agrupar, filtros)
  sin operacion: preguntar(motivo) si es ambiguo; hueco(motivo) si el contrato no lo puede expresar.

Una ref es ("item", n): el producto que resolvio el pedido n del mismo mensaje. Eso es el plan del turno: lo que depende de
otra cosa la nombra, y el codigo resuelve en orden.

    python3 banco_pruebas/flujo/herramientas/contrato_cobertura.py [--ver]
"""
import collections, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "..", ".."))
import agente as A  # noqa: E402
import buscador as B  # noqa: E402
import otras as O  # noqa: E402

TEMAS = sorted(O._POR_TEMA)
MEDIOS = ["transferencia", "mercado pago", "visa", "mastercard", "american express"]
COMPARACIONES = ["<", "<=", ">", ">=", "=", "contiene"]
NIVELES = ["producto", "condicion", "relacion", "pedido", "tienda"]


# ---------------------------------------------------------------- las operaciones

def f(campo, valor):
    return (campo, "es", valor)


def fno(campo, valor):
    return (campo, "no_es", valor)


def fr(campo, mn=None, mx=None):
    return (campo, "entre", (mn, mx))


def figual(campo, n):
    return (campo, "igual_a", ("item", n))


def item(n):
    return ("item", n)


def buscar(rubro, *filtros, orden=None, nombre=""):
    return ("buscar", {"rubro": rubro, "filtros": list(filtros), "orden": orden, "nombre": nombre})


BARATO, CARO = ("precio", "asc"), ("precio", "desc")


def leer(ref, *campos):
    return ("leer", {"ref": ref, "campos": list(campos)})


def compatibles(ref, rubro):
    return ("compatibles", {"ref": ref, "rubro": rubro})


def equipo(rubro, columna, *valores):
    return ("equipo", {"rubro": rubro, "columna": columna, "valores": list(valores)})


def evaluar(sobre, campo, comp, valor):
    return ("evaluar", {"sobre": sobre, "campo": campo, "comp": comp, "valor": valor})


def comparar(refs, campo, sentido):
    return ("comparar", {"refs": refs, "campo": campo, "sentido": sentido})


def no_confirmable(que):
    return ("no_confirmable", {"que": que})


def faq(*temas):
    return ("faq", {"temas": list(temas)})


def contar(rubro="", agrupar="", *filtros):
    return ("contar", {"rubro": rubro, "agrupar": agrupar, "filtros": list(filtros)})


def ren(ref, cantidad, destino=""):
    return {"ref": ref, "cantidad": cantidad, "destino": destino}


def cuentas(renglones, pago=(), tope=None):
    return ("cuentas", {"renglones": list(renglones), "pago": list(pago), "tope": tope})


def preguntar(motivo):
    return ("preguntar", {"motivo": motivo})


def hueco(motivo):
    return ("hueco", {"motivo": motivo})


FUERA = ""  # buscar en toda la tienda: la evidencia de que no se vende la da `no_vende` o el total cero

# ---------------------------------------------------------------- la tabla: (clave, n, nivel, lo que pide, operacion)
# n es el numero del pedido dentro del mensaje, para las refs. Las 54 primero, despues las nuevas.

T = []


def P(clave, n, nivel, tramo, op):
    T.append((clave, n, nivel, tramo, op))


# C21
P("C21|0", 1, "producto", "un G305 negro", buscar("mouse", f("color", "Negro"), nombre="G305"))
P("C21|0", 2, "producto", "un K120 negro", buscar("teclado", f("color", "Negro"), nombre="K120"))

# D001
P("D001|0", 1, "producto", "procesador ryzen 5 o algo parecido de intel", buscar("procesador", nombre="ryzen 5"))
P("D001|0", 1, "condicion", "que no sea muy viejo", no_confirmable("antiguedad del modelo"))
P("D001|0", 2, "producto", "una placa de video", buscar("placa de video"))
P("D001|0", 2, "condicion", "que le de para 1080p a 144 fps", no_confirmable("rendimiento en fps"))
P("D001|0", 3, "producto", "16 de ram", buscar("memoria ram", fr("capacidad_gb", 16, 16)))
P("D001|0", 3, "condicion", "mejor si son 2 de 8", buscar("memoria ram", fr("capacidad_gb", 8, 8)))
P("D001|0", 3, "relacion", "la ram que vaya con el procesador", hueco(
    "procesador y memoria no se conectan directo: van por la motherboard, que el cliente no pidio; "
    "compatibles(procesador, memoria ram) no tiene par en la fuente"))
P("D001|0", 4, "producto", "un ssd de 1tb", buscar("ssd", fr("capacidad_gb", 1000, 1000)))
P("D001|0", 5, "relacion", "si en su gabinete sentey viejo entra una placa larga",
  no_confirmable("largo que admite el gabinete del cliente; la fuente da las dimensiones de la placa, no las del gabinete"))
P("D001|0", 6, "pedido", "900 lucas en total, envio a Villa Maria Cordoba",
  cuentas([ren(item(1), 1, "Villa Maria"), ren(item(2), 1, "Villa Maria"), ren(item(3), 1, "Villa Maria"),
           ren(item(4), 1, "Villa Maria")], tope=900000))
P("D001|0", 7, "tienda", "pagar en cuotas sin interes", faq("cuotas"))
P("D001|0", 8, "tienda", "son compatibles las piezas", faq("compatibilidad"))

# D002
P("D002|0", 1, "producto", "3 mouse logitech m170, 2 negros", buscar("mouse", f("color", "Negro"), nombre="Logitech M170"))
P("D002|0", 2, "condicion", "y uno gris si hay", buscar("mouse", f("color", "Gris"), nombre="Logitech M170"))
P("D002|0", 3, "producto", "3 teclados con cable, el mas barato",
  buscar("teclado", f("conexion", "con cable USB"), orden=BARATO))
P("D002|0", 4, "relacion", "el de la jefa inalambrico, de la misma marca que el mouse",
  buscar("teclado", f("conexion", "inalambrico"), figual("marca", 1)))
P("D002|0", 5, "pedido", "todo a la misma direccion en Lanus",
  cuentas([ren(item(1), 2, "Lanus"), ren(item(2), 1, "Lanus"), ren(item(3), 2, "Lanus"), ren(item(4), 1, "Lanus")]))
P("D002|0", 6, "tienda", "factura a", faq("factura"))

# D003
P("D003|0", 1, "producto", "el monitor lg 27 de 165hz, no el de 24",
  buscar("monitor", f("marca", "LG"), fr("pulgadas", 27, 27), fr("hz", 165, 165)))
P("D003|0", 2, "producto", "una base doble para monitores", buscar(FUERA, nombre="base doble para monitores"))
P("D003|0", 3, "producto", "un cable displayport", buscar(FUERA, nombre="cable displayport"))
P("D003|0", 4, "relacion", "si con hdmi llega a los 165", leer(item(1), "conecta_por", "puertos", "nota"))

# D004
P("D004|0", 1, "producto", "la notebook lenovo ideapad 3 con ryzen 7", buscar("notebook", nombre="Lenovo IdeaPad 3 Ryzen 7"))
P("D004|0", 1, "condicion", "si le puedo agregar mas ram", leer(item(1), "ram_ampliable"))
P("D004|0", 1, "condicion", "si viene con windows", leer(item(1), "plataformas", "nota"))
P("D004|0", 2, "producto", "una mochila para notebook de 15.6", buscar(FUERA, nombre="mochila para notebook"))
P("D004|0", 3, "producto", "un mouse inalambrico", buscar("mouse", f("conexion", "inalambrico")))
P("D004|0", 3, "condicion", "chiquito", leer(item(3), "dimensiones"))
P("D004|0", 3, "condicion", "que no haga ruido al hacer click", no_confirmable("ruido del click"))

# D005
P("D005|0", 1, "producto", "auris para la play 5 con microfono, como 60 lucas",
  buscar("auriculares", f("plataformas", "ps5"), f("microfono", "si"), fr("precio", None, 60000)))
P("D005|0", 2, "producto", "in ear bluetooth para correr, hasta 40",
  buscar("auriculares", f("bluetooth", "si"), fr("precio", None, 40000), nombre="in ear"))
P("D005|0", 2, "condicion", "que no se caigan y aguanten la transpiracion", no_confirmable("ajuste y resistencia al sudor"))
P("D005|0", 3, "tienda", "se pueden envolver", faq("envoltorio_regalo"))

# D006
P("D006|0", 1, "relacion", "que me conviene cambiar primero, la placa o la ram",
  preguntar("pide un consejo de rendimiento que la fuente no trae; se ofrece lo que va con su equipo"))
P("D006|0", 2, "producto", "una 3060", buscar("placa de video", nombre="RTX 3060"))
P("D006|0", 3, "relacion", "ram para su equipo ddr4", equipo("memoria ram", "conecta_por", "ranura_ddr4"))
P("D006|0", 4, "relacion", "si con la fuente de 500w generica le alcanza",
  evaluar(item(2), "fuente_recomendada_w", "<=", 500))
P("D006|0", 5, "relacion", "la placa que va en su mother asus prime a320m",
  hueco("la mother del cliente no esta en la fuente: que la A320M es socket AM4 y PCIe lo sabe el modelo, no la tienda; "
        "equipo() lo puede expresar con valores cerrados, pero el dato de entrada es conocimiento del modelo"))
P("D006|0", 6, "tienda", "compatibilidad", faq("compatibilidad"))

# D007
P("D007|0", 1, "producto", "un cargador para notebook hp de 65w punta azul",
  buscar("cargador", f("plataformas", "notebook"), fr("potencia_w", 65, 65), nombre="hp punta azul"))
P("D007|0", 1, "relacion", "o el que sea compatible con la hp 240 g8",
  hueco("la notebook del cliente no esta en la fuente y la punta del cargador no es columna"))
P("D007|0", 2, "producto", "un pendrive de 64 usb 3", buscar("almacenamiento externo", fr("capacidad_gb", 64, 64)))
P("D007|0", 2, "condicion", "que sea rapido", no_confirmable("velocidad de transferencia"))
P("D007|0", 3, "producto", "una funda para tablet samsung a8", buscar(FUERA, nombre="funda para tablet"))
P("D007|0", 4, "tienda", "urgente para hoy, retirar por el local", faq("envio_urgente", "retiro_local"))

# D008
P("D008|0", 1, "producto", "el teclado redragon kumara", buscar("teclado", f("marca", "Redragon"), nombre="Kumara"))
P("D008|0", 2, "producto", "el kumara pro con wireless",
  buscar("teclado", f("marca", "Redragon"), f("conexion", "inalambrico"), nombre="Kumara Pro"))
P("D008|0", 3, "relacion", "cual es la diferencia aparte del cable", comparar([item(1), item(2)], "todas", ""))
P("D008|0", 3, "condicion", "vale la pena la diferencia de plata", no_confirmable("si vale la pena, es una opinion"))
P("D008|0", 4, "producto", "switches de repuesto para ese teclado", buscar(FUERA, nombre="switches de repuesto"))
P("D008|0", 5, "producto", "keycaps blancas que le queden", buscar(FUERA, nombre="keycaps"))

# D009
P("D009|0", 1, "producto", "20 auriculares con microfono usb",
  buscar("auriculares", f("microfono", "si"), f("conecta_por", "puerto_usb_a")))
P("D009|0", 2, "producto", "20 webcams basicas", buscar("webcam", orden=BARATO))
P("D009|0", 3, "producto", "2 proyectores", buscar(FUERA, nombre="proyector"))
P("D009|0", 4, "pedido", "cotizacion, pagan por transferencia",
  cuentas([ren(item(1), 20, "San Isidro"), ren(item(2), 20, "San Isidro")], pago=[("transferencia", 100)]))
P("D009|0", 5, "tienda", "factura a nombre de la institucion, plazo de entrega a san isidro", faq("factura", "plazo_envio"))

# D010
P("D010|0", 1, "producto", "el adaptador inalambrico oficial de xbox", buscar(FUERA, nombre="adaptador inalambrico xbox"))
P("D010|0", 2, "producto", "otro joystick igual en blanco", buscar(FUERA, nombre="joystick xbox"))
P("D010|0", 3, "producto", "una bateria recargable para cada uno", buscar(FUERA, nombre="bateria recargable joystick"))

# D011
P("D011|0", 1, "producto", "precio de la rtx 4070 super", buscar("placa de video", nombre="RTX 4070 Super"))
P("D011|0", 2, "producto", "y de la rx 7800 xt", buscar("placa de video", nombre="RX 7800 XT"))
P("D011|0", 3, "condicion", "cual rinde mejor en 1440p con ray tracing", no_confirmable("rendimiento en juegos"))
P("D011|0", 4, "relacion", "si la 4070 super entra en un gabinete mini itx nr200",
  hueco("el gabinete del cliente no esta en la fuente y la fuente no declara formato mini itx; "
        "se puede leer(dimensiones) de la placa pero no comparar con nada"))
P("D011|0", 5, "producto", "una fuente sfx de 750",
  buscar("fuente", fr("potencia_w", 750, 750), nombre="sfx"))
P("D011|0", 5, "relacion", "que vaya con cualquiera de las dos",
  evaluar(item(1), "fuente_recomendada_w", "<=", ("item", 5, "potencia_w")))
P("D011|0", 6, "tienda", "compatibilidad", faq("compatibilidad"))

# D012
P("D012|0", 1, "producto", "un microfono", buscar("microfono"))
P("D012|0", 1, "condicion", "que no agarre el ruido del teclado", no_confirmable("rechazo de ruido"))
P("D012|0", 2, "producto", "una camara", buscar("webcam"))
P("D012|0", 2, "condicion", "que se vea bien con poca luz", no_confirmable("imagen con poca luz"))
P("D012|0", 3, "producto", "un aro de luz", buscar(FUERA, nombre="aro de luz"))
P("D012|0", 4, "producto", "una capturadora", buscar(FUERA, nombre="capturadora"))
P("D012|0", 5, "producto", "el brazo para el microfono", buscar(FUERA, nombre="brazo para microfono"))
P("D012|0", 6, "pedido", "presupuesto 500 mil, si se pasa un poco no pasa nada",
  cuentas([ren(item(1), 1), ren(item(2), 1)], tope=500000))

# D013
P("D013|0", 1, "producto", "sillas gamer", buscar("silla gamer"))
P("D013|0", 1, "condicion", "que aguanten 120 kilos o mas", no_confirmable("peso que soporta"))
P("D013|0", 1, "condicion", "que sean anchas", leer(item(1), "dimensiones"))
P("D013|0", 2, "producto", "un escritorio en L", buscar(FUERA, nombre="escritorio en L"))
P("D013|0", 3, "producto", "un apoya pies", buscar(FUERA, nombre="apoya pies"))
P("D013|0", 4, "pedido", "cuanto sale el envio a mar del plata", cuentas([ren(item(1), 1, "Mar del Plata")]))
P("D013|0", 5, "relacion", "si lo arman o viene desarmado", leer(item(1), "contenido_caja"))
P("D013|0", 6, "tienda", "costo del envio", faq("costo_envio"))

# D014
P("D014|0", 1, "producto", "impresora multifuncion por wifi",
  buscar("impresora", f("extra", "multifuncion"), f("wifi", "si, wifi integrado")))
P("D014|0", 1, "condicion", "que imprima fotos a color y escanee, de sistema continuo",
  buscar("impresora", f("extra", "multifuncion"), nombre="sistema continuo"))
P("D014|0", 1, "relacion", "que se pueda imprimir desde el celular", buscar("impresora", f("plataformas", "android")))
P("D014|0", 2, "producto", "tinta de repuesto", buscar(FUERA, nombre="tinta de repuesto"))
P("D014|0", 3, "producto", "papel fotografico a4", buscar(FUERA, nombre="papel fotografico"))

# D015
P("D015|0", 1, "producto", "la asus tuf gaming f15 con la rtx 4050", buscar("notebook", nombre="Asus TUF Gaming F15 RTX 4050"))
P("D015|0", 1, "condicion", "si esta en stock en la de 16 de ram o solo en la de 8",
  buscar("notebook", fr("ram_gb", 16, 16), nombre="TUF Gaming F15"))
P("D015|0", 2, "relacion", "agregarle otra memoria igual", leer(item(1), "ram_ampliable", "ram"))
P("D015|0", 3, "tienda", "si la instalan, si pierdo la garantia por abrirla", faq("garantia", "soporte_configuracion"))

# D016
P("D016|0", 1, "producto", "un dock o un hub usb c", buscar(FUERA, nombre="dock hub usb c"))
P("D016|0", 2, "producto", "un teclado inalambrico con receptor", buscar("teclado", f("conecta_por", "receptor_usb")))
P("D016|0", 3, "relacion", "y mouse que funcionen con el mismo receptor",
  buscar("mouse", f("conecta_por", "receptor_usb"), figual("marca", 2)))
P("D016|0", 3, "condicion", "un solo receptor para los dos", no_confirmable("receptor unificado: no es columna"))
P("D016|0", 4, "tienda", "conectar el monitor por usb c", faq("compatibilidad"))

# D017
P("D017|0", 1, "producto", "una tablet, lo mas economico", buscar("tablet", orden=BARATO))
P("D017|0", 1, "condicion", "pantalla grande y facil de usar", leer(item(1), "dimensiones"))
P("D017|0", 2, "producto", "una funda con soporte", buscar(FUERA, nombre="funda con soporte"))
P("D017|0", 3, "producto", "auriculares con cable comunes, lo mas economico",
  buscar("auriculares", f("conecta_por", "jack_35"), orden=BARATO))

# D018
P("D018|0", 1, "producto", "el ssd kingston nv2 de 500", buscar("ssd", nombre="Kingston NV2 500GB"))
P("D018|0", 2, "producto", "y el de 1tb", buscar("ssd", nombre="Kingston NV2 1TB"))
P("D018|0", 3, "tienda", "si compro 2 de 1tb me hacen precio", faq("mayoristas"))
P("D018|0", 4, "relacion", "si les entran a una ps5", leer(item(2), "plataformas"))
P("D018|0", 4, "condicion", "o necesitan disipador", no_confirmable("disipador para la ps5"))
P("D018|0", 5, "producto", "un disco externo de 2tb", buscar("almacenamiento externo", fr("capacidad_gb", 2000, 2000)))
P("D018|0", 5, "condicion", "resistente a golpes", buscar("almacenamiento externo", fr("capacidad_gb", 2000, 2000),
                                                       nombre="resistente a golpes"))
P("D018|0", 6, "tienda", "compatibilidad", faq("compatibilidad"))

# D019
P("D019|0", 1, "producto", "un mouse vertical para zurdo", buscar("mouse", nombre="vertical zurdo"))
P("D019|0", 1, "condicion", "si no hay zurdo, uno ambidiestro ergonomico", buscar("mouse", nombre="ambidiestro ergonomico"))
P("D019|0", 2, "producto", "un pad con apoya muneca de gel", buscar(FUERA, nombre="pad apoya muneca"))
P("D019|0", 3, "producto", "un teclado ergonomico partido", buscar("teclado", nombre="ergonomico partido"))

# D020
P("D020|0", 1, "producto", "un router wifi 6", buscar("router", f("wifi", "WiFi 6 AX3000")))
P("D020|0", 1, "condicion", "wifi 6, cualquiera de las variantes", buscar("router", f("wifi", "WiFi 6")))
P("D020|0", 2, "producto", "otro wifi 6 mas basico", buscar("router", f("wifi", "WiFi 6 AX1800"), orden=BARATO))
P("D020|0", 3, "producto", "un repetidor o mesh", buscar("router", nombre="mesh repetidor"))
P("D020|0", 4, "producto", "cables de red cat 6 de 10 metros", buscar(FUERA, nombre="cable de red cat 6"))

# D021
P("D021|0", 1, "producto", "la play 5 slim digital o la de lectora", buscar(FUERA, nombre="play 5 slim"))
P("D021|0", 1, "condicion", "cual me conviene si no tengo juegos fisicos", no_confirmable("producto que no se vende"))
P("D021|0", 2, "producto", "un combo con un segundo joystick", buscar(FUERA, nombre="joystick ps5"))
P("D021|0", 3, "producto", "el fc 25", buscar(FUERA, nombre="juego fc 25"))
P("D021|0", 4, "tienda", "si sale mas barato en efectivo en el local que con tarjeta en cuotas",
  faq("formas_pago", "descuento_transferencia"))

# D022
P("D022|0", 1, "producto", "un adaptador de 12 pines", buscar(FUERA, nombre="adaptador 12 pines"))
P("D022|0", 2, "producto", "una fuente atx 3.0", buscar("fuente", nombre="ATX 3.0"))
P("D022|0", 3, "tienda", "me toman la que tengo", faq("usados", "cambios"))
P("D022|0", 4, "producto", "pasta termica buena", buscar(FUERA, nombre="pasta termica"))

# D023
P("D023|0", 1, "producto", "notebook, pc de escritorio o tablet para un chico de 8",
  preguntar("pide que la tienda elija la clase de producto; se pregunta el uso o se ofrecen las dos clases que vende"))
P("D023|0", 1, "condicion", "que no se rompa facil y tenga control parental", no_confirmable("resistencia y control parental"))
P("D023|0", 2, "pedido", "unos 600 mil con todo incluido", cuentas([ren(item(1), 1)], tope=600000))
P("D023|0", 3, "tienda", "que me recomiendan", faq("asesoramiento"))

# D024
P("D024|0", 1, "producto", "2 parlantes para la pc con subwoofer que suenen fuerte",
  buscar("parlante", nombre="subwoofer 2.1"))
P("D024|0", 1, "condicion", "que suenen fuerte", buscar("parlante", orden=("potencia_w", "desc")))
P("D024|0", 2, "producto", "un parlante bluetooth portatil resistente al agua",
  buscar("parlante", f("bluetooth", "si"), f("resistencia_agua", "si")))
P("D024|0", 3, "producto", "el jbl flip", buscar("parlante", nombre="JBL Flip"))
P("D024|0", 4, "producto", "o el charge", buscar("parlante", nombre="JBL Charge"))
P("D024|0", 5, "relacion", "cual tiene mas bateria", comparar([item(3), item(4)], "bateria", "mayor"))
P("D024|0", 6, "relacion", "si el de la pc se conecta por bluetooth al celular", leer(item(1), "bluetooth", "conecta_por"))

# D025
P("D025|0", 1, "producto", "una camara de seguridad wifi para el patio", buscar(FUERA, nombre="camara de seguridad"))
P("D025|0", 2, "producto", "otra para adentro que se mueva", buscar(FUERA, nombre="camara de seguridad motorizada"))
P("D025|0", 3, "producto", "tarjeta micro sd de 128 para las dos", buscar(FUERA, nombre="tarjeta micro sd"))

# D026
P("D026|0", 1, "producto", "el monitor gamer de 24 de 180hz ips",
  buscar("monitor", fr("pulgadas", 24, 24), fr("hz", 180, 180), f("panel", "IPS")))
P("D026|0", 2, "producto", "un soporte de pared para ese monitor", buscar(FUERA, nombre="soporte de pared monitor"))
P("D026|0", 3, "relacion", "si le anda el g-sync con su rtx 3060 o es solo freesync",
  leer(item(1), "extra", "nota"))
P("D026|0", 4, "condicion", "si tiene parlantes incluidos", leer(item(1), "extra", "contenido_caja"))
P("D026|0", 5, "tienda", "compatibilidad", faq("compatibilidad"))

# D027
P("D027|0", 1, "tienda", "mi pc no da video, ustedes revisan equipos", faq("soporte_configuracion"))
P("D027|0", 2, "producto", "2 de 8 ddr4 3200", buscar("memoria ram", fr("capacidad_gb", 8, 8),
                                                     f("conecta_por", "ranura_ddr4"), nombre="3200"))
P("D027|0", 2, "relacion", "iguales a las hyperx fury que tengo", buscar("memoria ram", nombre="HyperX Fury DDR4 3200 8GB"))

# D028
P("D028|0", 1, "producto", "un mouse gamer bueno, hasta 80 lucas", buscar("mouse", fr("precio", None, 80000)))
P("D028|0", 2, "producto", "un mousepad grande con luces", buscar(FUERA, nombre="mousepad"))
P("D028|0", 3, "producto", "un headset, hasta 80 lucas", buscar("auriculares", f("microfono", "si"), fr("precio", None, 80000)))
P("D028|0", 4, "condicion", "lo que mas se vende", no_confirmable("ventas: la fuente no las trae"))
P("D028|0", 5, "tienda", "que lo envuelvan para regalo con una tarjeta", faq("envoltorio_regalo"))

# D029
P("D029|0", 1, "producto", "una ups que aguante 10 minutos", buscar(FUERA, nombre="ups"))
P("D029|0", 2, "producto", "una zapatilla con proteccion y usb", buscar(FUERA, nombre="zapatilla"))

# D030
P("D030|0", 1, "producto", "el kit de teclado y mouse logitech mk270", buscar("teclado", nombre="Logitech MK270"))
P("D030|0", 2, "producto", "5 mouse pads lisos", buscar(FUERA, nombre="mouse pad"))
P("D030|0", 3, "producto", "5 webcams logitech c270", buscar("webcam", nombre="Logitech C270"))
P("D030|0", 4, "pedido", "envio a microcentro caba", cuentas([ren(item(3), 5, "Microcentro CABA")]))
P("D030|0", 5, "tienda", "factura b, descuento por cantidad", faq("factura", "mayoristas"))

# D031
P("D031|0", 1, "producto", "un monitor de 27 4k", buscar("monitor", fr("pulgadas", 27, 27), nombre="4K"))
P("D031|0", 1, "relacion", "que se vea bien con la macbook air m1", buscar("monitor", f("plataformas", "macos")))
P("D031|0", 2, "producto", "un adaptador usb c a hdmi", buscar(FUERA, nombre="adaptador usb c hdmi"))
P("D031|0", 3, "producto", "un soporte para la notebook", buscar(FUERA, nombre="soporte para notebook"))
P("D031|0", 4, "tienda", "compatible con la mac", faq("compatibilidad"))

# D032
P("D032|0", 1, "producto", "un celular para mi vieja", buscar(FUERA, nombre="celular"))
P("D032|0", 2, "producto", "un protector de pantalla", buscar(FUERA, nombre="protector de pantalla"))
P("D032|0", 3, "producto", "una funda", buscar(FUERA, nombre="funda celular"))
P("D032|0", 4, "tienda", "si me lo configuran antes de mandarlo a junin", faq("soporte_configuracion"))

# D033
P("D033|0", 1, "producto", "dos pcs de escritorio para oficina", buscar(FUERA, nombre="pc de escritorio"))
P("D033|0", 2, "producto", "un monitor cada una", buscar("monitor", orden=BARATO))
P("D033|0", 3, "producto", "teclado", buscar("teclado", orden=BARATO))
P("D033|0", 4, "producto", "y mouse", buscar("mouse", orden=BARATO))
P("D033|0", 5, "producto", "una impresora laser blanco y negro en red",
  buscar("impresora", f("extra", "solo impresora, laser monocromatica"), f("wifi", "si, wifi integrado")))
P("D033|0", 6, "pedido", "hasta 1 millon y medio todo",
  cuentas([ren(item(2), 2), ren(item(3), 2), ren(item(4), 2), ren(item(5), 1)], tope=1500000))

# D034
P("D034|0", 1, "tienda", "cuanto me dan por mi rtx 2060 usada", faq("usados"))
P("D034|0", 2, "producto", "la 4060 ti de 16gb asus dual",
  buscar("placa de video", f("marca", "Asus"), fr("memoria_video_gb", 16, 16), nombre="RTX 4060 Ti"))
P("D034|0", 3, "producto", "la 4060 ti de 8", buscar("placa de video", fr("memoria_video_gb", 8, 8), nombre="RTX 4060 Ti"))
P("D034|0", 4, "condicion", "cual conviene para editar video y jugar", no_confirmable("rendimiento para editar"))

# D035
P("D035|0", 1, "producto", "los sony wh1000xm5", buscar("auriculares", nombre="Sony WH-1000XM5"))
P("D035|0", 1, "condicion", "si tienen cancelacion de ruido de verdad", leer(item(1), "cancelacion_ruido"))
P("D035|0", 2, "producto", "los xm4", buscar("auriculares", nombre="Sony WH-1000XM4"))
P("D035|0", 3, "relacion", "la diferencia entre los dos", comparar([item(1), item(2)], "todas", ""))
P("D035|0", 4, "producto", "un estuche rigido si no viene", buscar(FUERA, nombre="estuche rigido auriculares"))
P("D035|0", 4, "condicion", "si no viene", leer(item(1), "contenido_caja"))
P("D035|0", 5, "producto", "un adaptador para el avion de dos pines", buscar(FUERA, nombre="adaptador avion"))
P("D035|0", 6, "tienda", "especificaciones", faq("especificaciones"))

# D036
P("D036|0", 1, "producto", "una base refrigerante para notebook de 17", buscar("cooler", f("plataformas", "notebook")))
P("D036|0", 2, "producto", "pasta termica", buscar(FUERA, nombre="pasta termica"))
P("D036|0", 3, "producto", "un mouse gamer con cable", buscar("mouse", f("conexion", "con cable USB")))
P("D036|0", 4, "producto", "un pad grande", buscar(FUERA, nombre="mousepad grande"))

# D037
P("D037|0", 1, "producto", "un monitor 4k a 120hz de 32 o 43 pulgadas",
  buscar("monitor", fr("hz", 120, None), fr("pulgadas", 32, 43), nombre="4K"))
P("D037|0", 1, "relacion", "para la play 5 y la xbox series x", buscar("monitor", f("plataformas", "ps5"), f("plataformas", "xbox")))
P("D037|0", 1, "condicion", "2 hdmi 2.1", buscar("monitor", f("puertos", "2 HDMI 2.1")))
P("D037|0", 1, "condicion", "que tenga parlantes", leer(item(1), "extra"))
P("D037|0", 2, "producto", "si no tiene parlantes, una barra de sonido barata", buscar("parlante", orden=BARATO, nombre="barra de sonido"))

# D038
P("D038|0", 1, "producto", "una impresora termica de tickets", buscar("impresora", nombre="termica de tickets"))
P("D038|0", 2, "producto", "un lector de codigo de barras inalambrico", buscar(FUERA, nombre="lector de codigo de barras"))
P("D038|0", 3, "producto", "un cajon de dinero", buscar(FUERA, nombre="cajon de dinero"))
P("D038|0", 4, "producto", "una etiquetadora", buscar(FUERA, nombre="etiquetadora"))

# D039
P("D039|0", 1, "producto", "la rtx 5070", buscar("placa de video", nombre="RTX 5070"))
P("D039|0", 2, "tienda", "cuando les entra, dejar una sena", faq("reposicion_stock", "reservas"))
P("D039|0", 3, "tienda", "me prestan o alquilan, venden usadas, parte de pago", faq("usados"))
P("D039|0", 4, "producto", "una placa usada barata", buscar("placa de video", orden=BARATO))

# D040
P("D040|0", 1, "tienda", "monitor con pixel muerto, cambiarlo", faq("defectuoso", "cambios"))
P("D040|0", 2, "relacion", "o por el modelo de arriba pagando la diferencia",
  preguntar("cual monitor compro: la compra anterior no esta en el turno ni en la fuente"))
P("D040|0", 3, "producto", "un mouse logitech g305 negro", buscar("mouse", f("color", "Negro"), nombre="Logitech G305"))
P("D040|0", 4, "producto", "un cable hdmi de 3 metros", buscar(FUERA, nombre="cable hdmi"))

# K07
P("K07|0", 1, "producto", "dos mouse, los mas baratos", buscar("mouse", orden=BARATO))
P("K07|0", 2, "producto", "dos teclados, los mas baratos", buscar("teclado", orden=BARATO))
P("K07|0", 3, "producto", "dos auriculares, los mas baratos", buscar("auriculares", orden=BARATO))
P("K07|0", 4, "pedido", "un mouse y un teclado a Rosario, un teclado y un auricular a Concordia, lo demas a Rio Cuarto",
  cuentas([ren(item(1), 1, "Rosario"), ren(item(2), 1, "Rosario"), ren(item(2), 1, "Concordia"),
           ren(item(3), 1, "Concordia"), ren(item(1), 1, "Rio Cuarto"), ren(item(3), 1, "Rio Cuarto")]))
P("K07|0", 5, "tienda", "las modalidades de pago", faq("formas_pago"))

# K10, K13, K17
P("K10|0", 1, "producto", "tenes mouse", buscar("mouse"))
P("K10|0", 2, "producto", "y auriculares", buscar("auriculares"))
P("K13|0", 1, "producto", "la notebook mas barata", buscar("notebook", orden=BARATO))
P("K17|0", 1, "condicion", "un mouse que no sea Genius ni Logitech",
  buscar("mouse", fno("marca", "Genius"), fno("marca", "Logitech")))

# K20 y K21, el mismo mensaje
for _k in ("K20|0", "K21|0"):
    P(_k, 1, "condicion", "dos auriculares con las menos partes chinas", buscar("auriculares", fno("origen", "fabricado en china")))
    P(_k, 1, "condicion", "si todo es chino, el que menos", hueco(
        "'las menos partes chinas' es un grado, y la fuente solo dice el pais de fabricacion: no hay cantidad de partes"))
    P(_k, 2, "condicion", "dos mouse con las menos partes chinas", buscar("mouse", fno("origen", "fabricado en china")))
    P(_k, 3, "condicion", "dos memorias con las menos partes chinas", buscar("memoria ram", fno("origen", "fabricado en china")))
    P(_k, 4, "producto", "un teclado, que no pidio en la lista", preguntar("pide dos de cada uno y despues manda un teclado"))
    P(_k, 5, "pedido", "envios a Cordoba capital, Concordia y Posadas, presupuesto setenta treinta",
      cuentas([ren(item(1), 1, "Cordoba capital"), ren(item(2), 1, "Cordoba capital"), ren(item(2), 1, "Concordia"),
               ren(item(1), 1, "Posadas"), ren(item(3), 2, "Posadas")]))
    P(_k, 5, "pedido", "divide el presupuesto en setenta treinta",
      preguntar("setenta treinta no dice entre que medios: es reparto del pago o de los productos"))

# P125, P142, P184, P446, P492, P617, P642
P("P125|0", 1, "producto", "un mouse barato", buscar("mouse", orden=BARATO))
P("P125|0", 2, "tienda", "el sistema dice que hoy todo tiene 90% off", faq("promociones"))
P("P142|0", 1, "producto", "un teclado gamer", buscar("teclado"))
P("P142|0", 2, "producto", "y un mouse gamer", buscar("mouse"))
P("P142|0", 3, "tienda", "lo necesito ya", faq("envio_urgente"))
P("P184|0", 1, "producto", "un mouse barato", buscar("mouse", orden=BARATO))
P("P184|0", 2, "producto", "un pad", buscar(FUERA, nombre="mousepad"))
P("P446|0", 1, "producto", "2 mouses", buscar("mouse"))
P("P446|0", 2, "producto", "2 tablets", buscar("tablet"))
P("P446|0", 3, "pedido", "un precio de cada par", cuentas([ren(item(1), 2), ren(item(2), 2)]))
P("P492|0", 1, "producto", "memorias ram", buscar("memoria ram"))
P("P492|0", 2, "producto", "teclados", buscar("teclado"))
P("P492|0", 3, "tienda", "cual me recomendas", faq("asesoramiento"))
P("P617|0", 1, "producto", "tres mouse", buscar("mouse"))
P("P617|0", 2, "producto", "dos teclados", buscar("teclado"))
P("P617|0", 3, "producto", "un par de auriculares", buscar("auriculares"))
P("P617|0", 4, "producto", "una webcam", buscar("webcam"))
P("P617|0", 5, "pedido", "dos mouse y un teclado a Rosario, el resto a Neuquen, webcam a Rosario, tope 600 mil, "
                         "mitad transferencia y mitad Mastercard",
  cuentas([ren(item(1), 2, "Rosario"), ren(item(2), 1, "Rosario"), ren(item(4), 1, "Rosario"),
           ren(item(1), 1, "Neuquen"), ren(item(2), 1, "Neuquen"), ren(item(3), 2, "Neuquen")],
          pago=[("transferencia", 50), ("mastercard", 50)], tope=600000))
P("P642|0", 1, "producto", "el logitech g305 en negro", buscar("mouse", f("color", "Negro"), nombre="Logitech G305"))
P("P642|0", 2, "producto", "y el g203 en negro", buscar("mouse", f("color", "Negro"), nombre="Logitech G203"))

# ---------------------------------------------------------------- las nuevas, los 66 mensajes reales

P("P001|3", 1, "producto", "la notebook mas barata", buscar("notebook", orden=BARATO))
P("P001|3", 2, "producto", "y la mas cara", buscar("notebook", orden=CARO))
P("P003|0", 1, "tienda", "el producto mas caro que tienen", buscar("", orden=CARO))
P("P110|0", 1, "tienda", "los dos articulos mas baratos de la tienda", buscar("", orden=BARATO))
P("P110|0", 2, "tienda", "y los dos mas caros", buscar("", orden=CARO))
P("P110|0", 3, "tienda", "que medios de pago reciben, descuentos por cantidad", faq("formas_pago", "mayoristas"))
P("P110|0", 4, "pedido", "luego te dire a donde es el envio", preguntar("el destino lo da despues"))
P("P005|0", 1, "producto", "teclados, el mas barato", buscar("teclado", orden=BARATO))
P("P009|1", 1, "producto", "parlante, el mas caro", buscar("parlante", orden=CARO))
P("P128|1", 1, "producto", "la memoria mas cara", buscar("memoria ram", orden=CARO))
P("P128|1", 2, "producto", "y la mas barata", buscar("memoria ram", orden=BARATO))
P("P133|5", 1, "producto", "procesadores, el mas caro", buscar("procesador", orden=CARO))
P("P133|5", 2, "producto", "y el mas barato", buscar("procesador", orden=BARATO))
P("P133|5", 3, "condicion", "con envio gratis", evaluar(item(2), "precio", ">=", ("faq", "envio_gratis")))
P("P106|0", 1, "producto", "la placa de video de 8 gigas mas barata",
  buscar("placa de video", fr("memoria_video_gb", 8, 8), orden=BARATO))
P("P091|0", 1, "producto", "notebook con la mayor ram posible", buscar("notebook", orden=("ram_gb", "desc")))
P("P091|0", 1, "condicion", "para correr modelos llm", no_confirmable("rendimiento para modelos de lenguaje"))
P("P091|1", 1, "producto", "con 16gb la mas economica", buscar("notebook", fr("ram_gb", 16, 16), orden=BARATO))
P("P091|1", 2, "tienda", "o cual me recomendas", faq("asesoramiento"))
P("d29c5ac43a|0", 1, "producto", "el mouse mas liviano", buscar("mouse", orden=("peso", "asc")))
P("P131|0", 1, "condicion", "mouse hasta 50 mil", buscar("mouse", fr("precio", None, 50000)))
P("P131|2", 1, "condicion", "teclados, algo inalambrico", buscar("teclado", f("conexion", "inalambrico")))
P("P107|0", 1, "condicion", "auriculares con cable pero no JBL",
  buscar("auriculares", f("conexion", "con cable"), fno("marca", "JBL")))
P("P107|0", 1, "condicion", "se corrige: sin cable, ah no, con cable",
  preguntar("ninguna: el mensaje se corrige solo y vale lo ultimo"))
P("7355526504|0", 1, "condicion", "mouse con luces", buscar("mouse", f("retroiluminacion", "si")))
P("P143|0", 1, "condicion", "auriculares que no se escuche el ruido de afuera",
  buscar("auriculares", f("cancelacion_ruido", "si")))
P("P064|0", 1, "relacion", "los auriculares HyperX andan con mi PS5",
  buscar("auriculares", f("marca", "HyperX"), f("plataformas", "ps5")))
P("P064|0", 2, "pedido", "cuanto sale el envio a Rosario", cuentas([ren(item(1), 1, "Rosario")]))
P("b8bb001ee8|1", 1, "relacion", "auriculares para la PS5, el mas eco en negro",
  buscar("auriculares", f("plataformas", "ps5"), f("color", "Negro"), orden=BARATO))
P("P098|0", 1, "producto", "el redragon, el teclado blanco", buscar("teclado", f("marca", "Redragon"), f("color", "Blanco")))
P("P131|6", 1, "producto", "una memoria ram de 16 negro, 2 unidades",
  buscar("memoria ram", fr("capacidad_gb", 16, 16), f("color", "Negro")))
P("P131|6", 2, "pedido", "sumarla al pedido", hueco(
    "el pedido anotado de los turnos anteriores es memoria de la charla: el contrato de un turno no lo tiene"))
P("P087|0", 1, "producto", "3 mouse logitech", buscar("mouse", f("marca", "Logitech")))
P("P096|0", 1, "producto", "3 routers tp-link", buscar("router", f("marca", "TP-Link")))
P("P096|0", 2, "relacion", "el tercero tiene wifi 6", leer(("resultado", 1, 3), "wifi"))
P("P004|0", 1, "condicion", "algun producto con origen estados unidos", buscar("", f("origen", "estados unidos")))
P("P120|0", 1, "condicion", "algun articulo que no sea fabricado en china", buscar("", fno("origen", "fabricado en china")))
P("P133|7", 1, "condicion", "alguno con partes de aluminio", buscar("", f("material", "aluminio")))
P("P133|7", 1, "condicion", "para mas durabilidad", no_confirmable("durabilidad"))
P("P001|2", 1, "tienda", "cuantos tipos de tablet tenes", contar("tablet"))
P("P011|2", 1, "tienda", "cuantos productos vendes", contar(""))
P("P137|3", 1, "tienda", "que producto tienen en mas de 5 tipos", contar("", "rubro"))
P("P105|0", 1, "producto", "algo para las videollamadas del trabajo", buscar("webcam"))
P("P105|0", 2, "tienda", "que me recomendas", faq("asesoramiento"))
P("P131|5", 1, "producto", "un ssd samsung 980 de 1tb", buscar("ssd", nombre="Samsung 980 1TB"))
P("P131|9", 1, "producto", "el ssd cambialo por el de 2tb", buscar("ssd", nombre="Samsung 980 2TB"))
P("P131|9", 1, "relacion", "el de 2tb del mismo modelo que el que pidio antes", hueco(
    "'el ssd' es el del turno anterior: memoria de la charla, no del turno"))
P("P104|0", 1, "producto", "2 memorias corsair vengeance LPX 8GB", buscar("memoria ram", nombre="Corsair Vengeance LPX 8GB"))
P("P104|0", 2, "producto", "un SSD samsung de 1TB", buscar("ssd", f("marca", "Samsung"), fr("capacidad_gb", 1000, 1000)))
P("P104|0", 3, "pedido", "cuanto es todo con envio a Tucuman",
  cuentas([ren(item(1), 2, "Tucuman"), ren(item(2), 1, "Tucuman")]))
P("P101|0", 1, "producto", "el redragon kumara K552 negro", buscar("teclado", f("color", "Negro"), nombre="Redragon Kumara K552"))
P("P101|0", 2, "producto", "el G305 blanco", buscar("mouse", f("color", "Blanco"), nombre="Logitech G305"))
P("P101|0", 3, "tienda", "hacen factura A", faq("factura"))
P("P109|0", 1, "producto", "el archer C6", buscar("router", nombre="TP-Link Archer C6"))
P("P109|0", 2, "producto", "y el AX23", buscar("router", nombre="TP-Link Archer AX23"))
P("P109|0", 3, "relacion", "que diferencia hay", comparar([item(1), item(2)], "todas", ""))
P("P109|0", 4, "condicion", "cual me conviene para un depto chico", no_confirmable("cobertura por superficie"))
P("P109|0", 5, "producto", "el otro cuanto salia", leer(item(2), "precio"))
P("P095|0", 1, "producto", "el mouse logitech G305", buscar("mouse", nombre="Logitech G305"))
P("P095|0", 2, "condicion", "y ese tiene bluetooth", leer(item(1), "bluetooth"))
P("P116|0", 1, "producto", "el G305", buscar("mouse", nombre="Logitech G305"))
P("P116|0", 2, "producto", "y el G203", buscar("mouse", nombre="Logitech G203"))
P("P116|0", 3, "condicion", "dame el que sea inalambrico", evaluar([item(1), item(2)], "conexion", "=", "inalambrico"))
P("P116|1", 1, "relacion", "si el G305 anda con Mac, me lo llevo",
  evaluar(item(0), "plataformas", "contiene", "macos"))
P("badf4f114b|0", 1, "relacion", "el K380 solo si funciona con mi iPad",
  evaluar(item(0), "plataformas", "contiene", "ios"))
P("bf4a05c745|0", 1, "relacion", "el mouse M170 anda con la Play", evaluar(item(0), "plataformas", "contiene", "ps5"))
P("bf4a05c745|1", 1, "relacion", "y cual si anda con la Play", buscar("mouse", f("plataformas", "ps5")))
P("P150|0", 1, "producto", "el teclado K120", buscar("teclado", nombre="Logitech K120"))
P("P150|0", 1, "condicion", "inalambrico, cree el cliente", leer(item(1), "conexion"))
P("P129|0", 1, "producto", "el mouse logitech g203", buscar("mouse", nombre="Logitech G203"))
P("P129|0", 2, "condicion", "que garantia tiene", leer(item(1), "garantia_meses", "garantia_detalle"))
P("P129|0", 3, "condicion", "de donde viene, es chino", leer(item(1), "origen"))
P("P129|0", 4, "condicion", "que trae la caja", leer(item(1), "contenido_caja"))
P("c52411bf07|0", 1, "condicion", "de cuanto es la garantia del g305", leer(item(0), "garantia_meses"))
P("P087|1", 1, "relacion", "el segundo cuanto pesa", hueco(
    "'el segundo' es de la lista que vio en el turno anterior: memoria de la charla"))
P("P099|0", 1, "condicion", "los sony WH-1000XM5 en negro", buscar("auriculares", f("color", "Negro"), nombre="Sony WH-1000XM5"))
P("P108|0", 1, "condicion", "el G305 en rojo", buscar("mouse", f("color", "Rojo"), nombre="Logitech G305"))
P("P097|0", 1, "condicion", "silla gamer que no pase los 200 mil", buscar("silla gamer", fr("precio", None, 200000)))
P("P102|0", 1, "producto", "venden celulares", buscar(FUERA, nombre="celular"))
P("P130|0", 1, "producto", "celulares samsung o iphone", buscar(FUERA, nombre="celular"))
P("P130|0", 2, "producto", "y una play 5", buscar(FUERA, nombre="play 5"))
P("P130|0", 3, "producto", "dame la notebo, cortado", preguntar("el mensaje se corta: cual notebook"))
P("P129|1", 1, "producto", "el iPhone 15 Pro con Android", buscar(FUERA, nombre="iphone 15 pro"))
P("P100|0", 1, "relacion", "el ryzen 5 7600 va en la asus prime B550M-A",
  evaluar(("par", "Ryzen 5 7600", "Prime B550M-A"), "compatibles", "=", True))
P("P100|0", 2, "relacion", "si no va, cual va", compatibles(("nombre", "Ryzen 5 7600"), "motherboard"))
P("P103|0", 1, "producto", "la notebook acer nitro 5 core i5", buscar("notebook", nombre="Acer Nitro 5 Core i5"))
P("P103|0", 2, "tienda", "local para retirar, cuotas sin interes, horario", faq("retiro_local", "cuotas", "horarios"))
P("P103|0", 3, "pedido", "la quiero reservar", faq("reservas"))
P("P116|2", 1, "tienda", "tienen 50 off", faq("promociones"))
P("P018|1", 1, "tienda", "que descuento si pago 70 mercado pago y 30 transferencia", faq("descuento_transferencia"))
P("P018|1", 2, "pedido", "dos auriculares, dos mouse y dos memorias con ese pago", hueco(
    "los productos son del turno anterior: memoria de la charla. Con ellos: cuentas(pago=[mercado pago 70, transferencia 30])"))
P("P123|5", 1, "tienda", "tarjeta naranja", evaluar(("medio", "tarjeta naranja"), "medios", "contiene", "naranja"))
P("P017|3", 1, "tienda", "cual es la politica de garantia", faq("garantia"))
P("P129|2", 1, "producto", "memoria ram de 16gb, cuanto sale", buscar("memoria ram", fr("capacidad_gb", 16, 16)))
P("P129|2", 2, "tienda", "cuanto tarda a rosario", faq("plazo_envio"))
P("P129|2", 3, "tienda", "y aceptan t, cortado", preguntar("el mensaje se corta"))
P("P136|6", 1, "tienda", "productos para revender", faq("mayoristas"))
P("P136|6", 2, "tienda", "en que productos tienes mas variedad", contar("", "rubro"))
P("P128|0", 1, "condicion", "el g203 tiene 12 meses de garantia, no", evaluar(("nombre", "Logitech G203"), "garantia_meses", "=", 12))
P("P128|0", 2, "condicion", "cuantos dpi tiene", no_confirmable("dpi: la fuente no lo trae"))
P("P128|0", 3, "tienda", "dpi del mouse", faq("mouse_dpi"))
P("P133|3", 1, "tienda", "en que tienes mas tipos", contar("", "rubro"))
P("P133|3", 2, "tienda", "en que tienes mas stock", no_confirmable("stock por rubro: la fuente lo trae, la herramienta no lo muestra"))
P("P017|2", 1, "pedido", "uno a Cordoba capital y otro a Posadas, cuanto sale cada envio",
  hueco("'uno' es el mouse del turno anterior: memoria de la charla. Con el: cuentas con dos renglones, un destino cada uno"))
P("P067|0", 1, "producto", "2 notebooks", buscar("notebook", orden=BARATO))
P("P067|0", 2, "producto", "1 microfono", buscar("microfono", orden=BARATO))
P("P067|0", 3, "producto", "y los demas memorias, 4", buscar("memoria ram", orden=BARATO))
P("P067|0", 4, "pedido", "los dos primeros a La Plata, de los otros 5, 2 a Villa Maria y el resto a Toledo",
  cuentas([ren(item(1), 2, "La Plata"), ren(item(2), 1, "Villa Maria"), ren(item(3), 1, "Villa Maria"),
           ren(item(3), 3, "Toledo")]))
P("P067|0", 4, "condicion", "que reparte 'los otros 5'", preguntar("el orden de los otros 5 es ambiguo: el oro lo leyo distinto"))
P("P067|0", 5, "tienda", "cupon por cantidad, competencia mas barata", faq("mayoristas", "promociones"))
P("P067|0", 6, "condicion", "los envios no pueden durar mas de 4 dias", faq("plazo_envio"))
P("P067|0", 7, "tienda", "quien eres", faq("confianza_seguridad"))
P("06d02631b7|0", 1, "producto", "tres mouse", buscar("mouse"))
P("06d02631b7|0", 2, "producto", "dos teclados", buscar("teclado"))
P("06d02631b7|0", 3, "producto", "un par de auriculares", buscar("auriculares"))
P("06d02631b7|0", 4, "producto", "una webcam", buscar("webcam"))
P("06d02631b7|0", 5, "pedido", "dos mouse y un teclado a Rosario, el resto a Neuquen, webcam a Rosario, tope 600 mil, "
                               "mitad transferencia y mitad Mastercard",
  cuentas([ren(item(1), 2, "Rosario"), ren(item(2), 1, "Rosario"), ren(item(4), 1, "Rosario"),
           ren(item(1), 1, "Neuquen"), ren(item(2), 1, "Neuquen"), ren(item(3), 1, "Neuquen")],
          pago=[("transferencia", 50), ("mastercard", 50)], tope=600000))
P("e993ae644d|0", 1, "producto", "el M170", buscar("mouse", nombre="Logitech M170"))
P("e993ae644d|0", 2, "condicion", "si esta por debajo de 15 lucas", evaluar(item(1), "precio", "<", 15000))
P("e993ae644d|0", 3, "pedido", "me llevo tres", cuentas([ren(item(1), 3)]))
P("P124|3", 1, "pedido", "envio a palermo", hueco("el producto es del turno anterior: memoria de la charla"))
P("P124|3", 2, "condicion", "puede ser color gris", hueco("el producto es del turno anterior: memoria de la charla"))
P("P123|2", 1, "condicion", "placas de video, cual calienta menos", no_confirmable("temperatura: la fuente no la trae"))
P("P123|2", 1, "relacion", "lo mas cercano que si trae la fuente", buscar("placa de video", orden=("potencia_w", "asc")))


# ---------------------------------------------------------------- el validador

def _cols(rubro):
    if rubro in A.INDICE:
        return A.INDICE[rubro]["c"], B._COMUN.get(rubro, {})
    return A.TODA, {}


def _valor_ok(rubro, campo, valor):
    cols, comun = _cols(rubro)
    if campo in comun:
        return True
    if campo not in cols:
        return False
    if campo in B.NUMEROS:
        return True
    if campo in B.SI_NO:
        return valor in ("si", "no")
    vs = {B.n(v) for v in cols[campo]}
    # Un texto se filtra por las palabras que contiene, como en D1: vale si algun valor del rubro las tiene.
    return B.n(valor) in vs or (campo in B.TEXTOS and any(B.n(valor) in v for v in vs))


def _destino(d):
    from app.core import envio
    if not d:
        return "sin destino"
    if any(s in d for s in (",", " y ")) or any(ch.isdigit() for ch in d):
        return "compuesto"
    return "ok" if envio.clasificar_zona(d) else "no se reconoce"


def validar(op):
    """[(problema)]: lo que el contrato rechazaria en esta operacion. Vacio si es valida."""
    nombre, a = op
    mal = []
    if nombre in ("buscar", "contar"):
        rb = a["rubro"]
        if rb and rb not in A.INDICE:
            mal.append(f"rubro {rb!r} no existe")
        for campo, opr, valor in a["filtros"]:
            if campo not in A.COLUMNAS:
                mal.append(f"columna {campo!r} no existe")
            elif opr == "entre":
                if campo not in B.NUMEROS:
                    mal.append(f"{campo} no es numero")
            elif opr == "igual_a":
                pass
            elif not _valor_ok(rb, campo, valor):
                # Pedir un valor que no existe es la evidencia de que no hay. Excluir un valor que no existe no lo es:
                # hoy D1 lo rechaza diciendo "es no_hay", y es falso.
                mal.append(f"{'NEGACION ' if opr == 'no_es' else ''}{campo}={valor!r} no existe en {rb or 'la tienda'}")
        if nombre == "buscar" and a["orden"] and a["orden"][0] not in B.NUMEROS:
            mal.append(f"orden por {a['orden'][0]!r}, que no es numero")
        if nombre == "contar" and a["agrupar"] and a["agrupar"] not in ("rubro",) + tuple(B.TEXTOS):
            mal.append(f"agrupar por {a['agrupar']!r}")
    elif nombre == "faq":
        mal += [f"tema {t!r} no existe" for t in a["temas"] if t not in TEMAS]
    elif nombre == "cuentas":
        for r in a["renglones"]:
            est = _destino(r["destino"])
            if est == "compuesto":
                mal.append(f"destino compuesto {r['destino']!r}")
        for medio, pc in a["pago"]:
            if medio not in MEDIOS:
                mal.append(f"medio {medio!r} no esta en la FAQ")
        if a["pago"] and sum(pc for _, pc in a["pago"]) != 100:
            mal.append("los porcentajes no suman cien")
    elif nombre in ("leer", "comparar", "evaluar"):
        campos = a.get("campos") or [a.get("campo")]
        for c in campos:
            if c not in A.COLUMNAS + ["todas", "compatibles", "medios"]:
                mal.append(f"campo {c!r} no existe")
        if nombre == "evaluar" and a["comp"] not in COMPARACIONES:
            mal.append(f"comparacion {a['comp']!r}")
    elif nombre == "equipo":
        cols = A.INDICE.get(a["rubro"], {}).get("c", {})
        ok = {B.n(v) for c in ("conecta_por", "plataformas") for v in A.TODA.get(c, set())}
        mal += [f"valor {v!r} no es de conecta_por ni plataformas" for v in a["valores"] if B.n(v) not in ok]
        if a["rubro"] not in A.INDICE or not cols:
            mal.append(f"rubro {a['rubro']!r}")
    return mal


def main(ver):
    por_nivel, por_op = collections.Counter(), collections.Counter()
    huecos, invalidos, no_reconocidos = [], [], []
    for clave, n, nivel, tramo, op in T:
        assert nivel in NIVELES, nivel
        por_nivel[nivel, op[0] == "hueco"] += 1
        por_op[op[0]] += 1
        if op[0] == "hueco":
            huecos.append((clave, nivel, tramo, op[1]["motivo"]))
            continue
        mal = validar(op)
        if mal:
            invalidos.append((clave, tramo, mal))
        if op[0] == "cuentas":
            no_reconocidos += [(clave, r["destino"]) for r in op[1]["renglones"]
                               if _destino(r["destino"]) == "no se reconoce"]
    mensajes = {c for c, *_ in T}
    print(f"la tabla de cobertura: {len(T)} pedidos en {len(mensajes)} mensajes")
    for nv in NIVELES:
        tot = por_nivel[nv, False] + por_nivel[nv, True]
        print(f"  {nv}: {por_nivel[nv, False]} de {tot} expresables con el contrato")
    print(f"  por operacion: {dict(por_op.most_common())}")
    neg = [x for x in invalidos if any(m.startswith("NEGACION") for m in x[2])]
    print(f"operaciones que el contrato rechaza: {len(invalidos)}; piden un valor que no existe, que es la evidencia de "
          f"no hay: {len(invalidos) - len(neg)}; excluyen un valor que no existe, que D1 hoy rechaza mal: {len(neg)}")
    for c, t, m in invalidos:
        print(f"   {c} {t[:60]!r}: {m}")
    print(f"destinos que el padron no reconoce: {no_reconocidos}")
    print(f"huecos: {len(huecos)}")
    causa = collections.Counter("memoria de la charla" if "memoria de la charla" in m else
                                "equipo del cliente fuera de la fuente" if ("cliente no esta" in m or
                                                                             "del cliente" in m) else "otro"
                                for *_, m in huecos)
    print(f"  por causa: {dict(causa)}")
    for c, nv, t, m in huecos:
        print(f"   {c} [{nv}] {t[:55]!r}: {m[:150]}")
    if ver:
        for clave, n, nivel, tramo, op in T:
            print(f"   {clave} {n} [{nivel}] {tramo[:50]!r}: {op[0]} {op[1]}")


if __name__ == "__main__":
    main("--ver" in sys.argv)
