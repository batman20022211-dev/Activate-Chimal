
function validarContraseña() {
    let contraseña = document.getElementById("password").value;
    let confirmar = document.getElementById("confirmar").value;
    if (contraseña !== confirmar) {
    gatoAleatorio();
    mostrarMensaje(
        null,
        "¡Ups!",
        "Las contraseñas no coinciden. Inténtalo de nuevo."
    );
    return false;
}
}
function mostrarMensaje(icono, titulo, texto) {
    if (icono !== null) {
    document.getElementById("icono").src = icono;}
    document.getElementById("titulo").textContent = titulo;
    document.getElementById("texto").textContent = texto;
    document.getElementById("mensaje").style.display = "flex";
}
function cerrarMensaje() {
    document.getElementById("mensaje").style.display = "none";
}

let gatos = [
    "/static/i/6.png",
    "/static/i/7.png",
    "/static/i/8.png",
    "/static/i/9.png",
    "/static/i/10.png"
];
function gatoAleatorio() {
    let numero = Math.floor(Math.random() * gatos.length);

    document.getElementById("icono").src = gatos[numero];
}

const edad = document.getElementById("edad");
if (edad) {
    edad.addEventListener("invalid", function () {
        if (edad.validity.rangeOverflow || edad.validity.rangeUnderflow || edad.validity.stepMismatch || edad.validity.badInput) {
            edad.setCustomValidity("Ingrese una edad válida");
        } else {
            edad.setCustomValidity("");
        }
    });
    edad.addEventListener("input", function () {
        edad.setCustomValidity("");
    });
}

const correo = document.getElementById("correo");
if (correo) {
    correo.addEventListener("invalid", function () {
        if (correo.validity.valueMissing) {
            correo.setCustomValidity("Ingrese su correo electrónico");
        } else if (correo.validity.typeMismatch) {
            correo.setCustomValidity("Ingrese un correo electrónico válido");
        } else {
            correo.setCustomValidity("");
        }
    });
    correo.addEventListener("input", function () {
        correo.setCustomValidity("");
    });
}

function abrirTarjeta(evento) {
    const galeria = document.getElementById("galeria");
    const esTactil = !window.matchMedia("(hover: hover)").matches;
    if (esTactil && !galeria.classList.contains("abierta")) {
        evento.preventDefault();
        galeria.classList.add("abierta");
    }
}
function toggleMenu() {
        const menu = document.getElementById("menu");
        const boton = document.getElementById("btnMenu");
        const abierto = menu.classList.toggle("abierto");
        boton.classList.toggle("activo", abierto);
        boton.setAttribute("aria-expanded", abierto);
    }
function saltarIntro() {
    const intro = document.getElementById("intro");
    if (!intro || intro.classList.contains("salir")) return;
    intro.classList.add("salir");
    setTimeout(() => intro.remove(), 500);
}

(function () {
    const mosaico = document.getElementById("mosaico");
    if (!mosaico) return;

    const SRC = mosaico.dataset.src;
    const COLS = 15, ROWS = 15;
    const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    mosaico.style.gridTemplateColumns = "repeat(" + COLS + ", 1fr)";
    mosaico.style.gridTemplateRows = "repeat(" + ROWS + ", 1fr)";

    const cx = (COLS - 1) / 2, cy = (ROWS - 1) / 2;
    const maxDist = Math.sqrt(cx * cx + cy * cy);

    for (let r = 0; r < ROWS; r++) {
        for (let c = 0; c < COLS; c++) {
            const t = document.createElement("div");
            t.className = "tesela";
            t.style.backgroundImage = 'url("' + SRC + '")';
            t.style.backgroundSize = (COLS * 100) + "% " + (ROWS * 100) + "%";
            t.style.backgroundPosition = (c / (COLS - 1) * 100) + "% " + (r / (ROWS - 1) * 100) + "%";
            mosaico.appendChild(t);

            if (!reducir) {
                const dist = Math.sqrt((c - cx) * (c - cx) + (r - cy) * (r - cy));
                const delay = (dist / maxDist) * 900 + Math.random() * 300;
                const dx = (Math.random() - 0.5) * 360;
                const dy = (Math.random() - 0.5) * 360;
                const giro = (Math.random() - 0.5) * 200;
                t.animate([
                    { transform: "translate(" + dx + "px, " + dy + "px) rotate(" + giro + "deg) scale(0.3)", opacity: 0 },
                    { transform: "none", opacity: 1 }
                ], { duration: 900, delay: delay, easing: "cubic-bezier(.2,.8,.2,1)", fill: "backwards" });
            }
        }
    }

    setTimeout(saltarIntro, reducir ? 1200 : 2400);
})();

(function () {
    const sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)");

    document.querySelectorAll(".salir-anim").forEach((btn) => {
        btn.addEventListener("click", (e) => {
            if (sinMovimiento.matches) return;

            e.preventDefault();
            if (btn.classList.contains("clicked")) return; // evita doble clic

            const destino = btn.getAttribute("href");
            btn.classList.add("clicked");
            setTimeout(() => btn.classList.add("anim1"), 300);
            setTimeout(() => btn.classList.add("anim2"), 900);
            setTimeout(() => {
                btn.classList.add("logged-out");
                btn.querySelector(".salir-texto").textContent = "Sesión cerrada";
            }, 2500);
            setTimeout(() => { window.location.href = destino; }, 3000);
        });
    });
})();