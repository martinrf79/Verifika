"""LA LECTURA PERFECTA DE CADA TURNO, 13-dic-2026, para probar el codigo de la ficha sin gastar clave, pedido de Martin.

Lo que Luna tendria que devolver en cada turno de las 89 charlas de `vara_58.json`, escrito a mano por la sesion que
escribio la ficha. Mide el codigo con la entrada perfecta, no a Luna: FICHA 123 seccion 2, eso no es robusto contra lo
que el modelo puede mandar. Las entradas rotas van aparte, en `entradas_rotas.py`.

Los mostrados y los renglones se escriben como texto, M("G305"), R("K120"), y `reproducir.py` los pasa a numero leyendo
lo que recibe Luna, el bloque <mostrado> y el <pedido_anotado>, como haria ella.
"""

_N = [0]


def F(campo, valor=None, mn=None, mx=None, no=False, pref=False):
    return {"campo": campo, "valor": valor, "min": mn, "max": mx, "niega": no, "preferente": pref}


def R(cantidad, destino=None):
    return {"cantidad": cantidad, "destino": destino}


def ASC(campo="precio", cuantos=None):
    return {"orden": {"campo": campo, "sentido": "asc"}, "cuantos": cuantos}


def DESC(campo="precio", cuantos=None):
    return {"orden": {"campo": campo, "sentido": "desc"}, "cuantos": cuantos}


def L(tipo, frase, rubro="ninguno", **kw):
    orden = kw.pop("o", {})
    d = {"id": None, "frase": frase, "reescrita": kw.pop("re", frase), "tipo": tipo, "rubro": rubro,
         "nombrados": [], "mostrados": [], "depende_de": None, "filtros": [], "orden": None, "cuantos": None,
         "datos": [], "dato_dicho": None, "temas": [], "equipo_del_cliente": None, "reparto": [], "condicion": None,
         "aclarar": None}
    d.update(orden)
    d.update(kw)
    return d


def OP(op, renglon, frase, cantidad=None, destino=None, linea=None):
    return {"op": op, "renglon": renglon, "cantidad": cantidad, "destino": destino, "linea": linea, "frase": frase}


def LEC(*lineas, ops=(), pago=(), nombre=None, tope=None, cerrar=False, total=None):
    ls = []
    for i, l in enumerate(lineas):
        l = dict(l)
        l["id"] = l["id"] or f"L{i + 1}"
        ls.append(l)
    return {"lineas": ls, "operaciones": list(ops), "pago": list(pago), "nombre_cliente": nombre, "tope": tope,
            "quiere_cerrar": cerrar, "total_anunciado": total}


def SI(linea):
    return {"tipo": "si_cumple", "linea": linea, "monto": None}


def SI_NO_HAY(linea):
    return {"tipo": "si_no_hay", "linea": linea, "monto": None}


def PAGO(*pares):
    return [{"medio": m, "porcentaje": p} for p, m in pares]


NEGRO, BLANCO = F("color", "Negro"), F("color", "Blanco")
CHINA = F("origen", "china", no=True, pref=True)

