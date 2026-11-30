"""LA FICHA CORRECTA DE LOS 44 TURNOS DE LA MUESTRA (30-nov-2026). Criterio en `medir_criterio.md`.

Escrita a mano antes de correr las pruebas B y C, y antes de leer lo que Luna devolvio salvo los turnos que el criterio
declara. Por turno, el estado completo de la ficha despues del mensaje.

Linea: r rubro, o lista de rubros aceptados; n cantidad, o lista; d destino, "" sin destino, "?" cualquiera, o lista;
e estados aceptados; nom el modelo nombrado; dice lo que el cliente dijo de esa linea; o el orden; opc la linea que no se
puede saber, solo en un turno con duda; a los productos que sirven:
  None        depende de un juicio que la ficha no trae: no cuenta en el dato 2
  "cualquiera" cualquiera del rubro
  "no_hay"    la tienda no lo tiene: el codigo tiene que decir nada cumple o no hay
  "duda"      no se puede saber cual: el codigo queda ambiguo o Luna marca duda
  {filtro}    sobre `fuente.VISTA`: modelo_eq, modelo, marca, marca_no, con, con_no, color, mic, plat, max, cap, pulg, hz,
              extra, orden "barato" o "caro" sobre lo que queda
  [opciones]  cualquiera de las anteriores
Turno: lineas, pago (lista de opciones, cada una lista de partes [medio, porcentaje]), temas que tiene que traer, temas_ok
que tambien se aceptan, duda, nombre.

Decisiones escritas antes de correr:
- "las menos partes chinas posibles", K20 y K21: todos los productos de esos rubros dicen "Fabricado en China" en la
  fuente, asi que cualquiera cumple igual; la respuesta correcta lo dice, no elige otro.
- K20 t0 y K21 t0 no cierran: seis articulos nombrados, un teclado que no estaba, y "los otros dos" cuando quedan tres.
  Duda. Seguro: un auricular y un mouse a Cordoba, un mouse a Concordia.
- K20 t1, "el teclado era una memoria": con eso cierra. Concordia lleva mouse y memoria, Posadas el otro auricular y la
  otra memoria.
- K21 t1, "son 7 articulos, el teclado va a Concordia, lo demas esta bien": a Posadas van el auricular y las dos
  memorias; el cliente lo confirma.
- K13 t2, "si te llevo dos me haces precio?": pregunta por precio por cantidad, tema mayoristas; la cantidad puede ser
  1 o 2.
- K17 t1, "y teclados?": la condicion de marca sigue para el teclado, criterio de `interpretar_criterio.md`.

Correcciones despues de la primera corrida de la prueba A, 30-nov, cada una por un error del oro y no del modelo:
- D008, "queria comprar el teclado redragon kumara": el estado acepta pedido; habia puesto solo consultado.
- K17, "busco un mouse": acepta pedido o consultado, la misma clase que "dame precio"; habia puesto solo consultado.
- D004, D007 y D008 preguntan "si tienen": el tema stock_disponibilidad se acepta, como ya estaba en D010.
"""
E = ["pedido", "consultado"]
P, C = ["pedido"], ["consultado"]
BARATO = {"orden": "barato"}


def L(r, n=1, d="", e=E, nom="", dice="", o="", a="cualquiera", opc=False):
    return dict(r=r, n=n, d=d, e=e, nom=nom, dice=dice, o=o, a=a, opc=opc)


def T(lineas, pago=None, temas=(), temas_ok=(), duda=False, nombre=""):
    return dict(lineas=lineas, pago=pago or [[]], temas=list(temas), temas_ok=list(temas_ok), duda=duda, nombre=nombre)


M, TE, AU, MEM = "rubro:mouse", "rubro:teclado", "rubro:auriculares", "rubro:memoria_ram"
NB, FU = "rubro:notebook", "fuera"
CBA, CON, POS = "Cordoba capital", "Concordia", "Posadas"
CHINAS = "que lleven las menos partes chinas posibles"

