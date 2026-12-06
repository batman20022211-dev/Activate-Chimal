
import itertools
import random

AVISO = (
    "Esta rutina se generó automáticamente a partir de tus respuestas. Es una guía general: "
    "no está comprobada ni revisada por un médico, entrenador o nutriólogo y no sustituye la "
    "orientación de un profesional. Si tienes dudas, alguna condición de salud, lesión o molestias, "
    "consulta a un profesional antes de empezar. Detén el ejercicio si sientes dolor, mareo o "
    "falta de aire fuera de lo normal."
)

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MINUTOS_VALIDOS = (20, 30, 45, 60)

OBJETIVOS = {
    "bajar_peso": {"nombre": "Bajar de peso", "emoji": "🔥",
                   "desc": "Fuerza + cardio con descansos cortos para gastar más energía."},
    "masa": {"nombre": "Subir masa muscular", "emoji": "💪",
             "desc": "Series y repeticiones moderadas para hacer crecer tus músculos."},
    "fuerza": {"nombre": "Ganar fuerza", "emoji": "🏋️",
               "desc": "Pocas repeticiones, ejercicios básicos y descansos largos."},
    "activo": {"nombre": "Mantenerme activo", "emoji": "🚶",
               "desc": "Un poco de todo: fuerza, cardio y movilidad para sentirte bien."},
    "resistencia": {"nombre": "Mejorar mi resistencia", "emoji": "❤️",
                    "desc": "Más cardio y circuitos para aguantar más sin cansarte."},
    "flexibilidad": {"nombre": "Flexibilidad y movilidad", "emoji": "🧘",
                     "desc": "Estiramientos y movilidad para moverte con más libertad."},
}

NIVELES = {
    "principiante": {"nombre": "Principiante", "n": 1,
                     "desc": "Estoy empezando o hace mucho que no hago ejercicio."},
    "intermedio": {"nombre": "Intermedio", "n": 2,
                   "desc": "Hago ejercicio de vez en cuando o llevo algunos meses."},
    "avanzado": {"nombre": "Avanzado", "n": 3,
                 "desc": "Entreno con constancia desde hace más de un año."},
}
_NIVEL_POR_N = {v["n"]: k for k, v in NIVELES.items()}

LUGARES = {
    "casa": {"nombre": "En casa, sin equipo", "emoji": "🏠",
             "desc": "Sólo tu cuerpo, una silla y una mochila con libros o botellas con agua.",
             "equipos": ("nada",), "pref": ("nada",)},
    "casa_equipo": {"nombre": "En casa con mancuernas o ligas", "emoji": "🧰",
                    "desc": "Tienes mancuernas, ligas de resistencia o algo parecido.",
                    "equipos": ("nada", "mancuernas"), "pref": ("mancuernas",)},
    "gimnasio": {"nombre": "En el gimnasio", "emoji": "🏢",
                 "desc": "Máquinas, poleas, barras y mancuernas.",
                 "equipos": ("nada", "mancuernas", "gym"), "pref": ("gym", "mancuernas")},
}

OPCIONES = {
    "objetivos": OBJETIVOS,
    "niveles": NIVELES,
    "lugares": LUGARES,
    "dias": list(zip(range(7), DIAS_SEMANA, DIAS_CORTOS)),
    "minutos": MINUTOS_VALIDOS,
}

# ----------------------------------------------------------------------------------------------
# Base de ejercicios
# ----------------------------------------------------------------------------------------------
# patrón -> zona del cuerpo y emoji
_ZONA = {
    "rodilla": "inferior", "unilateral": "inferior", "bisagra": "inferior", "pantorrilla": "inferior",
    "empuje_h": "superior", "empuje_v": "superior", "jale_h": "superior", "jale_v": "superior",
    "brazos_b": "superior", "brazos_t": "superior",
    "core": "core",
}
_EMOJI = {
    "rodilla": "🦵", "unilateral": "🦵", "bisagra": "🦵", "pantorrilla": "🦶",
    "empuje_h": "💪", "empuje_v": "💪", "jale_h": "💪", "jale_v": "💪",
    "brazos_b": "💪", "brazos_t": "💪", "core": "🎯",
}
# ejercicios de apoyo: una serie menos que los principales
ACCESORIOS = ("brazos_b", "brazos_t", "pantorrilla", "core")


def _f(id_, nombre, patron, equipo, nivel, como, unidad="reps", impacto=False):
    return {"id": id_, "nombre": nombre, "patron": patron, "equipo": equipo, "nivel": nivel,
            "como": como, "unidad": unidad, "impacto": impacto,
            "zona": _ZONA[patron], "emoji": _EMOJI[patron]}


