"""LA ULTIMA CHARLA DE PRODUCCION, 12-dic-2026, pedido de Martin. Solo lee.

Para ver que le contesto el formulario por WhatsApp: el documento de charla mas reciente de la tienda, su historia y el
estado del formulario. No escribe y no muestra el numero del cliente, porque la salida queda en el repo publico.

Corre en GitHub con la cuenta de servicio de la sonda: `/sonda ULTIMA_CHARLA` en el issue de las sondas.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def mostrar(tienda="verifika_prod"):
    from google.cloud import firestore
    db = firestore.Client()
    col = db.collection("tiendas").document(tienda).collection("conversaciones")
    docs = list(col.order_by("updated_at", direction=firestore.Query.DESCENDING).limit(1).stream())
    if not docs:
        print("sin charlas")
        return
    d = docs[0].to_dict() or {}
    print("charla del cliente terminado en " + docs[0].id[-2:] + ", actualizada " + str(d.get("updated_at")))
    for t in d.get("history") or []:
        print("\n" + str(t.get("role")).upper() + ":\n" + str(t.get("content")))
    est = d.get("formulario_estado")
    print("\nESTADO DEL FORMULARIO:")
    print(json.dumps(json.loads(est), ensure_ascii=False, indent=1) if est else "ninguno")


if __name__ == "__main__":
    mostrar(sys.argv[1] if len(sys.argv) > 1 else "verifika_prod")
