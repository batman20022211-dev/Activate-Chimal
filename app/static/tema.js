/* Tema y personalización de colores.
   Se carga de forma síncrona en el <head> para aplicar el tema antes de pintar la página.
   - Este navegador guarda una copia (localStorage) para que no parpadee al cargar.
   - Con sesión iniciada (meta sesion-iniciada = si), la cuenta del usuario es la fuente de verdad:
     si tiene preferencias guardadas se aplican; si no, se suben las del navegador. */
(function () {
    var CLAVE_TEMA = "tema";
    var PREFIJO = "personalizacion-";
    var CLAVE_DUENO = "tema-dueno";
    var CLAVE_PENDIENTE = "tema-pendiente";   // "1" = hay cambios que aún no llegaron a la cuenta
    var RUTA_API = "/preferencias/tema";
    var TEMAS = ["oscuro", "claro"];
    var raiz = document.documentElement;

    var marca = document.querySelector('meta[name="sesion-iniciada"]');
    var conCuenta = !!marca && marca.getAttribute("content") === "si";
    var sincronizado = false;      // true cuando ya se consultó la cuenta
    var modificadoLocal = false;   // true si el usuario cambió algo en esta carga
    var temporizador = null;
    var sinEnviar = false;         // true si hay un cambio que todavía no se mandó a la cuenta
    var version = 0;               // sube con cada cambio; sirve para saber si un envío ya quedó viejo

    // Variables que el usuario puede personalizar (deben ser valores hexadecimales).
    var VARIABLES = [
        "--fondo", "--superficie", "--texto", "--parrafo", "--titulo",
        "--aviso", "--boton", "--acento",
        "--img-base", "--img-luz"
    ];

    function temaActual() {
        try {
            return localStorage.getItem(CLAVE_TEMA) === "claro" ? "claro" : "oscuro";
        } catch (e) {
            return "oscuro";
        }
    }

    function leerPersonalizacion(tema) {
        try {
            return JSON.parse(localStorage.getItem(PREFIJO + tema)) || {};
        } catch (e) {
            return {};
        }
    }

    function guardarPersonalizacion(tema, datos) {
        try {
            localStorage.setItem(PREFIJO + tema, JSON.stringify(datos));
        } catch (e) {
            // Si el almacenamiento no está disponible, el cambio solo dura la sesión actual.
        }
    }

    function estadoLocal() {
        var personalizacion = {};
        TEMAS.forEach(function (t) { personalizacion[t] = leerPersonalizacion(t); });
        return { tema: temaActual(), personalizacion: personalizacion };
    }

    function escribirEstadoLocal(estado) {
        try {
            localStorage.setItem(CLAVE_TEMA, estado.tema === "claro" ? "claro" : "oscuro");
        } catch (e) {}
        TEMAS.forEach(function (t) {
            var bloque = estado.personalizacion && estado.personalizacion[t];
            guardarPersonalizacion(t, bloque || {});
        });
    }

    // Quita las personalizaciones previas y aplica las del tema activo.
    function aplicar() {
        var tema = temaActual();
        raiz.setAttribute("data-tema", tema);
        VARIABLES.forEach(function (v) { raiz.style.removeProperty(v); });
        var datos = leerPersonalizacion(tema);
        // Solo se aplican variables que siguen siendo personalizables (ignora valores viejos).
        Object.keys(datos).forEach(function (v) {
            if (VARIABLES.indexOf(v) !== -1) raiz.style.setProperty(v, datos[v]);
        });
    }

    function hayPendiente() {
        try { return localStorage.getItem(CLAVE_PENDIENTE) === "1"; } catch (e) { return false; }
    }

    function marcarPendiente(si) {
        try {
            if (si) localStorage.setItem(CLAVE_PENDIENTE, "1");
            else localStorage.removeItem(CLAVE_PENDIENTE);
        } catch (e) {}
    }

    // "rapido" = la página se está cerrando: se envía igual aunque aún no se haya consultado
    // la cuenta, y con keepalive para que el navegador termine el envío tras salir de la página.
    function guardarEnCuenta(rapido) {
        if (!conCuenta) return;
        if (!sincronizado && !rapido) return;
        var enviada = version;
        sinEnviar = false;
        fetch(RUTA_API, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(estadoLocal()),
            keepalive: !!rapido
        }).then(function (r) {
            // Solo se limpia la marca si no hubo cambios nuevos mientras se enviaba.
            if (r.ok && enviada === version) marcarPendiente(false);
        }).catch(function () {
            // El envío falló: la marca sigue puesta y la siguiente página lo reintenta.
            if (enviada === version) sinEnviar = true;
        });
    }

    function programarGuardado() {
        modificadoLocal = true;
        if (!conCuenta) return;
        marcarPendiente(true);
        version += 1;
        sinEnviar = true;
        clearTimeout(temporizador);
        temporizador = setTimeout(function () {
            temporizador = null;
            guardarEnCuenta(false);
        }, 400);
    }

    // Al salir de la página (o enviarla a segundo plano) no se espera al temporizador.
    function vaciar() {
        if (!sinEnviar) return;
        clearTimeout(temporizador);
        temporizador = null;
        guardarEnCuenta(true);
    }

    function sincronizarCuenta() {
        if (!conCuenta) return;
        fetch(RUTA_API).then(function (r) {
            return r.ok ? r.json() : null;
        }).then(function (datos) {
            if (!datos) return;
            var duenoLocal = localStorage.getItem(CLAVE_DUENO);
            var localesDeOtro = duenoLocal !== null && duenoLocal !== String(datos.usuario);
            sincronizado = true;
            try { localStorage.setItem(CLAVE_DUENO, String(datos.usuario)); } catch (e) {}

            // Un cambio hecho en la página anterior que no alcanzó a llegar a la cuenta gana sobre
            // lo guardado en el servidor, salvo que el navegador guarde datos de otra cuenta.
            var localManda = modificadoLocal || (hayPendiente() && !localesDeOtro);

            if (!localManda && datos.guardado) {
                // La cuenta manda: se aplican sus preferencias.
                marcarPendiente(false);
                escribirEstadoLocal(datos);
                aplicar();
                window.dispatchEvent(new Event("tema-sincronizado"));
            } else if (!localManda && localesDeOtro) {
                // El navegador tenía preferencias de otra cuenta: no se heredan.
                marcarPendiente(false);
                escribirEstadoLocal({ tema: "oscuro", personalizacion: {} });
                aplicar();
                window.dispatchEvent(new Event("tema-sincronizado"));
            } else {
                // Sin preferencias en la cuenta (o cambios sin subir): se suben las del navegador.
                guardarEnCuenta(false);
            }
        }).catch(function () {});
    }

    window.Tema = {
        variables: VARIABLES,
        actual: temaActual,
        cambiar: function (tema) {
            try { localStorage.setItem(CLAVE_TEMA, tema === "claro" ? "claro" : "oscuro"); } catch (e) {}
            aplicar();
            programarGuardado();
        },
        ajustar: function (variable, valor) {
            var tema = temaActual();
            var datos = leerPersonalizacion(tema);
            datos[variable] = valor;
            guardarPersonalizacion(tema, datos);
            raiz.style.setProperty(variable, valor);
            programarGuardado();
        },
        restablecer: function () {
            guardarPersonalizacion(temaActual(), {});
            aplicar();
            programarGuardado();
        }
    };

    window.addEventListener("pagehide", vaciar);
    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "hidden") vaciar();
    });

    aplicar();
    sincronizarCuenta();
})();