FUERZA = [
    # ---- Piernas: sentadillas (rodilla) ----
    _f("sentadilla", "Sentadilla con peso corporal", "rodilla", "nada", 1,
       "Pies al ancho de hombros. Lleva la cadera atrás y abajo como si te sentaras, con la espalda recta y las rodillas apuntando hacia los pies. Sube empujando el piso."),
    _f("sentadilla_silla", "Sentadilla a la silla", "rodilla", "nada", 1,
       "Baja hasta rozar una silla firme con los glúteos y vuelve a subir sin impulso. Ideal para aprender el movimiento."),
    _f("sentadilla_sumo", "Sentadilla sumo", "rodilla", "nada", 1,
       "Pies más abiertos que los hombros y puntas hacia afuera. Baja con la espalda recta y sube apretando los glúteos."),
    _f("sentadilla_pausa", "Sentadilla con pausa", "rodilla", "nada", 2,
       "Baja a sentadilla, pausa 2 segundos abajo con el pecho arriba y sube con control."),
    _f("sentadilla_salto", "Sentadilla con salto", "rodilla", "nada", 3,
       "Baja a sentadilla y salta con fuerza hacia arriba. Cae suave, con las rodillas flexionadas.", impacto=True),
    _f("sentadilla_pistol", "Sentadilla a una pierna asistida", "rodilla", "nada", 3,
       "Sujétate de un marco o poste, baja sobre una pierna con control y sube. Cambia de pierna.", "reps_lado"),
    _f("sentadilla_goblet", "Sentadilla goblet", "rodilla", "mancuernas", 1,
       "Sostén una mancuerna (o una mochila con libros) pegada al pecho. Baja con la espalda recta y sube empujando el piso."),
    _f("sentadilla_sumo_manc", "Sentadilla sumo con mancuerna", "rodilla", "mancuernas", 1,
       "Sostén una mancuerna con las dos manos frente a ti, pies muy abiertos. Baja recto y sube."),
    _f("sentadilla_barra", "Sentadilla con barra", "rodilla", "gym", 2,
       "Barra sobre la parte alta de la espalda, pies al ancho de hombros. Baja controlado con el torso firme y sube. Empieza con poco peso y pide que alguien revise tu técnica."),
    _f("sentadilla_smith", "Sentadilla en máquina Smith", "rodilla", "gym", 1,
       "La barra guiada te da estabilidad. Pies un poco adelante, baja con la espalda recta y sube."),
    _f("prensa", "Prensa de piernas", "rodilla", "gym", 1,
       "En la máquina, empuja la plataforma sin bloquear las rodillas al extender y regresa controlado. Mantén la espalda baja apoyada."),
    _f("ext_pierna", "Extensión de piernas en máquina", "rodilla", "gym", 1,
       "Sentado, estira las rodillas hasta casi extenderlas y baja lento."),

    # ---- Piernas: un solo lado (unilateral) ----
    _f("zancada_reversa", "Zancada hacia atrás", "unilateral", "nada", 1,
       "Da un paso atrás y baja hasta que ambas rodillas formen unos 90°. Empuja con la pierna de adelante para volver.", "reps_lado"),
    _f("zancada_alt", "Zancadas alternadas", "unilateral", "nada", 1,
       "Da un paso largo al frente y baja controlado; empuja para volver y alterna de pierna.", "reps_lado"),
    _f("subir_escalon", "Subir al escalón", "unilateral", "nada", 1,
       "Sube con un pie a un escalón o silla firme, lleva el otro arriba y baja controlando. Empuja con la pierna de arriba.", "reps_lado"),
    _f("sentadilla_lateral", "Sentadilla lateral", "unilateral", "nada", 2,
       "Pies muy separados. Baja hacia un lado doblando una rodilla mientras la otra pierna queda estirada; vuelve al centro y cambia.", "reps_lado"),
    _f("sentadilla_bulgara", "Sentadilla búlgara", "unilateral", "nada", 2,
       "Apoya el pie de atrás sobre una silla o sillón, baja la rodilla de atrás hacia el piso y sube con la pierna de adelante.", "reps_lado"),
    _f("zancada_salto", "Zancadas con salto", "unilateral", "nada", 3,
       "Baja en zancada y salta cambiando de pierna en el aire. Cae suave.", "reps_lado", impacto=True),
    _f("zancada_manc", "Zancadas con mancuernas", "unilateral", "mancuernas", 2,
       "Una mancuerna en cada mano. Da un paso al frente, baja controlado y empuja para volver.", "reps_lado"),
    _f("escalon_manc", "Subir al escalón con mancuernas", "unilateral", "mancuernas", 2,
       "Igual que el escalón normal, pero con una mancuerna en cada mano. Baja lento.", "reps_lado"),
    _f("bulgara_manc", "Sentadilla búlgara con mancuernas", "unilateral", "mancuernas", 3,
       "Pie de atrás sobre una silla firme, mancuernas en las manos. Baja recto y sube con la pierna de adelante.", "reps_lado"),
    _f("prensa_1p", "Prensa a una pierna", "unilateral", "gym", 2,
       "En la prensa, empuja con una sola pierna usando menos peso que con dos. Controla la bajada.", "reps_lado"),

    # ---- Piernas: cadera y parte trasera (bisagra) ----
    _f("puente_gluteo", "Puente de glúteo", "bisagra", "nada", 1,
       "Acostado boca arriba con las rodillas dobladas y los pies en el piso. Sube la cadera apretando los glúteos, pausa 1 segundo arriba y baja lento."),
    _f("buenos_dias", "Bisagra de cadera (buenos días)", "bisagra", "nada", 1,
       "Manos en la nuca o cruzadas en el pecho, rodillas ligeramente flexionadas. Lleva la cadera hacia atrás con la espalda recta hasta sentir estiramiento atrás del muslo y vuelve."),
    _f("superman", "Superman", "bisagra", "nada", 1,
       "Boca abajo, levanta brazos y piernas del piso al mismo tiempo, pausa 1-2 segundos y baja. Mira al suelo para no forzar el cuello."),
    _f("puente_1p", "Puente de glúteo a una pierna", "bisagra", "nada", 2,
       "Igual que el puente de glúteo, pero con una pierna estirada en el aire. Mantén la cadera nivelada.", "reps_lado"),
    _f("curl_toalla", "Curl de isquios con toalla", "bisagra", "nada", 2,
       "Acostado con los talones sobre una toalla en piso liso, sube la cadera y desliza los talones hacia ti; estira lento para volver."),
    _f("puente_elevado", "Puente de glúteo con pies elevados", "bisagra", "nada", 3,
       "Pies sobre una silla firme, rodillas dobladas. Sube la cadera apretando glúteos y baja lento."),
    _f("puente_manc", "Puente de glúteo con mancuerna", "bisagra", "mancuernas", 1,
       "Como el puente de glúteo, pero con una mancuerna (o mochila) apoyada sobre la cadera."),
    _f("rdl_manc", "Peso muerto rumano con mancuernas", "bisagra", "mancuernas", 2,
       "Mancuernas frente a los muslos y rodillas ligeramente flexionadas. Lleva la cadera atrás deslizando las mancuernas cerca de las piernas, con la espalda recta, y sube."),
    _f("rdl_1p", "Peso muerto rumano a una pierna", "bisagra", "mancuernas", 3,
       "Con una mancuerna, inclina el torso mientras una pierna sube hacia atrás. Espalda recta, cadera nivelada.", "reps_lado"),
    _f("peso_muerto", "Peso muerto con barra", "bisagra", "gym", 2,
       "Barra cerca de las espinillas, espalda neutra. Empuja el piso con las piernas y estira la cadera. Empieza con poco peso y pide revisión de técnica."),
    _f("hip_thrust", "Hip thrust con barra", "bisagra", "gym", 2,
       "Espalda alta apoyada en un banco y la barra sobre la cadera (con protección). Sube la cadera apretando glúteos y baja controlado."),
    _f("curl_femoral", "Curl femoral en máquina", "bisagra", "gym", 1,
       "Dobla las rodillas llevando los talones hacia los glúteos y regresa lento."),
    _f("hiperextension", "Hiperextensiones", "bisagra", "gym", 1,
       "En el banco romano, baja el torso con la espalda recta y sube hasta alinear el cuerpo, sin arquearte de más."),

    # ---- Pantorrillas ----
    _f("talones", "Elevación de talones", "pantorrilla", "nada", 1,
       "De pie, sube de puntas lo más alto que puedas, pausa y baja lento. Puedes apoyarte en una pared."),
    _f("talones_escalon", "Elevación de talones en escalón", "pantorrilla", "nada", 2,
       "Con las puntas sobre un escalón, baja los talones por debajo del escalón y sube lo más alto posible."),
    _f("talones_1p", "Elevación de talones a una pierna", "pantorrilla", "nada", 2,
       "Igual que la elevación de talones, pero sobre una sola pierna.", "reps_lado"),
    _f("talones_manc", "Elevación de talones con mancuernas", "pantorrilla", "mancuernas", 1,
       "Con una mancuerna en cada mano, sube de puntas, pausa y baja lento."),
    _f("talones_maquina", "Elevación de talones en máquina", "pantorrilla", "gym", 1,
       "Sube de puntas con recorrido completo y baja lento hasta sentir el estiramiento."),

    # ---- Empuje horizontal (pecho) ----
    _f("flexion_pared", "Flexiones contra la pared", "empuje_h", "nada", 1,
       "Manos en la pared a la altura del pecho y el cuerpo recto. Dobla los codos acercando el pecho y empuja."),
    _f("flexion_inclinada", "Flexiones inclinadas (manos en una silla)", "empuje_h", "nada", 1,
       "Manos en el borde de una mesa o silla firme, cuerpo recto. Baja el pecho y empuja."),
    _f("flexion_rodillas", "Flexiones con rodillas apoyadas", "empuje_h", "nada", 1,
       "Apoya las rodillas en el piso con el cuerpo recto de rodillas a cabeza. Baja el pecho y empuja."),
    _f("flexion", "Flexiones de brazos", "empuje_h", "nada", 2,
       "Manos bajo los hombros, cuerpo recto como una tabla. Baja el pecho cerca del piso y empuja."),
    _f("flexion_lenta", "Flexiones lentas", "empuje_h", "nada", 2,
       "Flexión normal bajando en 3 segundos y subiendo en 1. Mantén el abdomen firme."),
    _f("flexion_diamante", "Flexiones diamante", "empuje_h", "nada", 3,
       "Manos juntas bajo el pecho formando un rombo. Baja y empuja (trabaja más los tríceps)."),
    _f("flexion_pies", "Flexiones con pies elevados", "empuje_h", "nada", 3,
       "Pies sobre una silla firme y manos en el piso. Baja el pecho con el cuerpo recto y empuja."),
    _f("press_suelo", "Press de pecho en el suelo con mancuernas", "empuje_h", "mancuernas", 1,
       "Acostado con las rodillas dobladas, mancuernas a la altura del pecho. Empuja hacia arriba sin bloquear los codos y baja hasta que los codos toquen el piso."),
    _f("aperturas", "Aperturas con mancuernas", "empuje_h", "mancuernas", 2,
       "Acostado, brazos abiertos con los codos ligeramente doblados. Junta las mancuernas arriba y baja lento. Usa poco peso."),
    _f("press_maquina", "Press de pecho en máquina", "empuje_h", "gym", 1,
       "Sentado con la espalda apoyada, empuja las manijas al frente sin bloquear los codos y regresa lento."),
    _f("press_banca", "Press de banca con barra", "empuje_h", "gym", 2,
       "Acostado en el banco, baja la barra al pecho con control y empuja. Si usas bastante peso, pide que alguien te asista."),
    _f("press_inclinado", "Press inclinado con mancuernas", "empuje_h", "gym", 2,
       "En banco inclinado, empuja las mancuernas hacia arriba juntándolas un poco y baja controlado."),
    _f("cruce_poleas", "Cruce en poleas", "empuje_h", "gym", 2,
       "De pie entre las poleas altas, junta las manos al frente con los codos ligeramente doblados y regresa lento."),

    # ---- Empuje vertical (hombros) ----
    _f("pike_rodillas", "Flexión pike con rodillas dobladas", "empuje_v", "nada", 1,
       "Cadera alta formando una V invertida, rodillas ligeramente dobladas. Dobla los codos llevando la cabeza hacia el piso entre las manos y empuja."),
    _f("press_botellas", "Press de hombros con botellas de agua", "empuje_v", "nada", 1,
       "De pie, botellas (o una mochila) a la altura de los hombros. Empuja hacia arriba sin arquear la espalda y baja controlado."),
    _f("pike", "Flexión pike", "empuje_v", "nada", 2,
       "Cadera alta con piernas casi estiradas. Baja la cabeza entre las manos y empuja hacia arriba."),
    _f("pike_elevado", "Flexión pike con pies elevados", "empuje_v", "nada", 3,
       "Igual que la pike, con los pies sobre una silla firme para cargar más peso en los hombros."),
    _f("press_hombro_manc", "Press de hombros con mancuernas", "empuje_v", "mancuernas", 1,
       "Mancuernas a la altura de los hombros. Empuja hacia arriba sin arquear la espalda y baja controlado."),
    _f("elev_lateral", "Elevaciones laterales", "empuje_v", "mancuernas", 1,
       "Mancuernas ligeras a los lados. Sube los brazos hasta la altura de los hombros con los codos ligeramente doblados y baja lento."),
    _f("arnold", "Press Arnold", "empuje_v", "mancuernas", 2,
       "Empieza con las palmas hacia ti frente al pecho y gira las muñecas mientras empujas hacia arriba."),
    _f("press_militar", "Press militar con barra", "empuje_v", "gym", 2,
       "De pie, barra a la altura de los hombros. Empuja hacia arriba con el abdomen firme y baja controlado."),
    _f("press_hombro_maq", "Press de hombros en máquina", "empuje_v", "gym", 1,
       "Sentado con la espalda apoyada, empuja las manijas hacia arriba y regresa lento."),

    # ---- Jale horizontal (espalda) ----
    _f("ytw", "Y-T-W boca abajo", "jale_h", "nada", 1,
       "Boca abajo, lleva los brazos formando una Y, luego una T y luego una W, apretando los omóplatos y sin encoger el cuello."),
    _f("remo_mochila", "Remo con mochila cargada", "jale_h", "nada", 1,
       "Inclinado hacia delante con la espalda recta, jala la mochila (con libros) hacia el abdomen con los codos pegados y baja controlado."),
    _f("remo_invertido", "Remo invertido bajo una mesa", "jale_h", "nada", 2,
       "Acuéstate bajo una mesa muy firme, sujeta el borde con el cuerpo recto y jala el pecho hacia la mesa. Asegúrate de que la mesa no se mueva."),
    _f("remo_inv_pies", "Remo invertido con pies elevados", "jale_h", "nada", 3,
       "Como el remo invertido, pero con los pies sobre una silla para que sea más difícil."),
    _f("remo_manc", "Remo a una mano con mancuerna", "jale_h", "mancuernas", 1,
       "Apoya una mano y una rodilla en una silla o banco, espalda recta. Jala la mancuerna hacia la cadera y baja controlado.", "reps_lado"),
    _f("remo_liga", "Remo sentado con liga", "jale_h", "mancuernas", 1,
       "Sentado con las piernas estiradas y la liga en los pies, jala hacia el abdomen juntando los omóplatos."),
    _f("remo_inclinado", "Remo inclinado con dos mancuernas", "jale_h", "mancuernas", 2,
       "Torso inclinado con la espalda recta. Jala ambas mancuernas hacia la cadera y baja controlado."),
    _f("remo_maquina", "Remo en máquina", "jale_h", "gym", 1,
       "Sentado con el pecho apoyado, jala las manijas hacia ti juntando los omóplatos y regresa lento."),
    _f("remo_polea", "Remo en polea baja", "jale_h", "gym", 1,
       "Sentado con la espalda recta, jala el agarre hacia el abdomen sin balancear el torso y regresa lento."),
    _f("remo_barra", "Remo con barra", "jale_h", "gym", 2,
       "Torso inclinado con la espalda recta. Jala la barra hacia el abdomen y baja controlado. Usa poco peso al inicio."),

    # ---- Jale vertical (espalda alta) ----
    _f("pulldown_suelo", "Jalón de dorsal boca abajo", "jale_v", "nada", 1,
       "Boca abajo con los brazos estirados al frente. Jala los codos hacia las costillas levantando un poco el pecho y regresa."),
    _f("jalon_liga", "Jalón con liga", "jale_v", "mancuernas", 1,
       "Liga sujeta en un punto alto y firme (con ancla para puerta). Jala hacia el pecho juntando los omóplatos y regresa lento."),
    _f("pullover", "Pullover con mancuerna", "jale_v", "mancuernas", 2,
       "Acostado, sostén una mancuerna con ambas manos sobre el pecho. Bájala detrás de la cabeza con los codos ligeramente doblados y regresa."),
    _f("jalon_pecho", "Jalón al pecho en polea", "jale_v", "gym", 1,
       "Sentado, jala la barra hacia la parte alta del pecho llevando los codos hacia abajo y regresa lento."),
    _f("dominada_asist", "Dominadas asistidas", "jale_v", "gym", 2,
       "Usa la máquina asistida o una liga para ayudarte. Sube hasta pasar la barbilla de la barra y baja lento."),
    _f("dominada", "Dominadas", "jale_v", "gym", 3,
       "Cuelga de la barra, sube hasta pasar la barbilla y baja controlado sin balancearte."),

    # ---- Core ----
    _f("plancha", "Plancha", "core", "nada", 1,
       "Apoya antebrazos y puntas de los pies, cuerpo en línea recta de la cabeza a los talones, abdomen y glúteos apretados. No dejes caer la cadera.", "seg"),
    _f("plancha_rodillas", "Plancha con rodillas apoyadas", "core", "nada", 1,
       "Igual que la plancha, pero con las rodillas en el piso. Mantén el cuerpo recto de rodillas a cabeza.", "seg"),
    _f("dead_bug", "Bicho muerto (dead bug)", "core", "nada", 1,
       "Acostado con los brazos arriba y las rodillas a 90°. Baja un brazo y la pierna contraria sin despegar la espalda baja del piso; alterna.", "reps_lado"),
    _f("bird_dog", "Perro-pájaro (bird-dog)", "core", "nada", 1,
       "En cuatro apoyos, estira un brazo y la pierna contraria manteniendo la cadera nivelada; alterna.", "reps_lado"),
    _f("crunch", "Crunch abdominal", "core", "nada", 1,
       "Acostado con las rodillas dobladas, sube los hombros del piso contrayendo el abdomen, sin jalar el cuello."),
    _f("plancha_lateral", "Plancha lateral", "core", "nada", 2,
       "De lado, apoyado en el antebrazo, sube la cadera formando una línea recta y mantén.", "seg_lado"),
    _f("elev_piernas", "Elevación de piernas acostado", "core", "nada", 2,
       "Con la espalda baja pegada al piso, sube las piernas casi estiradas y baja lento. Si se te arquea la espalda, dobla las rodillas."),
    _f("giro_ruso", "Giros rusos", "core", "nada", 2,
       "Sentado con el torso inclinado atrás y los pies en el piso, lleva las manos de un lado a otro girando el torso."),
    _f("plancha_toque", "Plancha con toque de hombro", "core", "nada", 2,
       "En plancha alta, toca un hombro con la mano contraria sin balancear la cadera; alterna.", "reps_lado"),
    _f("barca", "Barca (hollow hold)", "core", "nada", 3,
       "Acostado, levanta hombros y piernas estiradas del piso con la espalda baja pegada y mantén.", "seg"),
    _f("abdomen_v", "Abdominales en V", "core", "nada", 3,
       "Acostado, sube a la vez piernas y torso intentando tocar las puntas de los pies y baja con control."),
    _f("pallof", "Press Pallof con liga", "core", "mancuernas", 2,
       "De lado al anclaje de la liga, sostenla al pecho y estira los brazos al frente sin dejar que te gire; regresa.", "reps_lado"),
    _f("lenador", "Leñador con mancuerna", "core", "mancuernas", 2,
       "Con una mancuerna en ambas manos, baja en diagonal de un hombro a la cadera contraria girando el torso.", "reps_lado"),
    _f("crunch_polea", "Crunch en polea alta", "core", "gym", 2,
       "Arrodillado frente a la polea, baja el torso contrayendo el abdomen sin jalar con los brazos."),
    _f("rodillas_colgado", "Elevación de rodillas colgado", "core", "gym", 3,
       "Colgado de la barra, sube las rodillas al pecho sin balancearte y baja lento."),

    # ---- Bíceps ----
    _f("curl_mochila", "Curl con mochila cargada", "brazos_b", "nada", 1,
       "Sostén la mochila (con libros) por las asas y flexiona los codos subiéndola hacia el pecho; baja lento."),
    _f("curl_isometrico", "Curl isométrico con toalla", "brazos_b", "nada", 1,
       "Pisa el centro de una toalla y jala los extremos como en un curl mientras el pie presiona hacia abajo. Mantén la tensión.", "reps_lado"),
    _f("curl_manc", "Curl de bíceps con mancuernas", "brazos_b", "mancuernas", 1,
       "De pie, codos pegados al cuerpo. Sube las mancuernas flexionando los codos y baja lento."),
    _f("curl_martillo", "Curl martillo", "brazos_b", "mancuernas", 1,
       "Igual que el curl, pero con las palmas mirándose entre sí (agarre neutro)."),
    _f("curl_liga", "Curl con liga", "brazos_b", "mancuernas", 1,
       "Pisa la liga y flexiona los codos subiendo las manos hacia los hombros; baja lento."),
    _f("curl_concentrado", "Curl concentrado", "brazos_b", "mancuernas", 2,
       "Sentado, codo apoyado en la parte interna del muslo. Sube la mancuerna despacio y baja lento.", "reps_lado"),
    _f("curl_barra", "Curl con barra Z", "brazos_b", "gym", 1,
       "De pie, codos pegados. Sube la barra flexionando los codos sin balancear el cuerpo y baja lento."),
    _f("curl_polea", "Curl en polea baja", "brazos_b", "gym", 1,
       "Frente a la polea, flexiona los codos subiendo el agarre hacia los hombros y regresa lento."),

    # ---- Tríceps ----
    _f("fondos_silla", "Fondos de tríceps en silla", "brazos_t", "nada", 1,
       "Manos en el borde de una silla firme (que no se mueva). Baja doblando los codos hacia atrás, sin abrirlos, y sube estirando los brazos."),
    _f("flexion_cerrada", "Flexiones con codos pegados", "brazos_t", "nada", 2,
       "Flexión con las manos bajo los hombros y los codos rozando el torso al bajar (trabaja tríceps)."),
    _f("ext_triceps", "Extensión de tríceps sobre la cabeza", "brazos_t", "mancuernas", 1,
       "Sostén una mancuerna con ambas manos arriba de la cabeza. Dobla los codos para bajarla detrás de la cabeza y estira."),
    _f("patada_triceps", "Patada de tríceps", "brazos_t", "mancuernas", 1,
       "Torso inclinado y codo pegado al cuerpo. Estira el brazo hacia atrás y regresa lento.", "reps_lado"),
    _f("jalon_triceps", "Jalón de tríceps en polea", "brazos_t", "gym", 1,
       "Con los codos pegados al cuerpo, empuja el agarre hacia abajo hasta estirar los brazos y regresa lento."),
    _f("press_frances", "Press francés con barra Z", "brazos_t", "gym", 2,
       "Acostado, baja la barra hacia la frente doblando sólo los codos y estira de nuevo. Usa poco peso."),
    _f("fondos_paralelas", "Fondos en paralelas", "brazos_t", "gym", 3,
       "Sostenido en las paralelas, baja doblando los codos hacia atrás y sube sin balancearte."),
]