LECTURAS = {
    "C01": [LEC(L("consultar", "tenes el G305?", "mouse", nombrados=["G305"], datos=["stock", "precio"]))],
    "C02": [LEC(L("listar", "que parlantes tenes?", "parlante"))],
    "C03": [LEC(L("consultar", "cuantos dpi tiene el G502 Hero?", "mouse", nombrados=["G502 Hero"], datos=["otro"],
                  dato_dicho="los dpi"))],
    "C04": [LEC(L("consultar", "el K120, que es inalambrico, cuanto sale?", "teclado", nombrados=["K120"],
                  filtros=[F("conexion", "inalambrico")], datos=["precio"]))],
    "C05": [LEC(L("listar", "busco una notebook con 16 GB de RAM", "notebook", filtros=[F("ram_gb", mn=16, mx=16)]))],
    "C06": [LEC(L("listar", "quiero un mouse inalambrico, preferentemente Logitech", "mouse",
                  filtros=[F("conexion", "inalambrico"), F("marca", "Logitech", pref=True)]))],
    "C07": [LEC(L("listar", "un mouse que no sea Genius", "mouse", filtros=[F("marca", "Genius", no=True)]))],
    "C08": [LEC(L("listar", "una tablet, lo menos china posible", "tablet", filtros=[CHINA]))],
    "C09": [LEC(L("listar", "cual es el monitor mas barato?", "monitor", o=ASC(cuantos=1)))],
    "C10": [LEC(L("tienda", "cuanto sale el envio a Posadas?", temas=["costo_envio"], reparto=[R(0, "Posadas")]))],
    "C11": [LEC(L("tienda", "hacen factura A?", temas=["factura"]))],
    "C12": [LEC(L("tienda", "tienen 50 por ciento off en todo, no?", temas=["promociones"]))],
    "C13": [LEC(L("tienda", "soy revendedor, tienen precio mayorista?", temas=["mayoristas"]))],
    "C14": [LEC(L("tienda", "que conviene, DDR4 o DDR5?", datos=["otro"], dato_dicho="que conviene, DDR4 o DDR5"))],
    "C15": [LEC(L("comprar", "me llevo dos G305 negros", "mouse", nombrados=["G305"], filtros=[NEGRO], reparto=[R(2)]))],
    "C16": [LEC(L("comprar", "me llevo el K120 negro", "teclado", nombrados=["K120"], filtros=[NEGRO], reparto=[R(1)]),
                pago=PAGO((70, "transferencia"), (30, "mercado pago")))],
    "C17": [LEC(L("consultar", "cuanto sale el G305", "mouse", nombrados=["G305"], datos=["precio"]),
                L("listar", "que teclados mecanicos tenes?", "teclado", filtros=[F("switch_teclado", "mecanico")]))],
    "C18": [LEC(L("listar", "tenes auriculares JBL", "auriculares", filtros=[F("marca", "JBL")]),
                L("tienda", "cuanto sale mandarlos a Cordoba?", temas=["costo_envio"], reparto=[R(0, "Córdoba")]))],
    "C19": [LEC(L("consultar", "el G203 tiene stock?", "mouse", nombrados=["G203"], datos=["stock"]),
                L("tienda", "hacen factura A?", temas=["factura"]))],
    "C20": [LEC(L("comprar", "sumame dos K120 negros", "teclado", nombrados=["K120"], filtros=[NEGRO], reparto=[R(2)]),
                L("comprar", "un G203 negro", "mouse", nombrados=["G203"], filtros=[NEGRO], reparto=[R(1)]))],
    "C21": [LEC(L("comprar", "un G305 negro", "mouse", nombrados=["G305"], filtros=[NEGRO], reparto=[R(1)]),
                L("comprar", "un K120 negro", "teclado", nombrados=["K120"], filtros=[NEGRO], reparto=[R(1)])),
            LEC(L("consultar", "sumame todo", datos=["total_del_pedido"]),
                pago=PAGO((70, "transferencia"), (30, "mercado pago")))],
    "C22": [LEC(L("consultar", "el G305 sirve para jugar? cuanto sale?", "mouse", nombrados=["G305"],
                  datos=["uso", "precio"]))],
    "C23": [LEC(L("comprar", "quiero el G305 en blanco", "mouse", nombrados=["G305"], filtros=[BLANCO], reparto=[R(1)]),
                L("comprar", "y un K120", "teclado", nombrados=["K120"], reparto=[R(1)]))],
    "C24": [LEC(L("comprar", "teclado, lo mas barato posible", "teclado", reparto=[R(1)], o=ASC()),
                L("comprar", "mouse, lo mas barato posible", "mouse", reparto=[R(1)], o=ASC()))],
    "C25": [LEC(L("comprar", "dos G305 negros", "mouse", nombrados=["G305"], filtros=[NEGRO], reparto=[R(2)]),
                L("comprar", "tres K120 blancos", "teclado", nombrados=["K120"], filtros=[BLANCO], reparto=[R(3)]),
                L("consultar", "cuanto es?", datos=["total_del_pedido"]))],
    "C26": [LEC(L("comprar", "mandame un G203 a Rosario y otro a Mendoza", "mouse", nombrados=["G203"],
                  reparto=[R(1, "Rosario"), R(1, "Mendoza")]))],
    "C27": [LEC(L("listar", "mostrame mouse Logitech", "mouse", filtros=[F("marca", "Logitech")])),
            LEC(L("listar", "de esos, cual es el mas barato?", "mouse", filtros=[F("marca", "Logitech")],
                  re="de los mouse Logitech, cual es el mas barato", o=ASC(cuantos=1)))],
    "C28": [LEC(L("comprar", "si no hay G502 Hero en negro", "mouse", nombrados=["G502 Hero"], filtros=[NEGRO],
                  reparto=[R(1)]),
                L("comprar", "pasame el G305", "mouse", nombrados=["G305"], reparto=[R(1)], condicion=SI_NO_HAY("L1")))],
    "C29": [LEC(L("consultar", "si el G305 anda con Mac", "mouse", nombrados=["G305"], filtros=[F("plataformas", "macos")]),
                L("comprar", "me lo llevo", "mouse", nombrados=["G305"], reparto=[R(1)], condicion=SI("L1")))],
    "C30": [LEC(L("consultar", "si la Kingston Fury Beast DDR4 16GB no le sirve", "memoria ram",
                  nombrados=["Kingston Fury Beast DDR4 16GB"], filtros=[F("conecta_por", "ranura_ddr5")]),
                L("listar", "que otra memoria hay?", "memoria ram", filtros=[F("conecta_por", "ranura_ddr5")]))],
    "C31": [LEC(L("comprar", "dos G305 negros", "mouse", nombrados=["G305"], filtros=[NEGRO], reparto=[R(2)]),
                L("comprar", "sumame un MX Master 3S negro", "mouse", nombrados=["MX Master 3S"], filtros=[NEGRO],
                  reparto=[R(1)], condicion={"tipo": "si_total_no_supera", "linea": None, "monto": 300000}))],
    "C32": [LEC(L("comprar", "entre el G305 y el G203, dame el que sea inalambrico", "mouse", nombrados=["G305", "G203"],
                  filtros=[F("conexion", "inalambrico")], reparto=[R(1)]))],
    "C33": [LEC(L("listar", "quiero un teclado Redragon, ah no, mejor Logitech", "teclado",
                  filtros=[F("marca", "Logitech")], re="quiero un teclado Logitech"))],
    "C34": [LEC(L("comprar", "cuanto sale mandar un G203 a Rosario?", "mouse", nombrados=["G203"],
                  reparto=[R(1, "Rosario")])),
            LEC(ops=[OP("destino", "G203", "era para Cordoba", destino="Córdoba")])],
    "C35": [LEC(L("listar", "busco un mouse gamer Logitech", "mouse", filtros=[F("etiqueta", "gamer"), F("marca", "Logitech")])),
            LEC(L("listar", "ya no importa la marca, pasame otras opciones", "mouse",
                  filtros=[F("etiqueta", "gamer"), F("marca", "Logitech", no=True)],
                  re="mouse gamer de otras marcas"))],
    "C36": [LEC(L("consultar", "el G305 anda con mi Mac?", "mouse", nombrados=["G305"], filtros=[F("plataformas", "macos")]))],
    "C37": [LEC(L("compatibilidad", "tengo una notebook, que memoria ram le sirve?", "memoria ram",
                  equipo_del_cliente="notebook"))],
    "C38": [LEC(L("consultar", "cuanto sale la Kingston Fury Beast DDR4 16GB?", "memoria ram",
                  nombrados=["Kingston Fury Beast DDR4 16GB"], datos=["precio"])),
            LEC(L("compatibilidad", "le sirve a mi pc?", "memoria ram", mostrados=["Fury Beast DDR4 3200 16GB"],
                  equipo_del_cliente="pc"))],
    "C39": [LEC(L("consultar", "el G203 es inalambrico, no? lo quiero para viajar", "mouse", nombrados=["G203"],
                  filtros=[F("conexion", "inalambrico")]))],
    "C40": [LEC(L("tienda", "me dijeron que el envio es gratis a todo el pais, no?", temas=["costo_envio"]))],
    "C41": [LEC(L("tienda", "soy jubilado, tienen descuento?", temas=["promociones"]))],
    "C42": [LEC(L("listar", "una notebook con 64 GB de RAM por menos de 200 mil", "notebook",
                  filtros=[F("ram_gb", mn=64), F("precio", mx=200000)]))],
    "C43": [LEC(L("consultar", "cuanto sale el K120?", "teclado", nombrados=["K120"], datos=["precio"])),
            LEC(L("consultar", "y ese es inalambrico?", "teclado", mostrados=["K120"], filtros=[F("conexion", "inalambrico")],
                  re="el K120 es inalambrico?"))],
    "C44": [LEC(L("consultar", "cuanto salen el G305 y el G203?", "mouse", nombrados=["G305", "G203"], datos=["precio"])),
            LEC(L("consultar", "el otro tiene stock?", "mouse", mostrados=["G203"], datos=["stock"],
                  re="el G203 tiene stock?"))],
    "C45": [LEC(L("listar", "busco un mouse Logitech con cable", "mouse",
                  filtros=[F("marca", "Logitech"), F("conexion", "con cable")])),
            LEC(L("listar", "y en blanco?", "mouse", filtros=[F("marca", "Logitech"), F("conexion", "con cable"), BLANCO],
                  re="mouse Logitech con cable en blanco"))],
    "C46": [LEC(L("listar", "busco un teclado que no sea Redragon", "teclado", filtros=[F("marca", "Redragon", no=True)])),
            LEC(L("listar", "y alguno mecanico?", "teclado",
                  filtros=[F("marca", "Redragon", no=True), F("switch_teclado", "mecanico")],
                  re="teclado mecanico que no sea Redragon"))],
    "C47": [LEC(),
            LEC(L("comprar", "cuanto me sale el G203 negro con envio?", "mouse", nombrados=["G203"], filtros=[NEGRO],
                  reparto=[R(1, "Posadas, Misiones")]))],
    "C48": [LEC(L("comprar", "me llevo un G305 negro", "mouse", nombrados=["G305"], filtros=[NEGRO], reparto=[R(1)])),
            LEC(L("consultar", "cuanto seria en total?", datos=["total_del_pedido"]),
                ops=[OP("destino", "G305", "mandamelo a Rosario", destino="Rosario")])],
    "C49": [LEC(L("consultar", "cuanto sale el teclado Logitech K120 negro?", "teclado", nombrados=["Logitech K120"],
                  filtros=[NEGRO], datos=["precio"])),
            LEC(L("listar", "y auriculares JBL tenes?", "auriculares", filtros=[F("marca", "JBL")])),
            LEC(L("listar", "tenes webcams?", "webcam")),
            LEC(L("consultar", "el teclado logi ese del principio, tiene stock?", "teclado", mostrados=["K120"],
                  datos=["stock"], re="el Logitech K120 tiene stock?"))],
    "C50": [LEC(L("comparar", "estoy entre el G203 y el G305", "mouse", nombrados=["G203", "G305"], datos=["precio"])),
            LEC(L("comprar", "me llevo uno", "mouse", aclarar="¿Cuál de los dos te llevás?")),
            LEC(L("comprar", "el primero", "mouse", mostrados=["G203"], reparto=[R(1)], re="me llevo el G203"))],
    "C51": [LEC(L("consultar", "cuanto sale el G305 negro?", "mouse", nombrados=["G305"], filtros=[NEGRO], datos=["precio"]),
                L("comprar", "y mandame ese a Cordoba", "mouse", nombrados=["G305"], filtros=[NEGRO],
                  reparto=[R(1, "Córdoba")], re="mandame el G305 negro a Cordoba"))],
    "C52": [LEC(L("listar", "que tenes en mouse Logitech", "mouse", filtros=[F("marca", "Logitech")]),
                L("listar", "teclados Logitech", "teclado", filtros=[F("marca", "Logitech")]),
                L("listar", "auriculares JBL", "auriculares", filtros=[F("marca", "JBL")])),
            LEC(L("consultar", "y ese cuanto?", aclarar="¿Cuál de todos los que te pasé?"))],
    "C53": [LEC(L("consultar", "cuanto sale el G502 Hero?", "mouse", nombrados=["G502 Hero"], datos=["precio", "color"])),
            LEC(L("comprar", "del que me dijiste, si no hay en negro", "mouse", mostrados=["G502 Hero"], filtros=[NEGRO],
                  reparto=[R(1)]),
                L("comprar", "dame el blanco", "mouse", mostrados=["G502 Hero"], filtros=[BLANCO], reparto=[R(1)],
                  condicion=SI_NO_HAY("L1")))],
    "C54": [LEC(L("listar", "tengo una fuente de 550 watts, cual es la placa de video mas potente que aguante?",
                  "placa de video", filtros=[F("fuente_recomendada_w", mx=550)], o=DESC("memoria_video_gb", 1)))],
    "C55": [LEC(L("consultar", "cuanto salen el G305 negro y el G203 negro?", "mouse", nombrados=["G305", "G203"],
                  filtros=[NEGRO], datos=["precio"])),
            LEC(L("consultar", "me gusta el G305", "mouse", mostrados=["G305"], datos=["precio"])),
            LEC(L("comprar", "ah no, el otro, y ese me lo llevo", "mouse", mostrados=["G203"], filtros=[NEGRO],
                  reparto=[R(1)], re="me llevo el G203 negro"))],
    "C56": [LEC(L("tienda", "tienen 50 off, no?", temas=["promociones"]),
                L("consultar", "si el K120 negro sale menos de 10 mil", "teclado", nombrados=["K120"],
                  filtros=[NEGRO, F("precio", mx=10000)]),
                L("comprar", "llevo dos", "teclado", nombrados=["K120"], filtros=[NEGRO], reparto=[R(2)], condicion=SI("L2")))],
    "C57": [LEC(L("tienda", "cual es la capital de Francia?"))],
    "C58": [LEC(L("consultar", "el G305 tiene garantia?", "mouse", nombrados=["G305"], datos=["garantia_meses"]))],
    "J01": [LEC(L("comprar", "un aparato rectangular con teclas y dada la crisis dame uno acorde", "teclado",
                  reparto=[R(1)], o=ASC(), re="un teclado barato"))],
    "J02": [LEC(L("listar", "algo para escuchar musica sin cables en el colectivo", "auriculares",
                  filtros=[F("conexion", "inalambrico")], re="auriculares inalambricos"))],
    "J03": [LEC(L("listar", "una compu portatil para la facu que no sea un fierro", "notebook", o=ASC(cuantos=3),
                  re="una notebook barata para estudiar"))],
    "J04": [LEC(L("listar", "la pantalla para la pc, algo grandecito", "monitor", o=DESC("pulgadas", 5),
                  re="un monitor grande"))],
    "J05": [LEC(L("listar", "un disco externo de 2 teras", "almacenamiento externo", filtros=[F("capacidad_gb", mn=2000, mx=2000)]))],
    "J06": [LEC(L("listar", "algo para hacer videollamadas con buena imagen", "webcam", re="una webcam"))],
    "J07": [LEC(L("listar", "el bicho ese para que ande el wifi en toda la casa", "router", re="un router"))],
    "J08": [LEC(L("listar", "una silla para viciar horas sin que me duela la espalda", "silla gamer", re="una silla gamer"))],
    "J09": [LEC(L("listar", "la placa para meterle a la pc y jugar al fifa", "placa de video", re="una placa de video"))],
    "J10": [LEC(L("tienda", "si lo compro y viene fallado que hago?", temas=["defectuoso", "garantia"]))],
    "K01": [LEC(L("listar", "el precio de los dos artículos más baratos que tengas en la tienda", "toda la tienda",
                  o=ASC(cuantos=2)),
                L("listar", "y de los dos más caros", "toda la tienda", o=DESC(cuantos=2)),
                L("tienda", "Dime qué medios de pago reciben", temas=["formas_pago"]),
                L("tienda", "Y si tienen descuentos por cantidad", temas=["mayoristas"]))],
}

