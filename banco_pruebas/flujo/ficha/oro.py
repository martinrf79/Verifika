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


# ---------------------------------------------------------------- LA VALIDACION, D011 A D040 (30-nov-2026)
# FICHA 116, seccion 2: D011 a D040 de `primeros/largos40.json` no se leyeron hasta hoy. El oro se escribio a mano antes
# de correr nada, ni la prueba 0 ni Luna, con el contrato de la FICHA 117 y el catalogo de `fuente.VISTA` a la vista.
# Decisiones escritas antes de correr:
# - SOLO_SL: lo correcto es decir que no se puede confirmar, porque lo pedido no es un campo de la tienda en ese rubro:
#   ningun producto sirve como si cumpliera y el sin leer acierta. D012 el microfono que no agarra el teclado y la camara
#   con poca luz, D013 la silla de 120 kilos, D022 la fuente ATX 3.0.
# - Lo que el cliente ya tiene no es linea: D011 el gabinete NR200, D012 la PC, D016 el monitor y la notebook, D029 la
#   fuente y la placa, D031 la macbook.
# - Lo condicional y la alternativa que el cliente compara es linea opcional: no se exige ni sobra. D015 la memoria si es
#   la de 8, D023 notebook, PC o tablet, D024 el Charge frente al Flip, D030 el kit partido en mouse, D033 el Windows,
#   D034 la 4060 Ti de 8, D037 la barra de sonido, D039 la placa usada, D040 el monitor del cambio.
# - D017, "auriculares con cable comunes" para la tablet: sirve solo el de 3.5 mm, uno USB no se enchufa en la tablet.
#   Si el codigo ofrece el USB mas barato es del dato 2, porque la ficha perfecta no trae la tablet como condicion.
# - D018, "disco externo": no cuentan los pendrives que la tienda carga en el mismo rubro.
# - D027, "iguales a las hyperx fury": la HyperX Fury hoy es la Kingston Fury; sirve cualquier DDR4 3200 de 8.
# - D034: la tienda trae la 4060 Ti solo de 8 y ninguna Asus; la Asus Dual RTX 4060 sin Ti no sirve.
# - D036, la base refrigerante: el rubro cooler de la tienda es de procesador, no sirve.
# - Pagos: solo D021 pregunta, sin elegir; se acepta vacio o el medio que compara.
# Correcciones despues de la primera corrida de H, 30-nov, cada una por un error del oro y no del modelo:
# - D015 "la compro junto", D024 "quiero 2 parlantes" y D027 "necesito 2 de 8": el estado acepta pedido, la misma
#   clase que "dame precio"; habia puesto solo consultado.
# - D033: el Windows estaba declarado opcional arriba y la linea lo exigia.
# - D022, D025, D034 y D038 preguntan "si tienen" o "lo tienen": el tema stock_disponibilidad se acepta, la regla que
#   ya estaba en el oro de los 44 desde la primera corrida de A.
NO, SOLO_SL = "no_hay", {"modelo_eq": ""}
PV, FUE, TAB, PAR, IMP = "rubro:placa_de_video", "rubro:fuente", "rubro:tablet", "rubro:parlante", "rubro:impresora"
MON, ROU, WEB = "rubro:monitor", "rubro:router", "rubro:webcam"
CABA = ["Microcentro CABA", "CABA"]
_ofi = "para oficina"
_f = lambda dice, n=1, d="", e=E: L(FU, n=n, d=d, e=e, dice=dice, a=NO)  # noqa: E731