def _c(id_, nombre, equipo, nivel, impacto, como, constante=False):
    return {"id": id_, "nombre": nombre, "equipo": equipo, "nivel": nivel, "impacto": impacto,
            "como": como, "constante": constante, "emoji": "🏃"}


CARDIO = [
    # sin impacto
    _c("marcha_rodillas", "Marcha con rodillas altas", "nada", 1, False,
       "Marcha en el lugar subiendo las rodillas a la altura de la cadera y moviendo los brazos."),
    _c("caminata", "Caminata rápida", "nada", 1, False,
       "Camina a paso rápido moviendo los brazos. Debes poder hablar, pero no cantar.", True),
    _c("step_jacks", "Jumping jacks sin salto", "nada", 1, False,
       "Da un paso al lado con un pie mientras subes los brazos sobre la cabeza, regresa y alterna."),
    _c("boxeo", "Boxeo al aire", "nada", 1, False,
       "Lanza golpes directos y ganchos al aire con un pequeño rebote en las piernas y la guardia arriba."),
    _c("escalon_cardio", "Subir y bajar un escalón", "nada", 1, False,
       "Sube y baja de un escalón firme alternando el pie con el que empiezas."),
    _c("baile", "Baile libre", "nada", 1, False,
       "Pon tu música favorita y muévete sin parar. Lo importante es no detenerte.", True),
    _c("escaladores_c", "Escaladores (mountain climbers)", "nada", 2, False,
       "En plancha alta, lleva las rodillas al pecho de forma alternada a buen ritmo."),
    _c("oso", "Caminata de oso (bear crawl)", "nada", 2, False,
       "En cuatro apoyos con las rodillas separadas del piso, avanza y retrocede con mano y pie contrarios."),
    _c("medio_burpee", "Burpee sin salto", "nada", 2, False,
       "Baja las manos al piso, lleva los pies atrás a plancha, regrésalos y ponte de pie."),
    _c("thruster", "Thrusters con mancuernas ligeras", "mancuernas", 2, False,
       "Sentadilla con las mancuernas en los hombros y, al subir, empújalas arriba en un solo movimiento."),
    _c("bici", "Bicicleta (fija o en la calle)", "gym", 1, False,
       "Pedalea a ritmo constante con la espalda recta.", True),
    _c("eliptica", "Elíptica", "gym", 1, False,
       "Muévete a ritmo constante con los brazos y las piernas coordinados.", True),
    _c("banda", "Caminata en banda con inclinación", "gym", 1, False,
       "Camina con una inclinación suave sin apoyarte en los pasamanos.", True),
    _c("remo_ergo", "Remo en máquina", "gym", 2, False,
       "Empuja con las piernas, luego jala con la espalda y los brazos; regresa en el orden inverso.", True),
    _c("escaladora", "Escaladora (stair climber)", "gym", 2, False,
       "Sube pasos continuos con la espalda recta y sin apoyar el peso en los brazos.", True),
    # con impacto
    _c("trote_lugar", "Trote en el lugar", "nada", 1, True,
       "Trota sin avanzar con aterrizajes suaves sobre la punta de los pies."),
    _c("trote", "Trote suave", "nada", 1, True,
       "Trota a un ritmo en que puedas hablar con frases cortas.", True),
    _c("jumping", "Jumping jacks", "nada", 1, True,
       "Salta abriendo piernas y brazos a la vez y regresa al centro."),
    _c("talones_gluteo", "Talones al glúteo", "nada", 1, True,
       "Trota llevando los talones hacia los glúteos."),
    _c("skipping", "Rodillas altas rápidas (skipping)", "nada", 2, True,
       "Corre en el lugar subiendo las rodillas a la altura de la cadera lo más rápido que puedas."),
    _c("cuerda", "Saltar la cuerda", "nada", 2, True,
       "Saltos pequeños sobre la punta de los pies, muñecas relajadas.", True),
    _c("patinador", "Saltos de patinador", "nada", 2, True,
       "Salta de lado a lado de una pierna a la otra balanceando los brazos."),
    _c("burpee", "Burpee", "nada", 3, True,
       "Baja a plancha, haz una flexión, regresa los pies, salta con los brazos arriba."),
    _c("sprint", "Carreras cortas (sprints)", "nada", 3, True,
       "Corre muy rápido en un espacio abierto y seguro y camina para recuperarte."),
]