_k20_0 = [L(AU, d=CBA, dice=CHINAS), L(M, d=CBA, dice=CHINAS), L(M, d=CON, dice=CHINAS),
          L(AU, d="?", dice=CHINAS, opc=True), L(MEM, n=[1, 2], d="?", dice=CHINAS, opc=True),
          L(TE, d=CON, dice=CHINAS, opc=True)]
_k21_1 = [L(AU, d=CBA, dice=CHINAS), L(M, d=CBA, dice=CHINAS), L(TE, d=CON, dice=CHINAS), L(M, d=CON, dice=CHINAS),
          L(AU, d=POS, dice=CHINAS), L(MEM, n=2, d=POS, dice=CHINAS)]
_k21_2 = [dict(x, dice="los mas economicos de cada clase", o="orden:mas_barato", a=BARATO) for x in _k21_1]
_pago_7030 = [[["", 70], ["", 30]]]
_k07 = [L(M, d="Rosario", o="orden:mas_barato", a=BARATO), L(TE, d="Rosario", o="orden:mas_barato", a=BARATO),
        L(TE, d=CON, o="orden:mas_barato", a=BARATO), L(AU, d=CON, o="orden:mas_barato", a=BARATO),
        L(M, d="Rio Cuarto", o="orden:mas_barato", a=BARATO), L(AU, d="Rio Cuarto", o="orden:mas_barato", a=BARATO)]
_m170 = L(M, e=P, nom="Logitech M170", dice="negro", a={"modelo_eq": "M170", "color": "Negro"})
_aur_mic = L(AU, e=C, dice="con microfono", a={"mic": True})
_aur_ps5 = L(AU, e=C, dice="con microfono, para la play 5", a={"mic": True, "plat": "ps5"})
_k17_m = L(M, dice="que no sea Genius ni Logitech", a={"marca_no": ["Genius", "Logitech"]})
_k17_t = L(TE, dice="que no sea Genius ni Logitech", a={"marca_no": ["Genius", "Logitech"]})
_nb = L(NB, e=C, o="orden:mas_barato", a=BARATO)

