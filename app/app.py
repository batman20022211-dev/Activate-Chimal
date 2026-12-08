from flask import Flask, render_template, request, abort, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, inspect
import urllib.request
import urllib.error
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
import base64
import json
import os
import re
import secrets
from datetime import datetime, timedelta, date
from rutinas import AVISO, OPCIONES, generar_rutina, limpiar_respuestas, respuestas_iniciales
app = Flask(__name__)
# En Render se definen SECRET_KEY y DATABASE_URL (Neon). En tu computadora, sin variables, usa SQLite.
app.secret_key = os.environ.get("SECRET_KEY", "clave-solo-para-desarrollo-local")
_uri = os.environ.get("DATABASE_URL", "sqlite:///app.db")
if _uri.startswith("postgres://"):  # Neon entrega "postgres://", SQLAlchemy necesita "postgresql://"
    _uri = "postgresql://" + _uri[len("postgres://"):]
if _uri.startswith("postgresql://"):  # usa el driver psycopg2 que está en requirements.txt
    _uri = "postgresql+psycopg2://" + _uri[len("postgresql://"):]
app.config["SQLALCHEMY_DATABASE_URI"] = _uri
db = SQLAlchemy(app)
META_PASOS = 6000
# Tope de pasos por día (por registro y en total del día). Evita capturas por error o valores imposibles.
MAX_PASOS_DIA = 100000
ADMIN_CORREO = "admin"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "123abc")
MAX_IMAGEN_BYTES = 2 * 1024 * 1024
app.config["MAX_CONTENT_LENGTH"] = MAX_IMAGEN_BYTES + 1024 * 1024
FIRMAS_IMAGEN = {
    "image/png": b"\x89PNG",
    "image/jpeg": b"\xff\xd8\xff",
    "image/gif": b"GIF8",
    "image/webp": b"RIFF",
}
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    edad = db.Column(db.Integer, nullable=False)
    ejercicio = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    codigo_hash = db.Column(db.String(255))
    codigo_expira = db.Column(db.DateTime)
    codigo_intentos = db.Column(db.Integer, default=0)
    peso = db.Column(db.Float)       # kg; None en cuentas creadas antes de este cambio
    altura = db.Column(db.Integer)   # cm; se fija al registrarse
class Progreso(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    ejercicio = db.Column(db.String(100), nullable=False)
    repeticiones = db.Column(db.Integer, nullable=False)
class RegistroPasos(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    pasos = db.Column(db.Integer, nullable=False)
class TokenApp(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    token = db.Column(db.String(64), unique=True, nullable=False)
class PreferenciasVisuales(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), unique=True, nullable=False)
    datos = db.Column(db.Text, nullable=False)
class AvatarUsuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), unique=True, nullable=False)
    datos = db.Column(db.Text, nullable=False)  # JSON con estilos y colores del avatar
class Noticia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    imagen = db.Column(db.Text)  # "data:image/png;base64,...." o None
class RutinaUsuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), unique=True, nullable=False)
    datos = db.Column(db.Text, nullable=False)  # JSON con las respuestas del cuestionario de rutina
def pasos_del_dia(usuario, dia):
    filas = RegistroPasos.query.filter_by(usuario_id=usuario.id, fecha=dia).all()
    total = sum(f.pasos for f in filas)
    return {
        "total": total,
        "porcentaje": min(100, int(total * 100 / META_PASOS)),
        "meta_cumplida": total >= META_PASOS,
    }
def historial_pasos(usuario):
    filas = RegistroPasos.query.filter_by(usuario_id=usuario.id).all()
    dias = sorted({f.fecha for f in filas}, reverse=True)
    return [{"fecha": d, **pasos_del_dia(usuario, d)} for d in dias]
GRUPOS_EDAD = [
    (10, 14, 0.6),
    (15, 19, 0.8),
    (20, 39, 1.0),
    (40, 49, 0.9),
    (50, 59, 0.8),
    (60, 69, 0.7),
    (70, 80, 0.5),
]

EJERCICIOS_ACTIVO = [
    ("Sentadillas", 10, False),
    ("Flexiones de brazos", 10, False),
    ("Rodillas arriba alternadas", 10, True),
    ("Zancadas alternadas", 10, False),
]
EJERCICIOS_PRINCIPIANTE = [
    ("Sentadillas suaves", 10, False),
    ("Flexiones contra la pared", 10, False),
    ("Marcha en el lugar", 10, True),
    ("Elevación de talones", 10, False),
]

def factor_edad(edad):
    for inicio, fin, factor in GRUPOS_EDAD:
        if inicio <= edad <= fin:
            return factor
    return GRUPOS_EDAD[0][2] if edad < 10 else GRUPOS_EDAD[-1][2]

def es_activo(usuario):
    return usuario.ejercicio.strip().lower() in ("sí", "si")

def serie_del_usuario(usuario):
    base = EJERCICIOS_ACTIVO if es_activo(usuario) else EJERCICIOS_PRINCIPIANTE
    factor = factor_edad(usuario.edad)
    serie = []
    for nombre, reps, por_pierna in base:
        r = max(1, round(reps * factor))
        serie.append({
            "nombre": nombre,
            "reps": r,
            "por_pierna": por_pierna,
            "total": r * 2 if por_pierna else r,
        })
    return serie