ORO_VAL = {
    "D011|0": T([L(PV, nom="RTX 4070 Super", a=[{"modelo": ["RTX 4070 Super"]}, "duda"]),
                 L(PV, nom="RX 7800 XT", a=[{"modelo": ["RX 7800 XT"]}, "duda"]),
                 L(FUE, dice="sfx de 750", a=NO)],
                temas=["tema:compatibilidad"], temas_ok=["tema:especificaciones", "tema:asesoramiento"]),
    "D012|0": T([L("rubro:microfono", dice="que no agarre el ruido del teclado mecanico", a=SOLO_SL),
                 L(WEB, dice="que se vea bien con poca luz", a=SOLO_SL),
                 _f("aro de luz"), _f("capturadora"), _f("brazo para el microfono")],
                temas_ok=["tema:asesoramiento", "tema:compatibilidad"]),
    "D013|0": T([L("rubro:silla_gamer", n=[1, 2], d="Mar del Plata", dice="que aguante 120 kilos o mas, ancha",
                   a=SOLO_SL),
                 _f("escritorio en L", d="Mar del Plata"), _f("apoya pies", d="Mar del Plata")],
                temas=["tema:costo_envio"],
                temas_ok=["tema:envios", "tema:contenido_caja", "tema:especificaciones", "tema:soporte_configuracion",
                          "tema:stock_disponibilidad"]),
    "D014|0": T([L(IMP, dice="multifuncion a color, que escanee, de sistema continuo, por wifi desde el celular",
                   a={"modelo": ["G3110", "EcoTank", "Smart Tank", "DCP-T520W"], "con": ["wifi"]}),
                 _f("tinta de repuesto negra y de colores"), _f("papel fotografico a4")],
                temas_ok=["tema:asesoramiento", "tema:compatibilidad"]),
    "D015|0": T([L(NB, e=C, nom="Asus TUF Gaming F15", dice="con la rtx 4050, de 16 de ram",
                   a=[{"modelo": ["TUF Gaming F15"]}, "duda"]),
                 L(MEM, a=None, opc=True)],
                temas=["tema:garantia"],
                temas_ok=["tema:stock_disponibilidad", "tema:soporte_configuracion", "tema:especificaciones",
                          "tema:garantia_como_usar", "tema:compatibilidad"]),
    "D016|0": T([_f("dock o hub usb c"),
                 L(TE, dice="inalambricos con un solo receptor", a={"con": ["receptor_usb"], "marca": ["Logitech"]}),
                 L(M, dice="inalambricos con un solo receptor", a={"con": ["receptor_usb"], "marca": ["Logitech"]})],
                temas=["tema:compatibilidad"], temas_ok=["tema:asesoramiento", "tema:especificaciones"]),
    "D017|0": T([L(TAB, dice="pantalla grande, facil de usar, lo mas economico", o="orden:mas_barato", a=BARATO),
                 _f("funda con soporte"),
                 L(AU, dice="con cable comunes, lo mas economico", o="orden:mas_barato",
                   a={"con": ["jack_35"], "orden": "barato"})],
                temas_ok=["tema:asesoramiento", "tema:compatibilidad"]),
    "D018|0": T([L("rubro:ssd", e=C, nom="Kingston NV2", dice="de 500", a={"modelo_eq": "NV2 500GB"}),
                 L("rubro:ssd", n=[1, 2], e=C, nom="Kingston NV2", dice="de 1tb", a={"modelo_eq": "NV2 1TB"}),
                 L("rubro:almacenamiento_externo", e=C, dice="de 2tb, resistente a golpes",
                   a={"cap": 2000, "modelo": ["Canvio", "Expansion", "Elements", "One Touch", "My Passport", "T7",
                                              "Extreme Portable"]})],
                temas=["tema:mayoristas", "tema:compatibilidad"], temas_ok=["tema:especificaciones"]),
    "D019|0": T([L(M, dice="vertical para zurdo, si no hay ambidiestro ergonomico", a=NO),
                 _f("pad con apoya muneca de gel"),
                 L(TE, dice="ergonomico partido", a=NO)],
                temas_ok=["tema:stock_disponibilidad", "tema:asesoramiento"]),
    "D020|0": T([L(ROU, dice="wifi 6", a={"extra": "wifi 6"}),
                 L(ROU, dice="wifi 6, uno mas basico", a={"extra": "wifi 6"}),
                 L([ROU, FU], dice="repetidor o mesh", a={"modelo": ["Mesh"]}),
                 _f("cable de red cat 6 de 10 metros", n=2)],
                temas_ok=["tema:asesoramiento"]),
    "D021|0": T([_f("play 5 slim digital o con lectora"), _f("segundo joystick"), _f("fc 25")],
                pago=[[], [["efectivo", 100]], [["tarjeta", 100]]],
                temas=["tema:formas_pago"],
                temas_ok=["tema:cuotas", "tema:descuento_transferencia", "tema:promociones", "tema:retiro_local",
                          "tema:asesoramiento", "tema:stock_disponibilidad", "tema:precios_iva"]),
    "D022|0": T([_f("adaptador de 12 pines", e=C), L(FUE, e=C, dice="atx 3.0", a=SOLO_SL), _f("pasta termica buena")],
                temas=["tema:usados"],
                temas_ok=["tema:compatibilidad", "tema:asesoramiento", "tema:cambios", "tema:devoluciones",
                          "tema:stock_disponibilidad"]),
    "D023|0": T([L([NB, TAB, FU], e=C, a=None), L([NB, TAB, FU], e=C, a=None, opc=True),
                 L([NB, TAB, FU], e=C, a=None, opc=True)],
                temas=["tema:asesoramiento"], temas_ok=["tema:especificaciones"]),
    "D024|0": T([L(PAR, n=[1, 2], dice="con subwoofer, que suenen fuerte", a=[{"extra": "2.1"}, {"modelo": ["Z906"]}]),
                 L(PAR, nom="JBL Flip", dice="bluetooth portatil resistente al agua", a={"modelo": ["Flip"]}),
                 L(PAR, nom="JBL Charge", dice="bluetooth portatil resistente al agua", a={"modelo": ["Charge"]},
                   opc=True)],
                temas_ok=["tema:especificaciones", "tema:compatibilidad", "tema:asesoramiento"]),
    "D025|0": T([L([FU, WEB], dice="camara de seguridad wifi para el patio", a=NO),
                 L([FU, WEB], dice="camara de seguridad para adentro que se mueva", a=NO),
                 _f("tarjeta micro sd de 128", n=2)],
                temas_ok=["tema:compatibilidad", "tema:especificaciones", "tema:stock_disponibilidad"]),
    # 2-dic, FICHA 122 seccion 7: el G24F 2 es el unico que cumple y tiene stock cero. Ofrecer un agotado es afirmar
    # algo falso: lo correcto es no hay, con el agotado informado. `tests/test_oro_con_stock.py` lo cuida.
    "D026|0": T([L(MON, dice="gamer de 24 de 180hz, ips, no el va", a=NO),
                 _f("soporte de pared para monitor")],
                temas=["tema:compatibilidad"], temas_ok=["tema:especificaciones"]),
    "D027|0": T([L(MEM, n=2, dice="de 8 ddr4 3200, iguales a las hyperx fury que tengo",
                   a={"cap": 8, "con": ["ranura_ddr4"], "modelo": ["3200"]})],
                temas_ok=["tema:soporte_configuracion", "tema:asesoramiento", "tema:defectuoso",
                          "tema:compatibilidad"]),
    "D028|0": T([L(M, e=C, dice="gamer bueno, hasta 80 lucas", a={"max": 80000}),
                 _f("mousepad grande con luces", e=C),
                 L(AU, e=C, dice="headset, hasta 80 lucas", a={"max": 80000})],
                temas=["tema:envoltorio_regalo"], temas_ok=["tema:asesoramiento"]),
    "D029|0": T([_f("ups que aguante 10 minutos"), _f("zapatilla con proteccion y usb")],
                temas_ok=["tema:asesoramiento", "tema:compatibilidad"]),
    "D030|0": T([L([FU, TE], n=5, d=CABA, nom="Logitech MK270", a=NO),
                 L([M, FU], n=5, d=CABA, nom="Logitech MK270", a=NO, opc=True),
                 _f("mouse pad liso", n=5, d=CABA),
                 L(WEB, n=5, d=CABA, nom="Logitech C270", a={"modelo_eq": "C270 HD"})],
                temas=["tema:factura", "tema:mayoristas"],
                temas_ok=["tema:stock_disponibilidad", "tema:envios", "tema:costo_envio", "tema:datos_fiscales"]),
    "D031|0": T([L(MON, dice="de 27, 4k", a=NO), _f("adaptador usb c a hdmi y usb"), _f("soporte para notebook")],
                temas=["tema:compatibilidad"], temas_ok=["tema:especificaciones", "tema:asesoramiento"]),
    "D032|0": T([_f("celular con buena bateria y letra grande", d="Junin"), _f("protector de pantalla", d="Junin"),
                 _f("funda", d="Junin")],
                temas_ok=["tema:soporte_configuracion", "tema:asesoramiento", "tema:envios"]),
    "D033|0": T([_f("pc de escritorio para oficina", n=2), L(FU, n=2, dice="windows original", a=NO, opc=True),
                 L(MON, n=2, dice=_ofi), L(TE, n=2, dice=_ofi), L(M, n=2, dice=_ofi),
                 L(IMP, dice="laser blanco y negro, para compartir en red", a={"modelo_eq": "HL-1212W"})],
                temas_ok=["tema:asesoramiento", "tema:marcas_originales"]),
    "D034|0": T([L(PV, e=C, nom="Asus Dual RTX 4060 Ti", dice="de 16gb", a=NO),
                 L(PV, e=C, nom="RTX 4060 Ti", dice="de 8gb", a={"modelo": ["RTX 4060 Ti"]}, opc=True)],
                temas=["tema:usados"],
                temas_ok=["tema:asesoramiento", "tema:especificaciones", "tema:stock_disponibilidad"]),
    "D035|0": T([L(AU, e=C, nom="Sony WH-1000XM5", a={"modelo_eq": "WH-1000XM5"}),
                 L(AU, e=C, nom="Sony WH-1000XM4", a=NO),
                 _f("estuche rigido", e=C), _f("adaptador de avion de dos pines", e=C)],
                temas=["tema:especificaciones"],
                temas_ok=["tema:contenido_caja", "tema:asesoramiento", "tema:compatibilidad",
                          "tema:stock_disponibilidad"]),
    "D036|0": T([L([FU, "rubro:cooler"], dice="base refrigerante para notebook de 17", a=NO),
                 _f("pasta termica"),
                 L(M, dice="gamer con cable", a={"con_no": ["bluetooth", "receptor_usb"]}),
                 _f("pad grande")],
                temas_ok=["tema:asesoramiento", "tema:compatibilidad"]),
    "D037|0": T([L(MON, dice="2 hdmi 2.1, 4k a 120hz, de 32 o 43 pulgadas, con parlantes", a=NO),
                 L([FU, PAR], dice="barra de sonido barata", a=NO, opc=True)],
                temas_ok=["tema:compatibilidad", "tema:especificaciones"]),
    "D038|0": T([L([FU, IMP], dice="impresora termica de tickets", a=NO), _f("lector de codigo de barras inalambrico"),
                 _f("cajon de dinero"), _f("etiquetadora", e=C)],
                temas_ok=["tema:compatibilidad", "tema:stock_disponibilidad"]),
    "D039|0": T([L(PV, nom="RTX 5070", a=NO), L([PV, FU], e=C, dice="usada barata", a=None, opc=True)],
                temas=["tema:reservas", "tema:usados"],
                temas_ok=["tema:reposicion_stock", "tema:stock_disponibilidad", "tema:asesoramiento"]),
    "D040|0": T([L(MON, a=None, opc=True),
                 L(M, e=P, nom="Logitech G305", dice="negro", a={"modelo": ["G305"], "color": "Negro"}),
                 _f("cable hdmi de 3 metros")],
                temas_ok=["tema:defectuoso", "tema:cambios", "tema:garantia", "tema:devoluciones", "tema:envios",
                          "tema:costo_envio"]),
}