def _w(id_, nombre, zona, como):
    return {"id": id_, "nombre": nombre, "zona": zona, "como": como, "emoji": "🔥"}


CALENTAMIENTO = [
    _w("marcha_cal", "Marcha en el lugar", "general",
       "Camina en el lugar elevando un poco las rodillas y moviendo los brazos."),
    _w("rot_torso", "Rotaciones de torso", "general",
       "Pies al ancho de hombros; gira el torso a un lado y al otro dejando que los brazos te acompañen."),
    _w("gato_camello", "Gato-camello", "general",
       "En cuatro apoyos, arquea la espalda hacia arriba y luego hacia abajo, lento."),
    _w("rot_tobillos", "Rotación de tobillos y muñecas", "general",
       "Dibuja círculos con tobillos y muñecas, en ambos sentidos."),
    _w("paso_lateral", "Pasos laterales con brazos arriba", "general",
       "Da pasos hacia los lados subiendo los brazos sobre la cabeza."),
    _w("circulos_brazos", "Círculos de brazos", "superior",
       "Dibuja círculos grandes con los brazos, hacia adelante y luego hacia atrás."),
    _w("rot_hombros", "Rotación de hombros", "superior",
       "Sube los hombros hacia las orejas y rótalos hacia atrás y hacia adelante."),
    _w("apertura_brazos", "Apertura de brazos", "superior",
       "Abre los brazos en cruz y llévalos al frente como un abrazo grande; repite."),
    _w("rot_cadera", "Círculos de cadera", "inferior",
       "Manos en la cintura; dibuja círculos amplios con la cadera en ambos sentidos."),
    _w("balanceo_piernas", "Balanceo de piernas", "inferior",
       "Sujétate de una pared y balancea una pierna adelante y atrás, luego de lado a lado. Cambia de pierna."),
    _w("sentadilla_lenta", "Sentadilla lenta sin peso", "inferior",
       "Baja y sube despacio, con la espalda recta, para mover rodillas y cadera."),
]