def progreso_del_dia(usuario, dia):
    serie = serie_del_usuario(usuario)
    filas = Progreso.query.filter_by(usuario_id=usuario.id, fecha=dia).all()
    hechas = {}
    for f in filas:
        hechas[f.ejercicio] = hechas.get(f.ejercicio, 0) + f.repeticiones

    total = 0
    hecho = 0
    for ej in serie:
        ej["hecho"] = min(hechas.get(ej["nombre"], 0), ej["total"])
        total += ej["total"]
        hecho += ej["hecho"]

    porcentaje = int(hecho * 100 / total) if total else 0
    return {
        "serie": serie,
        "total": total,
        "hecho": hecho,
        "porcentaje": porcentaje,
        "completado": hecho >= total,
    }

def racha_del_usuario(usuario):
    hoy = date.today()
    dia = hoy if progreso_del_dia(usuario, hoy)["completado"] else hoy - timedelta(days=1)
    racha = 0
    while progreso_del_dia(usuario, dia)["completado"]:
        racha += 1
        dia -= timedelta(days=1)
    return racha
def leer_peso(texto):

    try:
        valor = float(str(texto).replace(",", "."))
    except ValueError:
        return None
    return round(valor, 1) if PESO_MIN <= valor <= PESO_MAX else None

def leer_altura(texto):

    texto = str(texto).strip()
    if not texto.isdigit():
        return None
    valor = int(texto)
    return valor if ALTURA_MIN <= valor <= ALTURA_MAX else None

def datos_imc(usuario):
    if usuario.peso is None or usuario.altura is None:
        return None
    imc = round(usuario.peso / (usuario.altura / 100) ** 2, 1)
    if imc < 18.5:
        categoria = "Bajo peso"
    elif imc < 25:
        categoria = "Peso normal"
    elif imc < 30:
        categoria = "Sobrepeso"
    else:
        categoria = "Obesidad"
    return {"valor": imc, "categoria": categoria}

def usuario_actual():
    uid = session.get("usuario_id")
    return db.session.get(Usuario, uid) if uid else None

def admin_requerido(vista):
    @wraps(vista)
    def envuelta(*args, **kwargs):
        if not session.get("admin"):
            flash("Inicia sesión como administrador.")
            return redirect(url_for("sesion"))
        return vista(*args, **kwargs)
    return envuelta

def sesion_requerida(vista):
    @wraps(vista)
    def envuelta(*args, **kwargs):
        if usuario_actual() is None and not session.get("admin"):
            flash("Inicia sesión para continuar.")
            return redirect(url_for("sesion"))
        return vista(*args, **kwargs)
    return envuelta

def login_requerido(vista):
    @wraps(vista)
    def envuelta(*args, **kwargs):
        if usuario_actual() is None:
            flash("Inicia sesión para continuar.")
            return redirect(url_for("sesion"))
        return vista(*args, **kwargs)
    return envuelta

PESO_MIN, PESO_MAX = 20, 300
ALTURA_MIN, ALTURA_MAX = 100, 250

def migrar_columnas():
    existentes = {columna["name"] for columna in inspect(db.engine).get_columns("usuario")}
    if "peso" not in existentes:
        db.session.execute(text("ALTER TABLE usuario ADD COLUMN peso FLOAT"))
    if "altura" not in existentes:
        db.session.execute(text("ALTER TABLE usuario ADD COLUMN altura INTEGER"))
    db.session.commit()

with app.app_context():
    db.create_all()
    migrar_columnas()
@app.route("/cuenta")
def cuenta():
    return render_template("cuenta.html")
@app.route("/")
@app.route("/sesion")
def sesion():
    return render_template("sesion.html")
@app.route("/inicio")
@app.route("/inicio")
def inicio():
    usuario = usuario_actual()
    estado = progreso_del_dia(usuario, date.today()) if usuario else None
    racha = racha_del_usuario(usuario) if usuario else 0
    mostrar_intro = session.pop("mostrar_intro", False)
    return render_template("inicio.html", estado=estado, racha=racha, mostrar_intro=mostrar_intro)

@app.route("/ejercicios")
@login_requerido
def ejercicios():
    usuario = usuario_actual()
    hoy = progreso_del_dia(usuario, date.today())
    return render_template("ejercicios.html", hoy=hoy, racha=racha_del_usuario(usuario))

@app.route("/ejercicios/registrar", methods=["POST"])
@login_requerido
def registrar_ejercicio():
    usuario = usuario_actual()
    hoy = date.today()
    estado = progreso_del_dia(usuario, hoy)

    if request.form.get("accion") == "completar":
        for ej in estado["serie"]:
            faltan = ej["total"] - ej["hecho"]
            if faltan > 0:
                db.session.add(Progreso(usuario_id=usuario.id, fecha=hoy, ejercicio=ej["nombre"], repeticiones=faltan))
        db.session.commit()
        flash("Serie completada.")
        return redirect(url_for("ejercicios"))

    nombre = request.form.get("ejercicio", "")
    try:
        cantidad = int(request.form.get("repeticiones", "0"))
    except ValueError:
        cantidad = 0

    ej = next((e for e in estado["serie"] if e["nombre"] == nombre), None)
    if ej is None or cantidad <= 0:
        flash("Escribe un número válido de repeticiones.")
        return redirect(url_for("ejercicios"))

    cantidad = min(cantidad, ej["total"] - ej["hecho"])
    if cantidad <= 0:
        flash("Ese ejercicio ya está completo.")
        return redirect(url_for("ejercicios"))

    db.session.add(Progreso(usuario_id=usuario.id, fecha=hoy, ejercicio=nombre, repeticiones=cantidad))
    db.session.commit()
    return redirect(url_for("ejercicios"))