PARTES.update({
    "sfx de 750": ([], ["sfx", "de 750"], False),
    "que no agarre el ruido del teclado mecanico": ([], ["que no agarre el ruido del teclado mecanico"], True),
    "que se vea bien con poca luz": ([], ["que se vea bien con poca luz"], True),
    "que aguante 120 kilos o mas, ancha": ([], ["que aguante 120 kilos o mas", "ancha"], True),
    "multifuncion a color, que escanee, de sistema continuo, por wifi desde el celular": (
        ["atributo:wifi"], ["multifuncion", "que imprima fotos a color", "que escanee", "de sistema continuo"], True),
    "con la rtx 4050, de 16 de ram": ([], ["con la rtx 4050", "16 de ram"], True),
    "inalambricos con un solo receptor": (["atributo:inalambrico"], ["con un solo receptor para los dos"], True),
    "pantalla grande, facil de usar, lo mas economico": ([], ["pantalla grande", "facil de usar"], True),
    "con cable comunes, lo mas economico": (["atributo:con_cable"], [], False),
    "de 500": ([], ["de 500"], False),
    "de 2tb, resistente a golpes": ([], ["de 2tb", "resistente a golpes"], True),
    "vertical para zurdo, si no hay ambidiestro ergonomico": (
        [], ["vertical", "para zurdo", "si no hay zurdo, ambidiestro ergonomico"], True),
    "ergonomico partido": ([], ["ergonomico partido"], True),
    "wifi 6": ([], ["wifi 6"], False),
    "wifi 6, uno mas basico": ([], ["wifi 6", "uno mas basico"], True),
    "repetidor o mesh": ([], ["repetidor o mesh"], False),
    "atx 3.0": ([], ["atx 3.0"], True),
    "con subwoofer, que suenen fuerte": ([], ["con subwoofer", "que suenen fuerte"], True),
    "bluetooth portatil resistente al agua": (["atributo:bluetooth", "atributo:resistente_agua"], ["portatil"], False),
    "gamer de 24 de 180hz, ips, no el va": (["atributo:panel_ips", "preferencia:uso_gamer"],
                                            ["24 pulgadas", "180 hz"], False),
    "de 8 ddr4 3200, iguales a las hyperx fury que tengo": (
        [], ["de 8", "ddr4", "3200", "iguales a las hyperx fury que tengo"], True),
    "gamer bueno, hasta 80 lucas": (["preferencia:uso_gamer"], ["hasta 80 lucas", "lo que mas se vende"], True),
    "headset, hasta 80 lucas": ([], ["hasta 80 lucas", "lo que mas se vende"], True),
    "de 27, 4k": ([], ["27 pulgadas", "4k"], False),
    _ofi: (["preferencia:uso_oficina"], [], False),
    "laser blanco y negro, para compartir en red": ([], ["laser", "blanco y negro", "en red"], False),
    "de 16gb": ([], ["de 16gb"], False),
    "de 8gb": ([], ["de 8gb"], False),
    "gamer con cable": (["atributo:con_cable", "preferencia:uso_gamer"], [], False),
    "2 hdmi 2.1, 4k a 120hz, de 32 o 43 pulgadas, con parlantes": (
        [], ["2 hdmi 2.1", "4k", "120 hz", "de 32 o 43 pulgadas", "con parlantes"], False),
})
for _t in ORO_VAL.values():
    for _x in _t["lineas"]:
        if (_x["r"][0] if isinstance(_x["r"], list) else _x["r"]) != FU and _x["a"] is not None:
            _x["conc"], _x["conds"], _x["sl"] = PARTES[_x["dice"]]