def _m(id_, nombre, zonas, como, nivel=1, lado=True):
    return {"id": id_, "nombre": nombre, "zonas": set(zonas), "como": como, "nivel": nivel,
            "lado": lado, "emoji": "🧘"}


MOVILIDAD = [
    _m("est_cuadriceps", "Estiramiento de cuádriceps de pie", ("inferior",),
       "Sujeta un pie detrás con la mano, rodillas juntas y cadera al frente. Apóyate en una pared si lo necesitas."),
    _m("est_isquios", "Estiramiento de parte trasera del muslo", ("inferior",),
       "Sentado con una pierna estirada, inclínate hacia adelante con la espalda recta hasta sentir el estiramiento."),
    _m("est_gemelo", "Estiramiento de pantorrilla en la pared", ("inferior",),
       "Manos en la pared, una pierna atrás con el talón en el piso; inclínate hacia la pared."),
    _m("figura_4", "Figura 4 para glúteos", ("inferior", "espalda"),
       "Acostado, cruza un tobillo sobre la rodilla contraria y jala el muslo hacia el pecho."),
    _m("flexor_cadera", "Zancada baja (flexor de cadera)", ("inferior",),
       "En zancada con la rodilla de atrás en el piso, lleva la cadera suavemente hacia adelante y arriba."),
    _m("mariposa", "Mariposa sentado", ("inferior",),
       "Sentado con las plantas de los pies juntas, deja caer las rodillas y mantén la espalda larga.", lado=False),
    _m("sentadilla_profunda", "Sentadilla profunda con apoyo", ("inferior",),
       "Baja a una sentadilla profunda sosteniéndote de algo firme, con los codos empujando las rodillas hacia afuera.",
       nivel=2, lado=False),
    _m("perro_abajo", "Perro boca abajo", ("inferior", "superior", "espalda"),
       "Cadera alta formando una V invertida, talones hacia el piso y espalda larga.", nivel=2, lado=False),
    _m("nino", "Postura del niño", ("espalda", "superior"),
       "De rodillas, siéntate sobre los talones y estira los brazos al frente apoyando la frente en el piso.",
       lado=False),
    _m("pecho_pared", "Apertura de pecho en la pared", ("superior",),
       "Antebrazo apoyado en una pared o marco de puerta, gira el cuerpo suavemente hacia el lado contrario."),
    _m("hombro_cruzado", "Estiramiento cruzado de hombro", ("superior",),
       "Lleva un brazo estirado frente al pecho y sujétalo con el otro brazo."),
    _m("triceps_codo", "Estiramiento de tríceps", ("superior",),
       "Lleva un codo hacia arriba detrás de la cabeza y empújalo suavemente con la otra mano."),
    _m("antebrazo", "Estiramiento de antebrazos", ("superior",),
       "Brazo estirado al frente con la palma hacia arriba; con la otra mano jala suavemente los dedos hacia ti."),
    _m("dorsal_lateral", "Inclinación lateral con brazo arriba", ("superior", "espalda"),
       "De pie, sube un brazo y inclínate hacia el lado contrario sintiendo el costado."),
    _m("rot_toracica", "Rotación torácica en cuatro apoyos", ("espalda", "superior"),
       "En cuatro apoyos, pon una mano en la nuca y abre el codo hacia el techo girando el torso."),
    _m("cobra", "Cobra suave", ("core", "espalda"),
       "Boca abajo, apoya los antebrazos y levanta el pecho sin dolor en la espalda baja.", lado=False),
    _m("torsion", "Torsión de columna acostado", ("espalda", "core", "inferior"),
       "Acostado, lleva las rodillas dobladas hacia un lado y mira al lado contrario."),
    _m("cuello", "Estiramiento lateral de cuello", ("superior",),
       "Inclina suavemente la oreja hacia el hombro sin forzar; relaja el hombro contrario."),
]

_ZONAS_SESION = {
    "inferior": {"inferior"},
    "superior": {"superior", "espalda"},
    "core": {"core", "espalda"},
}

# ----------------------------------------------------------------------------------------------
# Parámetros por objetivo: valores para (principiante, intermedio, avanzado)
# ----------------------------------------------------------------------------------------------
PARAMS = {
    "bajar_peso": {"series": (2, 3, 3), "reps": ("10-12", "12-15", "12-15"),
                   "seg": ("20-30", "30-40", "40-50"), "descanso": (50, 40, 35), "cardio": 0.30},
    "masa": {"series": (2, 3, 4), "reps": ("10-12", "8-12", "8-12"),
             "seg": ("20-30", "30-45", "45-60"), "descanso": (60, 75, 90), "cardio": 0.0},
    "fuerza": {"series": (3, 4, 5), "reps": ("6-8", "5-8", "3-6"),
               "seg": ("20-30", "30-45", "45-60"), "descanso": (90, 120, 150), "cardio": 0.0},
    "activo": {"series": (2, 2, 3), "reps": ("10-12", "10-12", "10-12"),
               "seg": ("20-30", "30-40", "40-50"), "descanso": (50, 45, 45), "cardio": 0.25},
    "resistencia": {"series": (2, 3, 3), "reps": ("12-15", "15-20", "15-20"),
                    "seg": ("20-30", "30-40", "40-50"), "descanso": (40, 30, 30), "cardio": 0.35},
}

# (minutos de calentamiento, minutos de enfriamiento) según la duración elegida
TIEMPOS = {20: (4, 3), 30: (5, 4), 45: (5, 5), 60: (6, 5)}
# estiramientos en una sesión de movilidad
MOV_CANTIDAD = {20: 5, 30: 7, 45: 9, 60: 10}
# intervalos de cardio (trabajo, descanso) en segundos
INTERVALOS = {1: (20, 40), 2: (30, 30), 3: (40, 20)}
SOSTENER = {1: "20-30", 2: "30-40", 3: "40-60"}
INTENSIDAD_CONTINUA = {
    1: "Ritmo suave: podrías platicar sin problema (4-5 de 10).",
    2: "Ritmo moderado: puedes hablar en frases cortas (6 de 10).",
    3: "Ritmo moderado-fuerte: sólo frases muy cortas (6-7 de 10).",
}

PLANTILLAS = {
    "FULL_A": ("Cuerpo completo A", "🏋️",
               ["rodilla", "empuje_h", "jale_h", "bisagra", "core", "empuje_v", "jale_v", "unilateral",
                "brazos_b", "brazos_t", "pantorrilla", "core"]),
    "FULL_B": ("Cuerpo completo B", "🏋️",
               ["bisagra", "empuje_v", "jale_v", "unilateral", "core", "empuje_h", "jale_h", "rodilla",
                "brazos_t", "brazos_b", "pantorrilla", "core"]),
    "FULL_C": ("Cuerpo completo C", "🏋️",
               ["unilateral", "empuje_h", "jale_v", "rodilla", "core", "bisagra", "empuje_v", "jale_h",
                "brazos_b", "core", "brazos_t", "pantorrilla"]),
    "UPPER_A": ("Tren superior A", "💪",
                ["empuje_h", "jale_h", "empuje_v", "jale_v", "brazos_b", "brazos_t", "core", "empuje_h",
                 "jale_h", "core"]),
    "UPPER_B": ("Tren superior B", "💪",
                ["jale_v", "empuje_v", "jale_h", "empuje_h", "brazos_t", "brazos_b", "core", "jale_h",
                 "empuje_h", "core"]),
    "LOWER_A": ("Tren inferior A", "🦵",
                ["rodilla", "bisagra", "unilateral", "pantorrilla", "core", "bisagra", "rodilla", "core"]),
    "LOWER_B": ("Tren inferior B", "🦵",
                ["bisagra", "rodilla", "unilateral", "core", "pantorrilla", "unilateral", "bisagra", "core"]),
    "PUSH": ("Empuje: pecho, hombros y tríceps", "💪",
             ["empuje_h", "empuje_v", "empuje_h", "brazos_t", "empuje_v", "core", "empuje_h", "brazos_t", "core"]),
    "PULL": ("Jalón: espalda y bíceps", "💪",
             ["jale_v", "jale_h", "jale_h", "brazos_b", "jale_v", "core", "jale_h", "brazos_b", "core"]),
    "LEGS": ("Piernas y glúteos", "🦵",
             ["rodilla", "bisagra", "unilateral", "pantorrilla", "bisagra", "core", "unilateral", "rodilla", "pantorrilla"]),
}