@app.route("/estadisticas")
@login_requerido
def estadisticas():
    usuario = usuario_actual()
    filas = Progreso.query.filter_by(usuario_id=usuario.id).all()
    dias = sorted({f.fecha for f in filas}, reverse=True)
    historial = []
    for dia in dias:
        estado = progreso_del_dia(usuario, dia)
        historial.append({"fecha": dia, "hecho": estado["hecho"], "total": estado["total"], "completado": estado["completado"]})
    return render_template("estadisticas.html",
                        hoy=progreso_del_dia(usuario, date.today()),
                        racha=racha_del_usuario(usuario),
                        historial=historial,
                        pasos_hoy=pasos_del_dia(usuario, date.today()),
                        pasos_historial=historial_pasos(usuario),
                        meta=META_PASOS)
@app.route("/deportes")
def deportes():
    return render_template("deportes.html", deportes=deportes)
@app.route("/prevencion")
def prevencion():
    return render_template("prevencion.html")
BREVO_URL = "https://api.brevo.com/v3/smtp/email"
REMITENTE_CORREO = "activatechimal@gmail.com"  # debe estar verificado en Brevo
REMITENTE_NOMBRE = "Activate+Chimal"

def enviar_correo(asunto, cuerpo, reply_to=None, destino=None):
    api_key = os.environ.get("BREVO_API_KEY")
    destino = destino or os.environ.get("CORREO_CONTACTO")
    if not api_key or not destino:
        print(f"[CORREO SIN CONFIGURAR] Para: {destino}\nAsunto: {asunto}\n{cuerpo}")
        return False
    datos = {
        "sender": {"name": REMITENTE_NOMBRE, "email": REMITENTE_CORREO},
        "to": [{"email": destino}],
        "subject": asunto,
        "textContent": cuerpo,
    }
    if reply_to:
        datos["replyTo"] = {"email": reply_to}
    peticion = urllib.request.Request(
        BREVO_URL,
        data=json.dumps(datos).encode("utf-8"),
        method="POST",
        headers={"api-key": api_key, "content-type": "application/json", "accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=15) as respuesta:
            return 200 <= respuesta.status < 300
    except (urllib.error.URLError, OSError) as error:  # HTTPError también entra aquí
        print(f"[CORREO] Error al enviar: {error}")
        return False

@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    if request.method == "POST":
        nombre = " ".join(request.form.get("nombre", "").split())[:80]
        email = request.form.get("email", "").strip()[:120]
        mensaje = request.form.get("mensaje", "").strip()[:2000]
        if not nombre or not mensaje or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            flash("Completa todos los campos con un correo válido.")
        elif enviar_correo(f"Contacto desde la app: {nombre}",
                           f"Nombre: {nombre}\nCorreo: {email}\n\n{mensaje}", reply_to=email):
            flash("¡Gracias! Tu mensaje fue enviado.")
            return redirect(url_for("contacto"))
        else:
            flash("No pudimos enviar tu mensaje. Intenta más tarde.")
    return render_template("contacto.html")

DEPORTES_INFO = {
    "futbol": {
        "nombre": "Fútbol",
        "imagen": "f1.1.svg",
        "descripcion": "Deporte de equipo que se juega con un balón entre dos equipos de 11 jugadores. El objetivo es meter el balón en la portería contraria sin usar las manos.",
        "beneficios": ["Mejora la resistencia cardiovascular", "Fortalece piernas y coordinación", "Fomenta el trabajo en equipo"],
    },
    "basquetbol": {
        "nombre": "Básquetbol",
        "imagen": "f1.2.svg",
        "descripcion": "Equipos de cinco jugadores que intentan anotar encestando el balón en un aro. Se juega con las manos y cada canasta vale 2 o 3 puntos.",
        "beneficios": ["Mejora la agilidad y los reflejos", "Desarrolla la coordinación mano-ojo", "Aumenta la capacidad de salto"],
    },
    "tenis": {
        "nombre": "Tenis",
        "imagen": "f1.3.svg",
        "descripcion": "Deporte de raqueta que se juega individual o en parejas, pasando la pelota por encima de una red.",
        "beneficios": ["Mejora la concentración", "Trabaja la coordinación y los reflejos", "Ayuda a quemar calorías"],
    },
    "natacion": {
        "nombre": "Natación",
        "imagen": "f1.4.svg",
        "descripcion": "Deporte que consiste en desplazarse en el agua con distintos estilos: libre, espalda, pecho y mariposa.",
        "beneficios": ["Trabaja casi todo el cuerpo sin impacto en las articulaciones", "Mejora la capacidad pulmonar", "Es apto para todas las edades"],
    },
    "voleibol": {
        "nombre": "Voleibol",
        "imagen": "f1.5.svg",
        "descripcion": "Equipos de seis jugadores separados por una red. El objetivo es enviar el balón al campo contrario sin que toque el suelo.",
        "beneficios": ["Mejora los reflejos y la coordinación", "Fortalece piernas y brazos", "Fomenta la comunicación en equipo"],
    },
    "futbola": {
        "nombre": "Futbol Americano",
        "imagen": "f1.6.svg",
        "descripcion": "Deporte de equipo en el que dos equipos compiten por avanzar un balón ovalado hasta la zona de anotación del rival, mediante carreras y pases. Combina velocidad, estrategia, coordinación y trabajo en equipo.",
        "beneficios": ["Mejora la resistencia física y cardiovascular", "Fortalece los músculos de todo el cuerpo",
        "Desarrolla la velocidad y la agilidad", "Mejora la coordinación y los reflejos","Fomenta el trabajo en equipo y la disciplina"],
    },
}
@app.route("/deportes/<nombre>")
def deporte(nombre):
    info = DEPORTES_INFO.get(nombre)
    if info is None:
        abort(404)
    return render_template("deporte.html", deporte=info)
@app.route("/perfil")
@login_requerido
def perfil():
    usuario = usuario_actual()
    return render_template("perfil.html", usuario=usuario, avatar=avatar_del_usuario(usuario.id), imc=datos_imc(usuario))
@app.route("/perfil/editar", methods=["POST"])
@login_requerido
def editar_perfil():
    usuario = usuario_actual()
    nombre = request.form.get("nombre", "").strip()
    correo = request.form.get("correo", "").strip().lower()
    edad = request.form.get("edad", "").strip()
    ejercicio = request.form.get("ejercicio", "").strip()
    password = request.form.get("password", "")

    if not check_password_hash(usuario.password_hash, password):
        flash("Contraseña incorrecta. No se guardaron cambios.")
        return redirect(url_for("perfil"))
    if not nombre or not correo or not ejercicio:
        flash("Completa todos los campos.")
        return redirect(url_for("perfil"))
    if len(nombre) > 80 or len(correo) > 120:
        flash("El nombre o el correo son demasiado largos.")
        return redirect(url_for("perfil"))
    if not edad.isdigit() or not (1 <= int(edad) <= 100):
        flash("Ingresa una edad válida.")
        return redirect(url_for("perfil"))
    if ejercicio not in ("Sí", "No"):
        flash("Elige una opción válida en ejercicio.")
        return redirect(url_for("perfil"))
    if correo == ADMIN_CORREO:
        flash("Ese correo no está disponible.")
        return redirect(url_for("perfil"))
    otra = Usuario.query.filter(Usuario.correo == correo, Usuario.id != usuario.id).first()
    if otra:
        flash("Ya existe una cuenta con ese correo.")
        return redirect(url_for("perfil"))

    usuario.nombre = nombre
    usuario.correo = correo
    usuario.edad = int(edad)
    usuario.ejercicio = ejercicio
    db.session.commit()
    flash("Tus datos se actualizaron.")
    return redirect(url_for("perfil"))
@app.route("/perfil/medidas", methods=["POST"])
@login_requerido
def actualizar_medidas():
    usuario = usuario_actual()
    peso = leer_peso(request.form.get("peso", ""))
    if peso is None:
        flash(f"Ingresa un peso válido ({PESO_MIN} a {PESO_MAX} kg).")
        return redirect(url_for("perfil"))
    if usuario.altura is None:  # la altura sólo se pide si la cuenta aún no la tiene
        altura = leer_altura(request.form.get("altura", ""))
        if altura is None:
            flash(f"Ingresa tu altura en centímetros ({ALTURA_MIN} a {ALTURA_MAX}).")
            return redirect(url_for("perfil"))
        usuario.altura = altura
    usuario.peso = peso
    db.session.commit()
    imc = datos_imc(usuario)
    flash(f"Peso actualizado. Tu IMC aproximado es {imc['valor']} ({imc['categoria']}).")
    return redirect(url_for("perfil"))

# ---------- Avatar ----------
# Estilos permitidos. Deben coincidir con CATALOGO en static/avatar.js.
AVATAR_ESTILOS = {
    "genero": ("masculino", "femenino"),
    "pelo": ("corto", "puntas", "rizado", "largo", "melena", "coleta", "chongo", "rapado"),
    "superior": ("playera", "manga_larga", "tirantes", "sudadera", "polo", "jersey"),
    "inferior": ("pantalon", "short", "falda", "pants", "leggings"),
    "calzado": ("tenis", "botas", "zapatos", "sandalias"),
}
AVATAR_PARTES_COLOR = ("piel", "pelo", "superior", "inferior", "calzado")
AVATAR_PREDETERMINADO = {
    "genero": "masculino", "pelo": "corto", "superior": "playera", "inferior": "pantalon", "calzado": "tenis",
    "colores": {"piel": "#f1c9a5", "pelo": "#5b3a22", "superior": "#2a9d8f", "inferior": "#1d3557", "calzado": "#111111"},
}

def limpiar_avatar(entrada):
    if not isinstance(entrada, dict):
        return None
    limpio = {"colores": {}}
    for parte, permitidos in AVATAR_ESTILOS.items():
        valor = entrada.get(parte)
        limpio[parte] = valor if isinstance(valor, str) and valor in permitidos else AVATAR_PREDETERMINADO[parte]
    colores = entrada.get("colores")
    if not isinstance(colores, dict):
        colores = {}
    for parte in AVATAR_PARTES_COLOR:
        valor = colores.get(parte)
        limpio["colores"][parte] = valor.lower() if isinstance(valor, str) and COLOR_HEX.match(valor) else AVATAR_PREDETERMINADO["colores"][parte]
    return limpio

def avatar_desde_texto(texto):
    try:
        limpio = limpiar_avatar(json.loads(texto)) if texto else None
    except (TypeError, ValueError):
        limpio = None
    return limpio or limpiar_avatar({})

def avatar_del_usuario(usuario_id):
    fila = AvatarUsuario.query.filter_by(usuario_id=usuario_id).first()
    return avatar_desde_texto(fila.datos if fila else None)

@app.route("/avatar")
@login_requerido
def avatar():
    # El avatar se dibuja con SVG en el navegador (static/avatar.js); aquí sólo se entrega el guardado.
    return render_template("avatar.html", avatar=avatar_del_usuario(usuario_actual().id))

@app.route("/avatar/guardar", methods=["POST"])
def guardar_avatar():
    usuario = usuario_actual()
    if usuario is None:
        return jsonify(error="no autenticado"), 401
    limpio = limpiar_avatar(request.get_json(silent=True))
    if limpio is None:
        return jsonify(error="datos no válidos"), 400
    fila = AvatarUsuario.query.filter_by(usuario_id=usuario.id).first()
    if fila is None:
        fila = AvatarUsuario(usuario_id=usuario.id, datos="{}")
        db.session.add(fila)
    fila.datos = json.dumps(limpio)
    db.session.commit()
    return jsonify(ok=True)

# ---------- Clasificación ----------
CLASIFICACION_TOP = 10

def dias_completos_por_usuario(usuarios):
    hechas = {}
    for f in Progreso.query.all():
        dia = hechas.setdefault(f.usuario_id, {}).setdefault(f.fecha, {})
        dia[f.ejercicio] = dia.get(f.ejercicio, 0) + f.repeticiones
    completos = {}
    for u in usuarios:
        serie = serie_del_usuario(u)
        completos[u.id] = {
            fecha for fecha, reps in hechas.get(u.id, {}).items()
            if all(reps.get(e["nombre"], 0) >= e["total"] for e in serie)
        }
    return completos

def racha_actual_de(dias, hoy):

    dia = hoy if hoy in dias else hoy - timedelta(days=1)
    racha = 0
    while dia in dias:
        racha += 1
        dia -= timedelta(days=1)
    return racha

def mejor_racha_de(dias):
    mejor = actual = 0
    anterior = None
    for dia in sorted(dias):
        actual = actual + 1 if anterior is not None and dia - anterior == timedelta(days=1) else 1
        mejor = max(mejor, actual)
        anterior = dia
    return mejor

def asignar_posiciones(filas, clave):
    posicion = 0
    anterior = object()
    for i, fila in enumerate(filas, start=1):
        valor = clave(fila)
        if valor != anterior:
            posicion = i
            anterior = valor
        fila["posicion"] = posicion

def datos_clasificacion(usuario_id, hoy=None):
    hoy = hoy or date.today()
    usuarios = Usuario.query.all()
    avatares = {f.usuario_id: f.datos for f in AvatarUsuario.query.all()}
    dias = dias_completos_por_usuario(usuarios)
    pasos_total, pasos_hoy = {}, {}
    for r in RegistroPasos.query.all():
        pasos_total[r.usuario_id] = pasos_total.get(r.usuario_id, 0) + r.pasos
        if r.fecha == hoy:
            pasos_hoy[r.usuario_id] = pasos_hoy.get(r.usuario_id, 0) + r.pasos
    jugadores = [{
        "nombre": u.nombre,  # nunca se muestra el correo
        "avatar": avatar_desde_texto(avatares.get(u.id)),
        "racha": racha_actual_de(dias[u.id], hoy),
        "mejor": mejor_racha_de(dias[u.id]),
        "pasos": pasos_total.get(u.id, 0),
        "hoy": pasos_hoy.get(u.id, 0),
        "es_tu": u.id == usuario_id,
    } for u in usuarios]

    rachas = sorted((dict(j) for j in jugadores if j["racha"] > 0),
                    key=lambda j: (-j["racha"], -j["mejor"], j["nombre"].lower()))
    asignar_posiciones(rachas, lambda j: (j["racha"], j["mejor"]))
    pasos = sorted((dict(j) for j in jugadores if j["pasos"] > 0),
                   key=lambda j: (-j["pasos"], j["nombre"].lower()))
    asignar_posiciones(pasos, lambda j: j["pasos"])

    def recorte(lista):
        # los primeros del ranking y, si el usuario quedó fuera, su propia fila aparte
        fuera = next((j for j in lista[CLASIFICACION_TOP:] if j["es_tu"]), None)
        return lista[:CLASIFICACION_TOP], fuera, any(j["es_tu"] for j in lista)
    top_r, tu_r, en_r = recorte(rachas)
    top_p, tu_p, en_p = recorte(pasos)
    return {"rachas": top_r, "tu_racha": tu_r, "en_rachas": en_r,
            "pasos": top_p, "tu_pasos": tu_p, "en_pasos": en_p}

@app.route("/clasificacion")
@login_requerido
def clasificacion():
    return render_template("clasificacion.html", **datos_clasificacion(usuario_actual().id))
@app.route("/tutorial")
def tutorial():
    return render_template("tutorial.html")
@app.route("/registrar", methods=["POST"])
def registrar():
    nombre = request.form.get("nombre", "").strip()
    correo = request.form.get("correo", "").strip().lower()
    edad = request.form.get("edad", "")
    ejercicio = request.form.get("ejercicio", "").strip()
    password = request.form.get("password", "")
    confirmar = request.form.get("confirmar", "")

    if not nombre or not correo or not ejercicio:
        flash("Completa todos los campos.")
        return redirect(url_for("cuenta"))
    if not edad.isdigit() or not (1 <= int(edad) <= 100):
        flash("Ingresa una edad válida.")
        return redirect(url_for("cuenta"))
    peso = leer_peso(request.form.get("peso", ""))
    altura = leer_altura(request.form.get("altura", ""))
    if peso is None or altura is None:
        flash(f"Ingresa tu peso ({PESO_MIN} a {PESO_MAX} kg) y tu altura ({ALTURA_MIN} a {ALTURA_MAX} cm).")
        return redirect(url_for("cuenta"))
    if len(password) < 8:
        flash("La contraseña debe tener al menos 8 caracteres.")
        return redirect(url_for("cuenta"))
    if password != confirmar:
        flash("Las contraseñas no coinciden.")
        return redirect(url_for("cuenta"))
    if correo == ADMIN_CORREO:
        flash("Ese correo no está disponible.")
        return redirect(url_for("cuenta"))
    if Usuario.query.filter_by(correo=correo).first():
        flash("Ya existe una cuenta con ese correo.")
        return redirect(url_for("cuenta"))

    usuario = Usuario(
        nombre=nombre,
        correo=correo,
        edad=int(edad),
        ejercicio=ejercicio,
        peso=peso,
        altura=altura,
        password_hash=generate_password_hash(password),
    )
    db.session.add(usuario)
    db.session.commit()
    session["usuario_id"] = usuario.id
    return redirect(url_for("inicio"))

@app.route("/iniciar", methods=["POST"])
def iniciar():
    correo = request.form.get("correo", "").strip().lower()
    password = request.form.get("password", "")
    if correo == ADMIN_CORREO:
        if secrets.compare_digest(password.encode(), ADMIN_PASSWORD.encode()):
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin_panel"))
        flash("Correo o contraseña incorrectos.")
        return redirect(url_for("sesion"))
    usuario = Usuario.query.filter_by(correo=correo).first()
    if usuario is None or not check_password_hash(usuario.password_hash, password):
        flash("Correo o contraseña incorrectos.")
        return redirect(url_for("sesion"))
    session["usuario_id"] = usuario.id
    session["mostrar_intro"] = True
    return redirect(url_for("inicio"))

@app.route("/salir")
def salir():
    session.clear()
    return redirect(url_for("sesion"))
@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        usuario = Usuario.query.filter_by(correo=correo).first()
        if usuario:
            codigo = f"{secrets.randbelow(1000000):06d}"
            usuario.codigo_hash = generate_password_hash(codigo)
            usuario.codigo_expira = datetime.now() + timedelta(minutes=15)
            usuario.codigo_intentos = 0
            db.session.commit()
            enviar_correo(
                "Código para recuperar tu contraseña",
                f"Tu código para recuperar tu contraseña en Activate+Chimal es: {codigo}\n\n"
                "Vence en 15 minutos. Si no pediste este código, ignora este correo.",
                destino=correo,
            )
        session["correo_recuperar"] = correo
        flash("Te enviamos un código.")
        return redirect(url_for("recuperar_codigo"))
    return render_template("recuperar.html")

@app.route("/recuperar/codigo", methods=["GET", "POST"])
def recuperar_codigo():
    correo = session.get("correo_recuperar")
    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip()
        nueva = request.form.get("nueva", "")
        usuario = Usuario.query.filter_by(correo=correo).first() if correo else None

        if usuario is None or usuario.codigo_hash is None:
            flash("Código inválido. Pide uno nuevo.")
            return redirect(url_for("recuperar"))
        if usuario.codigo_intentos >= 5:
            flash("Demasiados intentos. Pide un código nuevo.")
            return redirect(url_for("recuperar"))
        if datetime.now() > usuario.codigo_expira:
            flash("El código ya caducó. Pide uno nuevo.")
            return redirect(url_for("recuperar"))
        if not check_password_hash(usuario.codigo_hash, codigo):
            usuario.codigo_intentos += 1
            db.session.commit()
            flash("Código incorrecto.")
            return redirect(url_for("recuperar_codigo"))
        if len(nueva) < 8:
            flash("La nueva contraseña debe tener al menos 8 caracteres.")
            return redirect(url_for("recuperar_codigo"))

        usuario.password_hash = generate_password_hash(nueva)
        usuario.codigo_hash = None
        usuario.codigo_expira = None
        usuario.codigo_intentos = 0
        db.session.commit()
        flash("Contraseña actualizada. Ya puedes iniciar sesión.")
        return redirect(url_for("sesion"))
    return render_template("recuperar_codigo.html")
@app.route("/perfil/eliminar", methods=["POST"])
@login_requerido
def eliminar_cuenta():
    usuario = usuario_actual()
    password = request.form.get("password", "")
    confirmacion = request.form.get("confirmacion", "").strip()

    if not check_password_hash(usuario.password_hash, password):
        flash("Contraseña incorrecta.")
        return redirect(url_for("perfil"))
    if confirmacion != "ELIMINAR":
        flash('Escribe ELIMINAR para confirmar.')
        return redirect(url_for("perfil"))
    borrar_cuenta(usuario)
    session.clear()
    flash("Tu cuenta fue eliminada.")
    return redirect(url_for("cuenta"))
@app.route("/pasos")
@login_requerido
def contador_pasos():
    usuario = usuario_actual()
    return render_template("pasos.html",
    hoy=pasos_del_dia(usuario, date.today()),
    historial=historial_pasos(usuario),
    meta=META_PASOS,
    maximo=MAX_PASOS_DIA)
@app.route("/pasos/registrar", methods=["POST"])
@login_requerido
def registrar_pasos():
    usuario = usuario_actual()
    try:
        cantidad = int(request.form.get("pasos", "0"))
    except ValueError:
        cantidad = 0
    if cantidad <= 0:
        flash("Escribe un número válido de pasos.")
        return redirect(url_for("contador_pasos"))
    ya_hoy = pasos_del_dia(usuario, date.today())["total"]
    if ya_hoy + cantidad > MAX_PASOS_DIA:
        flash(f"Hoy ya llevas {ya_hoy:,} pasos. El máximo por día es {MAX_PASOS_DIA:,}.")
        return redirect(url_for("contador_pasos"))
    db.session.add(RegistroPasos(usuario_id=usuario.id, fecha=date.today(), pasos=cantidad))
    db.session.commit()
    return redirect(url_for("contador_pasos"))
# ---------- Mi rutina ----------
def respuestas_rutina_guardadas(usuario):
    fila = RutinaUsuario.query.filter_by(usuario_id=usuario.id).first()
    if fila is None:
        return None
    try:
        respuestas, _ = limpiar_respuestas(json.loads(fila.datos))
    except (TypeError, ValueError):
        return None
    return respuestas

def guardar_respuestas_rutina(usuario, respuestas):
    fila = RutinaUsuario.query.filter_by(usuario_id=usuario.id).first()
    if fila is None:
        fila = RutinaUsuario(usuario_id=usuario.id, datos="{}")
        db.session.add(fila)
    fila.datos = json.dumps(respuestas)
    db.session.commit()

@app.route("/rutina")
@login_requerido
def mi_rutina():
    usuario = usuario_actual()
    guardadas = respuestas_rutina_guardadas(usuario)
    if guardadas is None or request.args.get("nueva") == "1":
        return render_template("rutina.html", modo="cuestionario",
                               r=guardadas or respuestas_iniciales(usuario.ejercicio),
                               ejercicio_registro=usuario.ejercicio,
                               opciones=OPCIONES, aviso=AVISO)
    rutina = generar_rutina(guardadas, usuario.edad, f"{usuario.id}-{guardadas['variante']}")
    return render_template("rutina.html", modo="rutina", rutina=rutina, r=guardadas,
                           aviso=AVISO, meta_pasos=META_PASOS)

@app.route("/rutina/crear", methods=["POST"])
@login_requerido
def crear_rutina():
    usuario = usuario_actual()
    if not request.form.get("acepto"):
        flash("Marca la casilla para confirmar que leíste el aviso.")
        return redirect(url_for("mi_rutina", nueva=1))
    respuestas, error = limpiar_respuestas({
        "objetivo": request.form.get("objetivo"),
        "nivel": request.form.get("nivel"),
        "dias": request.form.getlist("dias"),
        "lugar": request.form.get("lugar"),
        "minutos": request.form.get("minutos"),
        "sin_impacto": request.form.get("sin_impacto"),
        "cuidado": request.form.get("cuidado"),
    })
    if error:
        flash(error)
        return redirect(url_for("mi_rutina", nueva=1))
    guardar_respuestas_rutina(usuario, respuestas)
    return redirect(url_for("mi_rutina"))

@app.route("/rutina/variar", methods=["POST"])
@login_requerido
def variar_rutina():
    usuario = usuario_actual()
    guardadas = respuestas_rutina_guardadas(usuario)
    if guardadas is not None:
        guardadas["variante"] = (guardadas["variante"] + 1) % 1000
        guardar_respuestas_rutina(usuario, guardadas)
    return redirect(url_for("mi_rutina"))
TEMAS_VALIDOS = ("oscuro", "claro")
VARIABLES_PERSONALIZABLES = (
    "--fondo", "--superficie", "--texto", "--parrafo", "--titulo",
    "--aviso", "--boton", "--acento", "--img-base", "--img-luz",
)
COLOR_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

def limpiar_preferencias(entrada):
    if not isinstance(entrada, dict):
        return None
    tema = entrada.get("tema")
    if tema not in TEMAS_VALIDOS:
        tema = "oscuro"
    entrada_personal = entrada.get("personalizacion")
    if not isinstance(entrada_personal, dict):
        entrada_personal = {}
    personalizacion = {}
    for nombre_tema in TEMAS_VALIDOS:
        bloque = entrada_personal.get(nombre_tema)
        limpio = {}
        if isinstance(bloque, dict):
            for variable, valor in bloque.items():
                if variable in VARIABLES_PERSONALIZABLES and isinstance(valor, str) and COLOR_HEX.match(valor):
                    limpio[variable] = valor.lower()
        personalizacion[nombre_tema] = limpio
    return {"tema": tema, "personalizacion": personalizacion}

@app.route("/preferencias/tema", methods=["GET"])
def leer_preferencias_tema():
    usuario = usuario_actual()
    if usuario is None:
        return jsonify(error="no autenticado"), 401
    fila = PreferenciasVisuales.query.filter_by(usuario_id=usuario.id).first()
    if fila is None:
        return jsonify(usuario=usuario.id, guardado=False)
    return jsonify(usuario=usuario.id, guardado=True, **json.loads(fila.datos))

@app.route("/preferencias/tema", methods=["POST"])
def guardar_preferencias_tema():
    usuario = usuario_actual()
    if usuario is None:
        return jsonify(error="no autenticado"), 401
    limpias = limpiar_preferencias(request.get_json(silent=True))
    if limpias is None:
        return jsonify(error="datos no válidos"), 400
    fila = PreferenciasVisuales.query.filter_by(usuario_id=usuario.id).first()
    if fila is None:
        fila = PreferenciasVisuales(usuario_id=usuario.id, datos="{}")
        db.session.add(fila)
    fila.datos = json.dumps(limpias)
    db.session.commit()
    return jsonify(ok=True)

def borrar_cuenta(usuario):
    Progreso.query.filter_by(usuario_id=usuario.id).delete()
    RegistroPasos.query.filter_by(usuario_id=usuario.id).delete()
    PreferenciasVisuales.query.filter_by(usuario_id=usuario.id).delete()
    AvatarUsuario.query.filter_by(usuario_id=usuario.id).delete()
    RutinaUsuario.query.filter_by(usuario_id=usuario.id).delete()
    TokenApp.query.filter_by(usuario_id=usuario.id).delete()
    db.session.delete(usuario)
    db.session.commit()

def imagen_a_base64(archivo):
    tipo = archivo.mimetype
    if tipo not in FIRMAS_IMAGEN:
        return None, "La imagen debe ser PNG, JPG, GIF o WEBP."
    datos = archivo.read(MAX_IMAGEN_BYTES + 1)
    if len(datos) > MAX_IMAGEN_BYTES:
        return None, "La imagen no puede pesar más de 2 MB."
    firma = FIRMAS_IMAGEN[tipo]
    if not datos.startswith(firma) or (tipo == "image/webp" and datos[8:12] != b"WEBP"):
        return None, "El archivo no es una imagen válida."
    return "data:" + tipo + ";base64," + base64.b64encode(datos).decode("ascii"), None

@app.errorhandler(413)
def archivo_demasiado_grande(_error):
    flash("La imagen es demasiado grande (máximo 2 MB).")
    return redirect(url_for("admin_panel"))

@app.route("/noticias")
@sesion_requerida
def noticias():
    lista = Noticia.query.order_by(Noticia.fecha.desc(), Noticia.id.desc()).all()
    return render_template("noticias.html", noticias=lista)

@app.route("/admin")
@admin_requerido
def admin_panel():
    return render_template(
        "admin.html",
        noticias=Noticia.query.order_by(Noticia.fecha.desc(), Noticia.id.desc()).all(),
        usuarios=Usuario.query.order_by(Usuario.id).all(),
        hoy=date.today().isoformat(),
    )

@app.route("/admin/noticias", methods=["POST"])
@admin_requerido
def admin_crear_noticia():
    titulo = request.form.get("titulo", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    try:
        fecha = datetime.strptime(request.form.get("fecha", ""), "%Y-%m-%d").date()
    except ValueError:
        fecha = None
    if not titulo or not descripcion or fecha is None:
        flash("Completa el título, la descripción y la fecha.")
        return redirect(url_for("admin_panel"))
    if len(titulo) > 120:
        flash("El título no puede tener más de 120 caracteres.")
        return redirect(url_for("admin_panel"))
    imagen = None
    archivo = request.files.get("imagen")
    if archivo and archivo.filename:
        imagen, error = imagen_a_base64(archivo)
        if error:
            flash(error)
            return redirect(url_for("admin_panel"))
    db.session.add(Noticia(titulo=titulo, descripcion=descripcion, fecha=fecha, imagen=imagen))
    db.session.commit()
    flash("Noticia publicada.")
    return redirect(url_for("admin_panel"))

@app.route("/admin/noticias/<int:noticia_id>/eliminar", methods=["POST"])
@admin_requerido
def admin_eliminar_noticia(noticia_id):
    noticia = db.session.get(Noticia, noticia_id)
    if noticia is None:
        abort(404)
    db.session.delete(noticia)
    db.session.commit()
    flash("Noticia eliminada.")
    return redirect(url_for("admin_panel"))

@app.route("/admin/usuarios/<int:usuario_id>/eliminar", methods=["POST"])
@admin_requerido
def admin_eliminar_usuario(usuario_id):
    usuario = db.session.get(Usuario, usuario_id)
    if usuario is None:
        abort(404)
    correo = usuario.correo
    borrar_cuenta(usuario)
    flash(f"Se eliminó la cuenta de {correo}.")
    return redirect(url_for("admin_panel"))
# ---------- App de Android (pasos) ----------
def usuario_desde_token():
    encabezado = request.headers.get("Authorization", "")
    if not encabezado.startswith("Bearer "):
        return None
    fila = TokenApp.query.filter_by(token=encabezado[len("Bearer "):].strip()).first()
    return db.session.get(Usuario, fila.usuario_id) if fila else None

@app.route("/api/login", methods=["POST"])
def api_login():
    datos = request.get_json(silent=True) or {}
    correo = str(datos.get("correo", "")).strip().lower()
    password = str(datos.get("password", ""))
    usuario = Usuario.query.filter_by(correo=correo).first()
    if usuario is None or not check_password_hash(usuario.password_hash, password):
        return jsonify(error="Correo o contraseña incorrectos."), 401
    token = secrets.token_hex(32)
    db.session.add(TokenApp(usuario_id=usuario.id, token=token))
    db.session.commit()
    return jsonify(token=token, nombre=usuario.nombre)

@app.route("/api/pasos", methods=["POST"])
def api_pasos():
    usuario = usuario_desde_token()
    if usuario is None:
        return jsonify(error="No autorizado."), 401
    datos = request.get_json(silent=True) or {}
    try:
        pasos = int(datos.get("pasos", -1))
    except (TypeError, ValueError):
        pasos = -1
    if pasos < 0:
        return jsonify(error="Pasos no válidos."), 400
    pasos = min(pasos, MAX_PASOS_DIA)
    hoy = date.today()
    # La app manda el total de HOY. Se reemplaza lo que hubiera de hoy para no duplicar.
    RegistroPasos.query.filter_by(usuario_id=usuario.id, fecha=hoy).delete()
    db.session.add(RegistroPasos(usuario_id=usuario.id, fecha=hoy, pasos=pasos))
    db.session.commit()
    return jsonify(ok=True, total=pasos)
if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
    