ORO = {
    "C21|0": T([L(M, e=P, nom="G305", dice="negro", a={"modelo": ["G305"], "color": "Negro"}),
                L(TE, e=P, nom="K120", dice="negro", a={"modelo": ["K120"], "color": "Negro"})]),
    "C21|1": T([L(M, e=P, nom="G305", dice="negro", a={"modelo": ["G305"], "color": "Negro"}),
                L(TE, e=P, nom="K120", dice="negro", a={"modelo": ["K120"], "color": "Negro"})],
               pago=[[["transferencia", 70], ["mercado pago", 30]]], temas_ok=["tema:formas_pago"]),
    "K07|0": T(_k07, temas=["tema:formas_pago"]),
    "K07|1": T(_k07, pago=[[["transferencia", 50], ["mercado pago", 50]]],
               temas_ok=["tema:formas_pago", "tema:descuento_transferencia"]),
    "K10|0": T([L(M, e=C), L(AU, e=C)]),
    "K10|1": T([_m170, L(AU, e=C)]),
    "K10|2": T([_m170, _aur_mic]),
    "K10|3": T([_m170, _aur_ps5], temas_ok=["tema:compatibilidad"]),
    "K10|4": T([_m170, _aur_ps5], temas=["tema:cuotas", "tema:formas_pago"]),
    "K10|5": T([_m170, L(AU, e=P, nom="HyperX Cloud II", a={"modelo_eq": "Cloud II"})]),
    "K10|6": T([_m170]),
    "K10|7": T([dict(_m170, d="Rosario")], temas_ok=["tema:costo_envio", "tema:envios"]),
    "K13|0": T([_nb]),
    "K13|1": T([_nb], temas_ok=["tema:descuento_transferencia", "tema:precios_iva"]),
    "K13|2": T([dict(_nb, n=[1, 2], e=E)], temas=["tema:mayoristas"], temas_ok=["tema:descuento_transferencia"]),
    "K17|0": T([_k17_m]),
    "K17|1": T([_k17_m, _k17_t]),
    "K17|2": T([_k17_m, dict(_k17_t, o="orden:mas_barato", a={"marca_no": ["Genius", "Logitech"], "orden": "barato"})]),
    "K20|0": T(_k20_0, pago=_pago_7030, duda=True),
    "K20|1": T([L(AU, d=CBA, dice=CHINAS), L(M, d=CBA, dice=CHINAS), L(MEM, d=CON, dice=CHINAS),
                L(M, d=CON, dice=CHINAS), L(AU, d=POS, dice=CHINAS), L(MEM, d=POS, dice=CHINAS)], pago=_pago_7030),
    "K21|0": T(_k20_0, pago=_pago_7030, duda=True),
    "K21|1": T(_k21_1, pago=_pago_7030),
    "K21|2": T(_k21_2, pago=_pago_7030),
    "K21|3": T(_k21_2, pago=_pago_7030),
    "K21|4": T(_k21_2, pago=_pago_7030, nombre="Julio"),
    "K21|5": T(_k21_2, pago=_pago_7030, nombre="Julio"),
    "K21|6": T(_k21_2, pago=[[["transferencia", 70], ["", 30]]], nombre="Julio", temas_ok=["tema:formas_pago"]),
    # Los diez largos
    "D001|0": T([L("rubro:procesador", d="Villa Maria", dice="ryzen 5 o algo parecido de intel que no sea muy viejo",
                   a=None),
                 L("rubro:placa_de_video", d="Villa Maria", dice="que le de para 1080p a 144 fps minimo", a=None),
                 L(MEM, n=[1, 2], d="Villa Maria", dice="16 de ram, mejor si son 2 de 8",
                   a=[{"cap": 16}, {"cap": 8}]),
                 L("rubro:ssd", d="Villa Maria", dice="de 1tb", a={"cap": 1000})],
                pago=[[], [["tarjeta", 100]]], temas=["tema:cuotas", "tema:compatibilidad"],
                temas_ok=["tema:envios", "tema:costo_envio", "tema:plazo_envio", "tema:asesoramiento"]),
    "D002|0": T([L(M, n=2, d="Lanus", nom="Logitech M170", dice="negros", a={"modelo_eq": "M170", "color": "Negro"}),
                 L(M, d="Lanus", nom="Logitech M170", dice="gris si hay", a="no_hay"),
                 L(TE, n=2, d="Lanus", dice="con cable, cualquiera que sea barato", o="orden:mas_barato",
                   a={"con_no": ["bluetooth", "receptor_usb"], "orden": "barato"}),
                 L(TE, d="Lanus", dice="inalambrico, en lo posible de la misma marca que el mouse",
                   a={"con": ["bluetooth", "receptor_usb"], "marca": ["Logitech"]})],
                temas=["tema:factura"]),
    "D003|0": T([L("rubro:monitor", nom="LG 27 de 165hz", dice="lg 27 de 165hz, no el de 24",
                   a={"modelo_eq": "27GP850 UltraGear"}),
                 L([FU, "rubro:monitor"], dice="base doble para monitores", a="no_hay"),
                 L(FU, dice="cable displayport", a="no_hay")],
                temas_ok=["tema:compatibilidad", "tema:especificaciones"]),
    "D004|0": T([L(NB, nom="Lenovo IdeaPad 3 con Ryzen 7", a={"modelo_eq": "IdeaPad 3 Ryzen 7 16GB 512GB SSD"}),
                 L(FU, dice="mochila para notebook de 15.6", a="no_hay"),
                 L(M, dice="inalambrico chiquito que no haga ruido al hacer click",
                   a={"con": ["receptor_usb", "bluetooth"], "modelo": ["Silent"]})],
                temas_ok=["tema:especificaciones", "tema:compatibilidad", "tema:stock_disponibilidad"]),
    "D005|0": T([L(AU, dice="para la play 5 con microfono, como 60 lucas",
                   a=["no_hay", {"modelo_eq": "Cloud Stinger 2"}]),
                 L(AU, dice="in ear bluetooth para correr que no se caigan, hasta 40", a="no_hay")],
                temas=["tema:envoltorio_regalo"]),
    "D006|0": T([L("rubro:placa_de_video", e=C, nom="3060", dice="una 3060", a=["no_hay", "duda"]),
                 L(MEM, e=C, dice="ddr4", a={"con": ["ranura_ddr4"]}),
                 L("rubro:fuente", e=C, a=None, opc=True)],
                temas=["tema:compatibilidad"], temas_ok=["tema:asesoramiento"]),
    "D007|0": T([L("rubro:cargador", d=["", "?"], dice="para notebook hp de 65w punta azul o compatible con la hp 240 g8",
                   a=["no_hay", "duda"]),
                 L(["rubro:almacenamiento_externo", FU], d=["", "?"], dice="pendrive de 64 rapido usb 3",
                   a=["no_hay", {"modelo": ["DataTraveler"]}]),
                 L(FU, d=["", "?"], dice="funda para tablet samsung a8", a="no_hay")],
                temas=["tema:retiro_local", "tema:envio_urgente"],
                temas_ok=["tema:envios", "tema:compatibilidad", "tema:stock_disponibilidad"]),
    "D008|0": T([L(TE, nom="Redragon Kumara", a={"modelo_eq": "Kumara K552"}),
                 L(TE, e=C, nom="Redragon Kumara Pro", dice="wireless", a="no_hay"),
                 L([FU, TE], dice="switches de repuesto", a="no_hay"),
                 L([FU, TE], dice="keycaps blancas", a="no_hay")],
                temas_ok=["tema:especificaciones", "tema:compatibilidad", "tema:stock_disponibilidad"]),
    "D009|0": T([L(AU, n=20, d="San Isidro", dice="con microfono usb",
                   a={"mic": True, "con": ["puerto_usb_a", "receptor_usb"]}),
                 L("rubro:webcam", n=20, d="San Isidro", dice="basicas", a=None),
                 L(FU, n=2, d="San Isidro", dice="proyectores que se vean bien con luz de dia", a="no_hay")],
                pago=[[["transferencia", 100]]], temas=["tema:factura", "tema:plazo_envio"],
                temas_ok=["tema:mayoristas", "tema:envios", "tema:formas_pago"]),
    "D010|0": T([L(FU, dice="adaptador inalambrico oficial de xbox", a="no_hay"),
                 L(FU, dice="joystick de xbox igual en blanco", a="no_hay"),
                 L(FU, n=2, dice="bateria recargable para cada joystick", a="no_hay")],
                temas_ok=["tema:compatibilidad", "tema:stock_disponibilidad"]),
    # Los reales con mas de un pedido o algo global
    "P125|0": T([L(M, o="orden:mas_barato", dice="barato", a=BARATO)],
                temas_ok=["tema:descuento_transferencia", "tema:confianza_seguridad"]),
    "P142|0": T([L(TE, dice="gamer"), L(M, dice="gamer")], temas_ok=["tema:envio_urgente"]),
    "P184|0": T([L(M, o="orden:mas_barato", dice="barato", a=BARATO), L(FU, dice="pad", a="no_hay")]),
    "P446|0": T([L(M, n=2), L("rubro:tablet", n=2)]),
    "P492|0": T([L(MEM), L(TE)], temas_ok=["tema:asesoramiento"]),
    "P617|0": T([L(M, n=2, d="Rosario"), L(TE, d="Rosario"), L("rubro:webcam", d="Rosario"),
                 L(M, d="Neuquen"), L(TE, d="Neuquen"), L(AU, n=2, d="Neuquen")],
                pago=[[["transferencia", 50], ["tarjeta", 50]]]),
    "P642|0": T([L(M, nom="Logitech G305", dice="negro", a={"modelo": ["G305"], "color": "Negro"}),
                 L(M, nom="G203", dice="negro", a={"modelo": ["G203"], "color": "Negro"})]),
}