# sesiones de fuerza según cuántos días de fuerza hay en la semana
PLAN_FUERZA = {
    2: ["FULL_A", "FULL_B"],
    3: ["FULL_A", "FULL_B", "FULL_C"],
    4: ["UPPER_A", "LOWER_A", "UPPER_B", "LOWER_B"],
    5: ["PUSH", "PULL", "LEGS", "UPPER_A", "LOWER_A"],
    6: ["PUSH", "PULL", "LEGS", "PUSH", "PULL", "LEGS"],
}
# máximo de días de fuerza por semana según el nivel (los demás días se vuelven cardio ligero y movilidad)
MAX_DIAS_FUERZA = {1: 3, 2: 4, 3: 6}
PLAN_RESISTENCIA = {
    2: ["CARDIO", "FULL_A"],
    3: ["CARDIO", "FULL_A", "CARDIO"],
    4: ["CARDIO", "FULL_A", "CARDIO", "FULL_B"],
    5: ["CARDIO", "FULL_A", "CARDIO", "FULL_B", "CARDIO"],
    6: ["CARDIO", "FULL_A", "CARDIO", "FULL_B", "CARDIO", "RECUP"],
}
MOV_SESIONES = {
    "MOV_INF": ("Movilidad: piernas y cadera", "🧘", ("inferior",)),
    "MOV_SUP": ("Movilidad: hombros, pecho y espalda", "🧘", ("superior", "espalda")),
    "MOV_FULL": ("Movilidad: cuerpo completo", "🧘", ("inferior", "superior", "espalda", "core")),
}

PROGRESION = {
    "bajar_peso": [
        "Semana 1: aprende la técnica con un esfuerzo suave (que te sobren 3 repeticiones).",
        "Semana 2: llega al número más alto de repeticiones en todas las series.",
        "Semana 3: sube la dificultad (variante más difícil o más peso) o suma 5 minutos al cardio.",
        "Semana 4: semana de descarga: haz una serie menos y recupérate. Luego pulsa «Cambiar ejercicios» y repite.",
    ],
    "masa": [
        "Semana 1: aprende la técnica con un esfuerzo suave (que te sobren 3 repeticiones).",
        "Semana 2: llega al número más alto de repeticiones en todas las series.",
        "Semana 3: sube la dificultad (más peso o una variante más difícil) en los ejercicios principales.",
        "Semana 4: semana de descarga: una serie menos en cada ejercicio. Luego pulsa «Cambiar ejercicios» y repite.",
    ],
    "fuerza": [
        "Semana 1: técnica perfecta con cargas cómodas (que te sobren 3 repeticiones).",
        "Semana 2: sube un poco la carga o pasa a una variante más difícil en los ejercicios principales.",
        "Semana 3: vuelve a subir la carga sólo si hiciste todas las repeticiones con buena técnica.",
        "Semana 4: semana de descarga: usa cargas ligeras y una serie menos. Luego pulsa «Cambiar ejercicios» y repite.",
    ],
    "activo": [
        "Semana 1: ve a tu ritmo y disfruta el movimiento.",
        "Semana 2: intenta completar todas las series sin saltarte ninguna.",
        "Semana 3: sube un poco la dificultad en lo que se te haga fácil.",
        "Semana 4: semana tranquila; luego pulsa «Cambiar ejercicios» para renovar la rutina.",
    ],
    "resistencia": [
        "Semana 1: termina cada sesión sintiendo que podías seguir un poco más.",
        "Semana 2: suma 2 o 3 minutos al cardio principal.",
        "Semana 3: suma otros 2 o 3 minutos o acorta los descansos 5 segundos.",
        "Semana 4: semana de descarga: reduce un tercio del tiempo. Luego pulsa «Cambiar ejercicios» y repite.",
    ],
    "flexibilidad": [
        "Semana 1: mantén cada posición con respiración lenta, sólo hasta sentir tensión suave.",
        "Semana 2: añade 5 segundos a cada posición.",
        "Semana 3: añade una serie más en las zonas que más te cuesten.",
        "Semana 4: repite con calma y pulsa «Cambiar ejercicios» para renovar la rutina.",
    ],
}

CONSEJOS_GENERALES = [
    "💧 Toma agua antes, durante y después de entrenar.",
    "😴 Dormir bien te ayuda a recuperarte y a rendir mejor.",
    "🧠 Que la técnica sea buena pesa más que hacer muchas repeticiones.",
    "🛑 Si sientes dolor punzante, mareo, falta de aire fuera de lo normal o dolor en el pecho, detente y consulta a un médico.",
]
CONSEJOS_OBJETIVO = {
    "bajar_peso": [
        "🚶 Sumar pasos durante el día ayuda mucho: usa el contador de pasos de la app.",
        "🥗 La alimentación influye bastante. Si quieres un plan de comidas, consulta a un nutriólogo.",
    ],
    "masa": [
        "🍗 Para crecer necesitas comer suficiente y descansar. Un nutriólogo puede orientarte con tu alimentación.",
        "📈 Sube la dificultad poco a poco: mejor constante que apurado.",
    ],
    "fuerza": [
        "⏱️ Respeta los descansos largos: sirven para rendir en la siguiente serie.",
        "🔥 En el primer ejercicio de cada día haz 1 o 2 series ligeras de aproximación antes de las series reales.",
    ],
    "activo": [
        "🚶 Cualquier movimiento suma. Intenta llegar a tu meta de pasos aun en días de descanso.",
        "🎲 Cambia los ejercicios de vez en cuando para no aburrirte.",
    ],
    "resistencia": [
        "🌬️ Respira de forma constante; si no puedes hablar con frases cortas, baja el ritmo.",
        "📆 Aumenta el tiempo poco a poco, no todo en la misma semana.",
    ],
    "flexibilidad": [
        "🌬️ Respira lento y profundo; nunca llegues al dolor, sólo a una tensión suave.",
        "🔁 Lo que más funciona es la constancia: pocos minutos casi todos los días.",
    ],
}

# ----------------------------------------------------------------------------------------------
# Respuestas del cuestionario
# ----------------------------------------------------------------------------------------------

def respuestas_iniciales(ejercicio_registro):
    hace = (ejercicio_registro or "").strip().lower() in ("sí", "si")
    return {
        "objetivo": None,
        "nivel": "intermedio" if hace else "principiante",
        "dias": [0, 2, 4],
        "lugar": "casa",
        "minutos": 30,
        "sin_impacto": False,
        "cuidado": False,
        "variante": 0,
    }


def limpiar_respuestas(entrada):
    if not isinstance(entrada, dict):
        return None, "Datos no válidos."
    objetivo = entrada.get("objetivo")
    if objetivo not in OBJETIVOS:
        return None, "Elige tu objetivo."
    nivel = entrada.get("nivel")
    if nivel not in NIVELES:
        return None, "Elige tu nivel."
    lugar = entrada.get("lugar")
    if lugar not in LUGARES:
        return None, "Elige dónde vas a entrenar."
    try:
        minutos = int(entrada.get("minutos"))
    except (TypeError, ValueError):
        minutos = 0
    if minutos not in MINUTOS_VALIDOS:
        return None, "Elige cuánto tiempo tienes por sesión."
    dias = set()
    for d in entrada.get("dias") or []:
        try:
            d = int(d)
        except (TypeError, ValueError):
            continue
        if 0 <= d <= 6:
            dias.add(d)
    if not 2 <= len(dias) <= 6:
        return None, "Elige entre 2 y 6 días para entrenar."
    try:
        variante = int(entrada.get("variante") or 0)
    except (TypeError, ValueError):
        variante = 0
    return {
        "objetivo": objetivo, "nivel": nivel, "dias": sorted(dias), "lugar": lugar,
        "minutos": minutos, "sin_impacto": bool(entrada.get("sin_impacto")),
        "cuidado": bool(entrada.get("cuidado")), "variante": variante % 1000,
    }, None


# ----------------------------------------------------------------------------------------------
# Piezas del generador
# ----------------------------------------------------------------------------------------------

def _medio(rango):
    partes = [int(p) for p in rango.split("-")]
    return sum(partes) / len(partes)


def _segundos_serie(unidad, seg_rango):
    t = _medio(seg_rango) if unidad.startswith("seg") else 40
    return t * (2 if unidad.endswith("_lado") else 1)


