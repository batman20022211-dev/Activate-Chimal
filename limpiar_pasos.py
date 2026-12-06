
import os
import sys
from collections import defaultdict

from .app import app

CARPETA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(CARPETA, "app"))

from app.app import db, Usuario, RegistroPasos, MAX_PASOS_DIA 


def main():
    solo_listar = "--listar" in sys.argv

    with app.app_context():
        grupos = defaultdict(lambda: {"total": 0, "registros": []})
        for registro in RegistroPasos.query.all():
            grupo = grupos[(registro.usuario_id, registro.fecha)]
            grupo["total"] += registro.pasos
            grupo["registros"].append(registro)

        afectados = {k: v for k, v in grupos.items() if v["total"] > MAX_PASOS_DIA}
        if not afectados:
            print(f"No hay días por encima de {MAX_PASOS_DIA:,} pasos. Nada que limpiar.")
            return

        usuarios = {u.id: u for u in Usuario.query.all()}
        print(f"Días por encima de {MAX_PASOS_DIA:,} pasos: {len(afectados)}\n")
        for (usuario_id, fecha), grupo in sorted(afectados.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            usuario = usuarios.get(usuario_id)
            nombre = usuario.nombre if usuario else f"(usuario {usuario_id} ya no existe)"
            correo = usuario.correo if usuario else ""
            print(f"  {nombre} <{correo}>  {fecha.isoformat()}  "
                  f"total={grupo['total']:,}  registros={len(grupo['registros'])}")

        if solo_listar:
            print("\nModo --listar: no se borró nada.")
            return

        respuesta = input("\nSe borrarán TODOS los registros de esos días. Escribe SI para confirmar: ").strip()
        if respuesta != "SI":
            print("Cancelado. No se borró nada.")
            return

        borrados = 0
        for grupo in afectados.values():
            for registro in grupo["registros"]:
                db.session.delete(registro)
                borrados += 1
        db.session.commit()
        print(f"Listo. Se borraron {borrados} registros de {len(afectados)} días.")


if __name__ == "__main__":
    main()