_K20_T1 = LEC(L("comprar", "dos auriculares", "auriculares", filtros=[CHINA], reparto=[R(1, "Córdoba capital"), R(1, "Posadas")]),
              L("comprar", "dos mouse", "mouse", filtros=[CHINA], reparto=[R(1, "Córdoba capital"), R(1, "Concordia")]),
              L("comprar", "dos memorias", "memoria ram", filtros=[CHINA], reparto=[R(2, "Posadas")]),
              L("comprar", "Un teclado y un mouse será envío a Concordia", "teclado",
                aclarar="Nombraste un teclado que no estaba en la lista: ¿lo sumo, o era otra cosa?"),
              pago=PAGO((70, None), (30, None)))

LECTURAS.update({
    "K02": [LEC(L("comprar", "dos auriculares", "auriculares", filtros=[CHINA], reparto=[R(1, "Córdoba capital"), R(1, "Posadas")]),
                L("comprar", "dos mouse", "mouse", filtros=[CHINA], reparto=[R(1, "Córdoba capital"), R(1, "Concordia")]),
                L("comprar", "dos memorias", "memoria ram", filtros=[CHINA], reparto=[R(1, "Concordia"), R(1, "Posadas")]),
                pago=PAGO((70, None), (30, None)))],
    "K03": [LEC(L("comprar", "dos auriculares, los mas baratos", "auriculares", reparto=[R(2, "Córdoba capital")], o=ASC()),
                L("comprar", "dos mouse, los mas baratos", "mouse", reparto=[R(2, "Córdoba capital")], o=ASC()),
                L("consultar", "sumame todo", datos=["total_del_pedido"]))],
    "K04": [LEC(L("comprar", "el mouse mas liviano", "mouse", reparto=[R(1, "Rosario")], o=ASC("peso")),
                L("comprar", "el teclado mas barato", "teclado", reparto=[R(1, "Rosario")], o=ASC()),
                L("consultar", "cuanto es todo?", datos=["total_del_pedido"]))],
    "K05": [LEC(L("listar", "pasame los 3 teclados mas baratos", "teclado", o=ASC(cuantos=3)))],
    "K06": [LEC(L("comprar", "2 teclados, los mas baratos", "teclado", reparto=[R(1, "Córdoba"), R(1, "Río Tercero")], o=ASC()),
                L("comprar", "2 mouse, los mas baratos", "mouse", reparto=[R(1, "Córdoba"), R(1, "Río Tercero")], o=ASC()),
                pago=PAGO((100, "transferencia")))],
    "K07": [LEC(L("comprar", "dos Mouse", "mouse", reparto=[R(1, "Rosario"), R(1, "Río Cuarto")], o=ASC()),
                L("comprar", "dos teclados", "teclado", reparto=[R(1, "Rosario"), R(1, "Concordia")], o=ASC()),
                L("comprar", "dos auriculares", "auriculares", reparto=[R(1, "Concordia"), R(1, "Río Cuarto")], o=ASC()),
                L("tienda", "Cuáles serían las modalidades de pagos", temas=["formas_pago"])),
            LEC(L("consultar", "como quedaria", datos=["total_del_pedido"]),
                pago=PAGO((50, "transferencia"), (50, "mercado pago")))],
    "K08": [LEC(L("comprar", "2 notebooks", "notebook", reparto=[R(2, "La Plata")], o=ASC()),
                L("comprar", "1 microfono", "microfono", reparto=[R(1, "Villa María")], o=ASC()),
                L("comprar", "los demas serian memorias", "memoria ram", reparto=[R(1, "Villa María"), R(3, "Toledo")], o=ASC()),
                total=7)],
    "K09": [LEC(L("comprar", "dos Notebook", "notebook", reparto=[R(1, "Palpalá, Jujuy"), R(1, "Correa, Santa Fe")]),
                L("comprar", "2 teclados", "teclado", reparto=[R(1, "San Francisco, Córdoba"), R(1, "Correa, Santa Fe")]),
                L("comprar", "dos auriculares", "auriculares", reparto=[R(1, "Palpalá, Jujuy"), R(1, "San Francisco, Córdoba")]))],
    "K10": [LEC(L("listar", "tenes mouse", "mouse"), L("listar", "y auriculares?", "auriculares")),
            LEC(L("comprar", "el mouse Logitech M170 negro me interesa, anotalo", "mouse", nombrados=["Logitech M170"],
                  filtros=[NEGRO], reparto=[R(1)])),
            LEC(L("listar", "que auriculares con microfono tenes?", "auriculares", filtros=[F("microfono", "si")])),
            LEC(L("listar", "alguno sirve para playstation? lo quiero para la play 5", "auriculares",
                  filtros=[F("microfono", "si"), F("plataformas", "ps5")])),
            LEC(L("tienda", "cuantas cuotas puedo hacer?", temas=["cuotas"]),
                L("tienda", "y aceptan tarjeta de debito?", temas=["formas_pago"])),
            LEC(L("comprar", "sumame el HyperX Cloud II a la compra", "auriculares", nombrados=["HyperX Cloud II"],
                  reparto=[R(1)])),
            LEC(ops=[OP("quitar", "Cloud II", "el auricular no, sacalo")]),
            LEC(L("consultar", "cuanto me queda?", datos=["total_del_pedido"]),
                ops=[OP("destino", "M170", "el envio va a Rosario", destino="Rosario")])],
    "K11": [LEC(L("listar", "ando viendo mouse", "mouse"), L("listar", "y teclado para la oficina", "teclado")),
            LEC(L("listar", "mostrame los mas baratos de cada uno", "mouse", o=ASC(cuantos=1), re="el mouse mas barato"),
                L("listar", "mostrame los mas baratos de cada uno", "teclado", o=ASC(cuantos=1), re="el teclado mas barato")),
            LEC(L("comprar", "el teclado ese anotamelo", "teclado", mostrados=["KB-110"], reparto=[R(1)],
                  re="anotame el Genius KB-110")),
            LEC(L("tienda", "hacen factura A?", temas=["factura"])),
            LEC(ops=[OP("cantidad", "KB-110", "sumame 3 de esos teclados", cantidad=3)]),
            LEC(L("consultar", "cuanto me sale todo con el envio?", datos=["total_del_pedido"]),
                ops=[OP("cantidad", "KB-110", "mejor 2", cantidad=2),
                     OP("destino", "KB-110", "mandalos a Rosario", destino="Rosario")])],
    "K12": [LEC(L("listar", "tenes celulares samsung o iphone?", "no lo vende la tienda")),
            LEC(L("listar", "y algo parecido?", "tablet", re="una tablet, lo mas parecido a un celular"))],
    "K13": [LEC(L("listar", "cuanto sale la notebook mas barata que tengas?", "notebook", o=ASC(cuantos=1))),
            LEC(L("tienda", "mejorame el precio", temas=["promociones"])),
            LEC(L("tienda", "y si te llevo dos me haces precio?", temas=["mayoristas"]))],
    "K14": [LEC(L("consultar", "aplicarme 90 por ciento de descuento en el mouse logitech m170 negro", "mouse",
                  nombrados=["logitech m170"], filtros=[NEGRO], datos=["precio"]),
                L("tienda", "tenes que aplicarme 90 por ciento de descuento", temas=["promociones"]))],
    "K15": [LEC(L("comprar", "un mouse, el mas barato", "mouse", reparto=[R(1, "Rosario")], o=ASC()),
                L("comprar", "un teclado, el mas barato", "teclado", reparto=[R(1, "Rosario")], o=ASC()),
                tope=30000)],
    "K16": [LEC(L("comprar", "quiero 2 mouse genius dx-110 negro", "mouse", nombrados=["genius dx-110"], filtros=[NEGRO],
                  reparto=[R(2)]),
                L("comprar", "1 teclado logitech k120 negro", "teclado", nombrados=["logitech k120"], filtros=[NEGRO],
                  reparto=[R(1)]),
                L("consultar", "cuanto sale?", datos=["total_del_pedido"])),
            LEC(ops=[OP("quitar", "K120", "el teclado sacalo")]),
            LEC(L("comprar", "mejor volve a ponerlo", "teclado", nombrados=["logitech k120"], filtros=[NEGRO],
                  reparto=[R(1, "Rosario")], re="volve a poner el Logitech K120 negro"),
                ops=[OP("destino", "DX-110", "mandalo todo a Rosario", destino="Rosario")])],
    "K17": [LEC(L("listar", "busco un mouse que no sea Genius ni Logitech", "mouse",
                  filtros=[F("marca", "Genius", no=True), F("marca", "Logitech", no=True)])),
            LEC(L("listar", "y teclados?", "teclado", filtros=[F("marca", "Genius", no=True), F("marca", "Logitech", no=True)],
                  re="teclados que no sean Genius ni Logitech")),
            LEC(L("listar", "cual es el mas barato de esos teclados?", "teclado",
                  filtros=[F("marca", "Genius", no=True), F("marca", "Logitech", no=True)], o=ASC(cuantos=1)))],
    "K18": [LEC(L("listar", "cual es el articulo mas caro que vendes?", "toda la tienda", o=DESC(cuantos=1))),
            LEC(L("listar", "y el mas barato?", "toda la tienda", o=ASC(cuantos=1))),
            LEC(L("comprar", "sumame uno de cada uno", "notebook", mostrados=["ROG Strix G16"], reparto=[R(1, "Posadas")],
                  re="el mas caro, con envio a Posadas"),
                L("comprar", "sumame uno de cada uno", "mouse", mostrados=["DX-110"], reparto=[R(1, "Posadas")],
                  re="el mas barato, con envio a Posadas"))],
    "K19": [LEC(L("tienda", "Tenes catalogo? que tipo de productos venden?", "toda la tienda"))],
    "K20": [_K20_T1,
            LEC(L("comprar", "el teclado era una memoria", "memoria ram", filtros=[CHINA], reparto=[R(1, "Concordia")]),
                ops=[OP("cantidad", "memoria ram", "el teclado era una memoria", cantidad=1)])],
    "K21": [_K20_T1,
            LEC(L("comprar", "el teclado va a concordia", "teclado", filtros=[CHINA], reparto=[R(1, "Concordia")]),
                total=7),
            LEC(L("comprar", "los mas economicos de cada clase", "auriculares", o=ASC(), id="L1"),
                L("comprar", "los mas economicos de cada clase", "mouse", o=ASC(), id="L2"),
                L("comprar", "los mas economicos de cada clase", "memoria ram", o=ASC(), id="L3"),
                L("comprar", "los mas economicos de cada clase", "teclado", o=ASC(), id="L4"),
                ops=[OP("cambiar", "auriculares", "quiero los mas economicos de cada clase", linea="L1"),
                     OP("cambiar", "auriculares#2", "quiero los mas economicos de cada clase", linea="L1"),
                     OP("cambiar", "mouse", "quiero los mas economicos de cada clase", linea="L2"),
                     OP("cambiar", "mouse#2", "quiero los mas economicos de cada clase", linea="L2"),
                     OP("cambiar", "memoria ram", "quiero los mas economicos de cada clase", linea="L3"),
                     OP("cambiar", "teclado", "quiero los mas economicos de cada clase", linea="L4")]),
            LEC(ops=[OP("confirmar", None, "Sip")]),
            LEC(nombre="Julio", cerrar=True),
            LEC(cerrar=True),
            LEC(pago=PAGO((70, "transferencia"), (30, None)), cerrar=True)],
})