def _texto_repeticiones(unidad, reps, seg):
    if unidad == "reps":
        return f"{reps} repeticiones"
    if unidad == "reps_lado":
        return f"{reps} repeticiones por lado"
    if unidad == "seg":
        return f"{seg} segundos"
    return f"{seg} segundos por lado"


def _elegir(candidatos, ctx, usados_semana, usados_sesion, rng):
    disponibles = [c for c in candidatos if c["id"] not in usados_sesion]
    if not disponibles:
        return None
    nuevos = [c for c in disponibles if c["id"] not in usados_semana]
    base = nuevos or disponibles

    def puntaje(c):
        return (2 if c["nivel"] == ctx["nivel_n"] else 0) + (1 if c["equipo"] in ctx["pref"] else 0)

    mejor = max(puntaje(c) for c in base)
    return rng.choice([c for c in base if puntaje(c) == mejor])


def _candidatos_fuerza(patron, ctx):
    return [e for e in FUERZA
            if e["patron"] == patron and e["equipo"] in ctx["equipos"] and e["nivel"] <= ctx["nivel_n"]
            and not (ctx["sin_impacto"] and e["impacto"])]


def _candidatos_cardio(ctx, circuito=False, constante=False):
    res = []
    for c in CARDIO:
        if c["equipo"] not in ctx["equipos"] or c["nivel"] > ctx["nivel_n"]:
            continue
        if ctx["sin_impacto"] and c["impacto"]:
            continue
        if circuito and c["equipo"] == "gym":  # las máquinas no sirven para circuitos de 20-40 s
            continue
        if constante and not c["constante"]:
            continue
        res.append(c)
    return res


def _calentamiento(minutos, zonas, rng):
    n = TIEMPOS[minutos][0]
    primero = CALENTAMIENTO[0]
    resto = [w for w in CALENTAMIENTO[1:] if w["zona"] == "general" or w["zona"] in zonas]
    elegidos = [primero] + rng.sample(resto, min(n - 1, len(resto)))
    return [{"nombre": w["nombre"], "como": w["como"], "emoji": w["emoji"], "detalle": "40 segundos"}
            for w in elegidos]


def _estiramientos(cantidad, zonas, nivel_n, rng):
    zonas_est = set()
    for z in zonas:
        zonas_est |= _ZONAS_SESION.get(z, {z})
    pool = [m for m in MOVILIDAD if m["nivel"] <= nivel_n]
    primeros = [m for m in pool if m["zonas"] & zonas_est]
    otros = [m for m in pool if m not in primeros]
    elegidos = rng.sample(primeros, min(cantidad, len(primeros)))
    if len(elegidos) < cantidad:
        elegidos += rng.sample(otros, min(cantidad - len(elegidos), len(otros)))
    return elegidos


def _formato_estiramiento(m, nivel_n, series=1):
    seg = SOSTENER[nivel_n]
    detalle = f"{seg} segundos" + (" por lado" if m["lado"] else "")
    if series > 1:
        detalle = f"{series} × {detalle}"
    return {"nombre": m["nombre"], "como": m["como"], "emoji": m["emoji"], "detalle": detalle}


def _cardio_circuito(minutos, titulo, ctx, usados_semana, rng):
    cands = _candidatos_cardio(ctx, circuito=True)
    cantidad = 3 if minutos < 8 else 4
    movs = []
    for _ in range(cantidad):
        c = _elegir(cands, ctx, usados_semana, {m["id"] for m in movs}, rng)
        if c is None:
            break
        movs.append(c)
    trabajo, descanso = INTERVALOS[ctx["nivel_n"]]
    if ctx["edad_prudente"]:
        trabajo, descanso = INTERVALOS[1]
    ronda = len(movs) * (trabajo + descanso)
    rondas = max(1, round(minutos * 60 / ronda))
    for m in movs:
        usados_semana.add(m["id"])
    return {
        "titulo": titulo, "tipo": "circuito", "minutos": minutos, "trabajo": trabajo,
        "descanso": descanso, "rondas": rondas,
        "movimientos": [{"nombre": m["nombre"], "como": m["como"], "emoji": m["emoji"]} for m in movs],
    }


def _cardio_continuo(minutos, titulo, ctx, usados_semana, rng):
    cands = _candidatos_cardio(ctx, constante=True)
    a = _elegir(cands, ctx, usados_semana, set(), rng)
    usados_semana.add(a["id"])
    return {
        "titulo": titulo, "tipo": "continuo", "minutos": minutos,
        "actividad": {"nombre": a["nombre"], "como": a["como"], "emoji": a["emoji"]},
        "intensidad": INTENSIDAD_CONTINUA[1 if ctx["edad_prudente"] else ctx["nivel_n"]],
    }


def _sesion_fuerza(clave, ctx, usados_semana, rng, cardio_titulo="Final de cardio"):
    nombre, emoji, slots = PLANTILLAS[clave]
    minutos = ctx["minutos"]
    cal_n, enf_n = TIEMPOS[minutos]
    principal = minutos - cal_n - enf_n
    cardio_min = round(principal * ctx["cardio"])
    if ctx["cardio"] > 0 and cardio_min < 5:
        cardio_min = 5 if principal >= 12 else 0
    fuerza_min = principal - cardio_min

    # 1) elegir un ejercicio para cada espacio de la plantilla
    elegidos, usados_ses = [], set()
    for patron in slots:
        e = _elegir(_candidatos_fuerza(patron, ctx), ctx, usados_semana, usados_ses, rng)
        if e is not None:
            elegidos.append(e)
            usados_ses.add(e["id"])

    # 2) quedarse con los que caben en el tiempo (mínimo 3); si no caben, bajar las series
    def recortar(series):
        total, keep = 0.0, []
        for e in elegidos:
            s = max(2, series - 1) if e["patron"] in ACCESORIOS else series
            t = s * (_segundos_serie(e["unidad"], ctx["seg"]) + ctx["descanso"]) / 60
            if len(keep) >= 3 and total + t > fuerza_min + 1:
                break
            keep.append((e, s))
            total += t
        return keep, total

    series = ctx["series"]
    while True:
        keep, total = recortar(series)
        if total <= fuerza_min + 2 or series <= 2:
            break
        series -= 1

    ejercicios = []
    for e, s in keep:
        usados_semana.add(e["id"])
        ejercicios.append({
            "nombre": e["nombre"], "emoji": e["emoji"], "como": e["como"], "series": s,
            "repeticiones": _texto_repeticiones(e["unidad"], ctx["reps"], ctx["seg"]),
            "descanso": ctx["descanso"],
        })

    zonas = {e["zona"] for e, _ in keep}
    cardio = None
    if cardio_min:
        cardio = _cardio_circuito(cardio_min, cardio_titulo, ctx, usados_semana, rng)
    estimado = cal_n + total + cardio_min + enf_n
    return {
        "clave": clave, "nombre": nombre, "emoji": emoji, "minutos": int(5 * round(estimado / 5)),
        "calentamiento": _calentamiento(minutos, zonas, rng),
        "principal": ejercicios, "cardio": cardio,
        "enfriamiento": [_formato_estiramiento(m, ctx["nivel_n"]) for m in _estiramientos(enf_n, zonas, ctx["nivel_n"], rng)],
        "nota": ctx["nota_fuerza"],
    }


def _sesion_cardio(ctx, usados_semana, rng, intervalos):
    minutos = ctx["minutos"]
    cal_n, enf_n = TIEMPOS[minutos]
    principal = minutos - cal_n - enf_n
    if intervalos:
        cardio = _cardio_circuito(principal, "Cardio por intervalos", ctx, usados_semana, rng)
        nombre = "Cardio por intervalos"
    else:
        cardio = _cardio_continuo(principal, "Cardio continuo", ctx, usados_semana, rng)
        nombre = "Cardio continuo"
    return {
        "clave": "CARDIO", "nombre": nombre, "emoji": "🏃", "minutos": minutos,
        "calentamiento": _calentamiento(minutos, {"inferior"}, rng),
        "principal": [], "cardio": cardio,
        "enfriamiento": [_formato_estiramiento(m, ctx["nivel_n"]) for m in _estiramientos(enf_n, {"inferior"}, ctx["nivel_n"], rng)],
        "nota": None,
    }