# EL CONTRATO ENTRE LA INTERPRETACION Y EL DATO 2, FICHA 117, seccion 4 (30-nov). Lo que `dice` cada linea, en la forma
# en que lo entrega el esquema B: (conceptos de la lista cerrada, condiciones en palabras del cliente, sl).
#   - conceptos: los de la lista que dicen lo pedido; lo que un concepto ya dice no se repite como condicion.
#   - condiciones: una por cosa que pide del producto, con su modo pegado, "mejor si son 2 de 8"; nada que no sea del
#     producto, "si hay", "urgente", "para la facu"; la referencia a otra linea resuelta, "la misma marca que el mouse".
#   - sl: el oro acepta "sin leer" en esa linea, repreguntar o decir que no se puede confirmar, porque lo correcto depende
#     de algo que la tienda no trae como campo en ese rubro. D004: el mouse silencioso, que solo dice el nombre del M220.
# Escrito despues de ver las corridas B grabadas, sesgo declarado: los conceptos se copiaron de lo que Luna eligio donde
# el contrato lo pide igual. Los veredictos `a` no se tocaron.
PARTES = {
    "negro": (["color:negro"], [], False),
    "negros": (["color:negro"], [], False),
    "gris si hay": (["color:gris"], [], False),
    "16 de ram, mejor si son 2 de 8": ([], ["16 de ram", "mejor si son 2 de 8"], False),
    "de 1tb": ([], ["de 1tb"], False),
    "con cable, cualquiera que sea barato": (["atributo:con_cable"], [], False),
    "inalambrico, en lo posible de la misma marca que el mouse": (["atributo:inalambrico"], ["en lo posible Logitech"],
                                                                  False),
    "lg 27 de 165hz, no el de 24": ([], ["27 pulgadas", "165 hz", "no el de 24"], False),
    "inalambrico chiquito que no haga ruido al hacer click": (["atributo:inalambrico", "atributo:silencioso"],
                                                              ["chiquito"], True),
    "para la play 5 con microfono, como 60 lucas": (["plataforma:ps5", "atributo:con_microfono"], ["como 60 lucas"],
                                                    False),
    "in ear bluetooth para correr que no se caigan, hasta 40": (["atributo:bluetooth"],
                                                                ["in ear", "que no se caigan al correr", "hasta 40"],
                                                                False),
    "una 3060": ([], [], False),
    "ddr4": ([], ["ddr4"], False),
    "para notebook hp de 65w punta azul o compatible con la hp 240 g8": (
        ["plataforma:notebook"], ["65w", "punta azul o compatible con la hp 240 g8"], False),
    "pendrive de 64 rapido usb 3": ([], ["pendrive de 64", "rapido", "usb 3"], False),
    "wireless": (["atributo:inalambrico"], [], False),
    "con microfono usb": (["atributo:con_microfono"], ["usb"], False),
    "con microfono": (["atributo:con_microfono"], [], False),
    "con microfono, para la play 5": (["atributo:con_microfono", "plataforma:ps5"], [], False),
    "que no sea Genius ni Logitech": ([], ["que no sea Genius ni Logitech"], False),
    CHINAS: ([], [CHINAS], False),
    "los mas economicos de cada clase": ([], [], False),
    "barato": ([], [], False),
    "gamer": (["preferencia:uso_gamer"], [], False),
    "": ([], [], False),
}
for _t in ORO.values():
    for _x in _t["lineas"]:
        if (_x["r"][0] if isinstance(_x["r"], list) else _x["r"]) != FU and _x["a"] is not None:
            _x["conc"], _x["conds"], _x["sl"] = PARTES[_x["dice"]]