def _sesion_recuperacion(ctx, usados_semana, rng):
    minutos = ctx["minutos"]
    cal_n, enf_n = TIEMPOS[minutos]
    principal = minutos - cal_n - enf_n
    cardio_min = max(10, round(principal * 0.6))
    cardio = _cardio_continuo(cardio_min, "Cardio ligero", ctx, usados_semana, rng)
    cuantos = enf_n + 1
    return {
        "clave": "RECUP", "nombre": "Cardio ligero y movilidad", "emoji": "🚶", "minutos": minutos,
        "calentamiento": _calentamiento(minutos, {"inferior", "superior"}, rng)[:3],
        "principal": [], "cardio": cardio,
        "enfriamiento": [_formato_estiramiento(m, ctx["nivel_n"])
                         for m in _estiramientos(cuantos, {"inferior", "superior"}, ctx["nivel_n"], rng)],
        "nota": "Día suave: tu objetivo es moverte sin cansarte.",
    }


def _sesion_movilidad(clave, ctx, rng):
    nombre, emoji, zonas = MOV_SESIONES[clave]
    minutos = ctx["minutos"]
    cal_n = TIEMPOS[minutos][0]
    pool = [m for m in MOVILIDAD if m["nivel"] <= ctx["nivel_n"] and m["zonas"] & set(zonas)]
    elegidos = rng.sample(pool, min(MOV_CANTIDAD[minutos], len(pool)))
    series = 2
    seg_medio = _medio(SOSTENER[ctx["nivel_n"]])
    t = sum(series * seg_medio * (2 if m["lado"] else 1) + 10 for m in elegidos) / 60
    estimado = cal_n + t + 2
    lista = [_formato_estiramiento(m, ctx["nivel_n"], series) for m in elegidos]
    lista.append({"nombre": "Respiración profunda", "emoji": "🧘",
                  "como": "Acostado boca arriba, inhala 4 segundos por la nariz y exhala 6 segundos por la boca.",
                  "detalle": "2 minutos"})
    return {
        "clave": clave, "nombre": nombre, "emoji": emoji, "minutos": int(5 * round(estimado / 5)),
        "calentamiento": _calentamiento(minutos, {"inferior", "superior"}, rng)[:3],
        "principal": lista, "cardio": None, "enfriamiento": [],
        "nota": "Sin dolor: busca una tensión suave y respira lento. No rebotes.",
        "es_movilidad": True,
    }


def _elegir_dias_fuerza(dias, m):
    if m >= len(dias):
        return set(dias)
    mejor, mejor_gap = None, -1
    for combo in itertools.combinations(dias, m):
        gaps = [(combo[(i + 1) % m] - combo[i]) % 7 or 7 for i in range(m)]
        if min(gaps) > mejor_gap:
            mejor, mejor_gap = combo, min(gaps)
    return set(mejor)


def _plan_por_dia(resp, nivel_n):

    dias = resp["dias"]
    n = len(dias)
    objetivo = resp["objetivo"]
    if objetivo == "flexibilidad":
        ciclo = ("MOV_INF", "MOV_SUP", "MOV_FULL")
        return {d: ciclo[i % 3] for i, d in enumerate(dias)}
    if objetivo == "resistencia":
        return dict(zip(dias, PLAN_RESISTENCIA[n]))
    m = min(n, MAX_DIAS_FUERZA[nivel_n])
    dias_fuerza = _elegir_dias_fuerza(dias, m)
    tipos = iter(PLAN_FUERZA[m])
    return {d: (next(tipos) if d in dias_fuerza else "RECUP") for d in dias}


# ----------------------------------------------------------------------------------------------
# Generador principal
# ----------------------------------------------------------------------------------------------

def generar_rutina(resp, edad, semilla):
    rng = random.Random(semilla)
    objetivo = resp["objetivo"]
    nivel_pedido = NIVELES[resp["nivel"]]["n"]
    nivel_n = nivel_pedido
    sin_impacto = resp["sin_impacto"]
    cuidado = resp["cuidado"]
    menor = edad < 18
    mayor = edad >= 60
    avisos = []

    if cuidado:
        nivel_n = 1
        sin_impacto = True
        avisos.append(("alerta",
                       "Marcaste que quieres ir con más cuidado. Antes de empezar, habla con tu médico o con un "
                       "profesional del ejercicio. Dejamos la rutina en nivel principiante y sin saltos, pero esto "
                       "no sustituye una valoración."))
    if edad < 15 or mayor:
        nivel_n = min(nivel_n, 2)
    if mayor:
        sin_impacto = True
        avisos.append(("info",
                       "Por tu edad usamos descansos más largos y ejercicios sin saltos. Consulta a tu médico "
                       "antes de subir la intensidad."))
    if menor:
        avisos.append(("info",
                       "Como eres menor de edad, haz esta rutina con la supervisión de un adulto o de tu "
                       "profesor de educación física y no uses cargas máximas."))
    if menor and objetivo == "bajar_peso":
        avisos.append(("info",
                       "A tu edad lo más sano es mantenerte activo y crear buenos hábitos. Esto no es una dieta; "
                       "si te preocupa tu peso, coméntalo con un médico o un nutriólogo."))
    if nivel_n < nivel_pedido and not cuidado:
        avisos.append(("info", f"Ajustamos la dificultad a nivel {NIVELES[_NIVEL_POR_N[nivel_n]]['nombre'].lower()} por tu edad."))

    lugar = LUGARES[resp["lugar"]]
    p = PARAMS.get(objetivo, PARAMS["activo"])
    i = nivel_n - 1
    prudente = cuidado or menor or mayor or edad < 15
    series = p["series"][i]
    descanso = p["descanso"][i] + (15 if (mayor or edad < 15) else 0)
    reps = p["reps"][i]
    if prudente:
        series = min(series, 3)
    if cuidado:
        series = min(series, 2)
    if objetivo == "fuerza" and resp["lugar"] == "casa":
        reps = "6-10"
    cardio = p["cardio"]
    if menor and objetivo == "bajar_peso":
        cardio = min(cardio, 0.2)
    nota = None
    if objetivo == "fuerza" and resp["lugar"] == "casa":
        nota = "Sin pesas: baja en 3 segundos y sube rápido. Si te sobran repeticiones, pasa a una variante más difícil."
    elif objetivo == "bajar_peso":
        nota = "Descansos cortos para mantener el pulso arriba, pero sin perder la técnica."

    ctx = {
        "nivel_n": nivel_n, "equipos": lugar["equipos"], "pref": lugar["pref"],
        "sin_impacto": sin_impacto, "minutos": resp["minutos"], "series": series, "reps": reps,
        "seg": p["seg"][i], "descanso": descanso, "cardio": cardio, "nota_fuerza": nota,
        "edad_prudente": prudente,
    }

    plan = _plan_por_dia(resp, nivel_n)
    usados_semana = set()
    semana, cardios = [], 0
    for d in range(7):
        clave = plan.get(d)
        if clave is None:
            texto = ("Descanso. Si quieres, haz 5 o 10 minutos de estiramientos suaves."
                     if objetivo == "flexibilidad"
                     else "Descanso activo: una caminata ligera o jugar algo que disfrutes también suma.")
            semana.append({"indice": d, "dia": DIAS_SEMANA[d], "sesion": None, "descanso": texto})
            continue
        if clave in PLANTILLAS:
            cardio_titulo = "Final de cardio" if objetivo != "resistencia" else "Circuito de cardio"
            s = _sesion_fuerza(clave, ctx, usados_semana, rng, cardio_titulo)
            if objetivo == "resistencia":
                s["nombre"] = "Circuito de cuerpo completo"
        elif clave == "CARDIO":
            s = _sesion_cardio(ctx, usados_semana, rng, intervalos=(cardios % 2 == 0))
            cardios += 1
        elif clave == "RECUP":
            s = _sesion_recuperacion(ctx, usados_semana, rng)
        else:
            s = _sesion_movilidad(clave, ctx, rng)
        semana.append({"indice": d, "dia": DIAS_SEMANA[d], "sesion": s, "descanso": None})

    # aviso si hay sesiones de cuerpo completo en días seguidos
    for a, b in zip(semana, semana[1:]):
        sa, sb = a["sesion"], b["sesion"]
        if sa and sb and sa["clave"].startswith("FULL") and sb["clave"].startswith("FULL"):
            avisos.append(("info",
                           "Tienes sesiones de cuerpo completo en días seguidos. Si puedes, deja un día de "
                           "descanso entre ellas para recuperarte mejor."))
            break

    return {
        "resumen": {
            "objetivo": OBJETIVOS[objetivo],
            "nivel": NIVELES[_NIVEL_POR_N[nivel_n]]["nombre"],
            "dias": len(resp["dias"]),
            "minutos": resp["minutos"],
            "lugar": lugar,
            "sin_impacto": sin_impacto,
        },
        "semana": semana,
        "avisos": avisos,
        "progresion": PROGRESION[objetivo],
        "consejos": CONSEJOS_OBJETIVO[objetivo] + CONSEJOS_GENERALES,
    }
