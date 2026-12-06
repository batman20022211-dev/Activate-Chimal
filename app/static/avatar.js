/* Avatar dibujado con SVG (sin imágenes).
   Lo usan el editor (/avatar), el perfil y la clasificación, así que todos
   dibujan exactamente lo mismo a partir de una configuración:

     { genero, pelo, superior, inferior, calzado,
       colores: { piel, pelo, superior, inferior, calzado } }

   - Avatar.svg(config, { vista })  devuelve el SVG como texto.
   - Avatar.pintarTodos()           dibuja los elementos con data-avatar='{...}'.
   - Avatar.CATALOGO / PALETAS      lo que ofrece el editor.

   IMPORTANTE: los nombres de estilo de CATALOGO deben coincidir con
   AVATAR_ESTILOS en app.py (el servidor sólo guarda estilos de esa lista).

   Sin ids en el SVG: así puede haber muchos avatares en la misma página
   sin que se mezclen. El lado derecho del cuerpo es el espejo del izquierdo. */
(function (global) {
    "use strict";

    var CATALOGO = {
        genero: { titulo: "Cuerpo", vista: "completo",
            estilos: { masculino: "Masculino", femenino: "Femenino" } },
        piel: { titulo: "Piel", paleta: "piel" },
        pelo: { titulo: "Pelo", vista: "cabeza", paleta: "pelo",
            estilos: { corto: "Corto", puntas: "Puntas", rizado: "Rizado", largo: "Largo",
                       melena: "Melena", coleta: "Coleta", chongo: "Chongo", rapado: "Rapado" } },
        superior: { titulo: "Ropa superior", vista: "torso", paleta: "ropa",
            estilos: { playera: "Playera", manga_larga: "Manga larga", tirantes: "Tirantes",
                       sudadera: "Sudadera", polo: "Polo", jersey: "Jersey" } },
        inferior: { titulo: "Ropa inferior", vista: "piernas", paleta: "ropa",
            estilos: { pantalon: "Pantalón", short: "Short", falda: "Falda",
                       pants: "Pants", leggings: "Leggings" } },
        calzado: { titulo: "Calzado", vista: "pies", paleta: "ropa",
            estilos: { tenis: "Tenis", botas: "Botas", zapatos: "Zapatos", sandalias: "Sandalias" } }
    };
    var ORDEN = ["genero", "piel", "pelo", "superior", "inferior", "calzado"];

    var PALETAS = {
        piel: ["#FBE3CC", "#F1C9A5", "#D9A07A", "#B9784F", "#8A5233", "#5A3520"],
        pelo: ["#1E1A17", "#4A2F1B", "#7A4A25", "#B5773A", "#E3C27A", "#D8D8D8", "#B83B5E", "#2F6FD6", "#2A9D8F"],
        ropa: ["#E63946", "#F4A261", "#FFD166", "#8AC926", "#2A9D8F", "#3A86FF", "#1D3557",
               "#7B5EA7", "#FF70A6", "#6C757D", "#FFFFFF", "#111111"]
    };

    var PREDETERMINADO = {
        genero: "masculino", pelo: "corto", superior: "playera", inferior: "pantalon", calzado: "tenis",
        colores: { piel: "#f1c9a5", pelo: "#5b3a22", superior: "#2a9d8f", inferior: "#1d3557", calzado: "#111111" }
    };

    // Recuadro (viewBox) de cada vista. El avatar completo mide 200 x 300.
    var VISTAS = {
        completo: "0 0 200 300",
        busto: "40 10 120 120",
        cabeza: "40 4 120 120",
        torso: "34 84 132 132",
        piernas: "34 154 132 132",
        pies: "56 238 48 48"
    };

    /* ---------- Validación ---------- */

    function esHex(v) { return typeof v === "string" && /^#[0-9a-fA-F]{6}$/.test(v); }

    // Devuelve siempre una configuración completa y válida (lo desconocido se reemplaza).
    function normalizar(entrada) {
        entrada = entrada && typeof entrada === "object" ? entrada : {};
        var cfg = { colores: {} };
        ["genero", "pelo", "superior", "inferior", "calzado"].forEach(function (k) {
            var v = entrada[k];
            var ok = typeof v === "string" && Object.prototype.hasOwnProperty.call(CATALOGO[k].estilos, v);
            cfg[k] = ok ? v : PREDETERMINADO[k];
        });
        var col = entrada.colores && typeof entrada.colores === "object" ? entrada.colores : {};
        ["piel", "pelo", "superior", "inferior", "calzado"].forEach(function (k) {
            cfg.colores[k] = esHex(col[k]) ? col[k].toLowerCase() : PREDETERMINADO.colores[k];
        });
        return cfg;
    }

    /* ---------- Color ---------- */

    function rgb(hex) { var n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    function aHex(r, g, b) {
        return "#" + [r, g, b].map(function (v) {
            v = Math.max(0, Math.min(255, Math.round(v)));
            return (v < 16 ? "0" : "") + v.toString(16);
        }).join("");
    }
    function mezclar(hex, otro, t) {
        var a = rgb(hex), b = rgb(otro);
        return aHex(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t);
    }
    function osc(hex, t) { return mezclar(hex, "#000000", t); }
    function acl(hex, t) { return mezclar(hex, "#ffffff", t); }
    function brillo(hex) { var c = rgb(hex); return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255; }
    // Color que contrasta con la prenda (rayas, vivos, cordones).
    function contraste(hex) { return brillo(hex) > 0.62 ? osc(hex, 0.45) : acl(hex, 0.82); }

    /* ---------- Geometría ---------- */

    function n(x) { return String(Math.round(x * 10) / 10); }
    function poli(pts) { return "M" + pts.map(function (p) { return n(p[0]) + " " + n(p[1]); }).join("L") + "Z"; }
    function espejo(frag) { return frag + '<g transform="matrix(-1 0 0 1 200 0)">' + frag + "</g>"; }
    function path(d, relleno, extra) { return '<path d="' + d + '" fill="' + relleno + '"' + (extra || "") + "/>"; }
    function trazo(d, color, grosor, extra) {
        return '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="' + grosor +
            '" stroke-linecap="round" stroke-linejoin="round"' + (extra || "") + "/>";
    }

    // Curva de Bézier cuadrática y su tangente (eje de brazos y piernas).
    function bez(m, t) {
        var u = 1 - t, a = m.p[0], c = m.p[1], b = m.p[2];
        return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]];
    }
    function tang(m, t) {
        var a = m.p[0], c = m.p[1], b = m.p[2];
        return [2 * (1 - t) * (c[0] - a[0]) + 2 * t * (b[0] - c[0]), 2 * (1 - t) * (c[1] - a[1]) + 2 * t * (b[1] - c[1])];
    }
    function grosor(m, t) {
        var w = m.w;
        return w[0] * (1 - t) * (1 - 2 * t) + w[1] * 4 * t * (1 - t) + w[2] * t * (2 * t - 1);
    }
    // Pieza alargada que se adelgaza: del punto "desde" al "hasta" (0 a 1) del miembro.
    function miembro(m, desde, hasta, extra) {
        var izq = [], der = [], N = 20, i, t, p, g, l, nx, ny, w;
        for (i = 0; i <= N; i++) {
            t = desde + (hasta - desde) * i / N;
            p = bez(m, t); g = tang(m, t); l = Math.sqrt(g[0] * g[0] + g[1] * g[1]);
            nx = -g[1] / l; ny = g[0] / l;
            w = (grosor(m, t) + (extra || 0)) / 2;
            izq.push([p[0] + nx * w, p[1] + ny * w]);
            der.push([p[0] - nx * w, p[1] - ny * w]);
        }
        return poli(izq.concat(der.reverse()));
    }
    function redondoEn(m, t, extra) {
        var p = bez(m, t);
        return '<circle cx="' + n(p[0]) + '" cy="' + n(p[1]) + '" r="' + n((grosor(m, t) + (extra || 0)) / 2) + '"';
    }

    /* ---------- Cuerpos (lado izquierdo; el derecho es el espejo) ---------- */

    var CUERPOS = {
        masculino: {
            cuello: 8.5,
            lado: [[98, 61], [110, 60.5], [122, 65], [150, 70], [168, 69], [182, 66]],
            brazo: { p: [[61, 104], [53, 139], [50, 176]], w: [18, 15, 11.5] },
            mano: { cx: 50, cy: 184, rx: 6.4, ry: 8.6 },
            pierna: { p: [[83, 176], [83, 222], [80, 262]], w: [33, 26, 20] },
            cabeza: "M78 46C78 28 88 22 100 22C112 22 122 28 122 46C122 60 118 72 110 76Q100 80 90 76C82 72 78 60 78 46Z",
            faldaX: 53
        },
        femenino: {
            cuello: 7,
            lado: [[98, 70], [110, 69.5], [122, 72.5], [138, 77.5], [152, 74], [168, 67.5], [182, 64]],
            brazo: { p: [[70, 104], [64, 138], [62, 172]], w: [14, 11.5, 9]},
            mano: { cx: 62, cy: 179, rx: 5.2, ry: 7.4 },
            pierna: { p: [[83.5, 176], [84.5, 222], [83, 262]], w: [32, 23, 16] },
            cabeza: "M79 46C79 28 89 22 100 22C111 22 121 28 121 46C121 61 115 73 108 77Q100 80 92 77C85 73 79 61 79 46Z",
            faldaX: 50
        }
    };

    // x del borde del torso a la altura y (suavizado entre los puntos de control)
    function ladoX(c, y) {
        var L = c.lado, i, a, b, t;
        if (y <= L[0][0]) return L[0][1];
        for (i = 1; i < L.length; i++) {
            if (y <= L[i][0]) {
                a = L[i - 1]; b = L[i];
                t = (y - a[0]) / (b[0] - a[0]); t = t * t * (3 - 2 * t);
                return a[1] + (b[1] - a[1]) * t;
            }
        }
        return L[L.length - 1][1];
    }
    function bordes(c, yIni, yFin, h) {
        var pts = [], y;
        for (y = yIni; y < yFin; y += 4) pts.push([ladoX(c, y) - h, y]);
        pts.push([ladoX(c, yFin) - h, yFin]);
        return pts;
    }
    function lineas(pts) { return pts.map(function (p) { return "L" + n(p[0]) + " " + n(p[1]); }).join(""); }

    // Mitad izquierda del torso. profundidad: hasta dónde baja el escote en el centro.
    // tipo "v" hace el escote en V. h: cuánto sobresale (ropa holgada).
    function torsoMitad(c, yb, h, profundidad, tipo) {
        var xn = 100 - c.cuello - 1, xs = ladoX(c, 98) - h, cab;
        if (tipo === "v") cab = "M101 " + n(profundidad) + "L" + n(xn) + " 90";
        else cab = "M101 " + n(profundidad) + "Q" + n(xn + 3) + " " + n(profundidad) + " " + n(xn) + " 90";
        return cab + "Q" + n(xn - 12) + " 89 " + n(xs) + " 99" + lineas(bordes(c, 104, yb, h)) + "L101 " + n(yb) + "Z";
    }
    // Franja horizontal del torso (dobladillos, cinturillas)
    function bandaMitad(c, y0, y1, h) {
        return "M101 " + n(y0) + lineas(bordes(c, y0, y1, h)) + "L101 " + n(y1) + "Z";
    }
    // Cadera y parte alta de las piernas (relleno para pantalones y piel)
    function caderaMitad(c, y0, h) {
        var pt = bez(c.pierna, 0.3), g = grosor(c.pierna, 0.3);
        var ex = pt[0] - g / 2; // borde externo de la pierna, para enlazar la cadera con ella
        var xc = ladoX(c, 178) - h;
        // la cadera baja y se junta con la pierna con una curva (sin esquina)
        return "M101 " + n(y0) + lineas(bordes(c, y0, 178, h)) + "Q" + n(xc) + " " + n(pt[1] - 8) + " " + n(ex - h * 0.5) + " " + n(pt[1]) +
            "L101 " + n(pt[1] + 4) + "Z";
    }

    /* ---------- Piezas del cuerpo ---------- */

    function brazosPiel(c, piel) {
        var m = c.brazo, k = c.mano, sombra = osc(piel, 0.12);
        var frag = path(miembro(m, 0, 1, 0), piel) + redondoEn(m, 0, 0) + ' fill="' + piel + '"/>' +
            '<ellipse cx="' + k.cx + '" cy="' + k.cy + '" rx="' + k.rx + '" ry="' + k.ry + '" fill="' + piel + '" transform="rotate(-4 ' + k.cx + " " + k.cy + ')"/>' +
            trazo("M" + n(k.cx - 1) + " " + n(k.cy + 2) + "L" + n(k.cx - 1.4) + " " + n(k.cy + 7), sombra, 1, ' opacity=".7"');
        return espejo(frag);
    }
    function piernasPiel(c, piel) {
        var m = c.pierna;
        var frag = path(miembro(m, 0, 1, 0), piel) + redondoEn(m, 0, 0) + ' fill="' + piel + '"/>';
        return espejo(frag) + path(caderaMitad(c, 170, 0), piel) +
            '<g transform="matrix(-1 0 0 1 200 0)">' + path(caderaMitad(c, 170, 0), piel) + "</g>";
    }
    function torsoPiel(c, piel) {
        var p = torsoMitad(c, 182, 0, 90, "plano");
        return espejo(path(p, piel));
    }
    function cuello(c, piel) {
        var a = 100 - c.cuello, b = 100 + c.cuello;
        return path("M" + a + " 66L" + a + " 90Q100 101 " + b + " 90L" + b + " 66Z", piel) +
            path("M" + a + " 68L" + b + " 68L" + b + " 80Q100 88 " + a + " 80Z", osc(piel, 0.2), ' opacity=".55"');
    }
    function cabezaYCara(cfg, c) {
        var col = cfg.colores, piel = col.piel, fem = cfg.genero === "femenino";
        var ceja = osc(col.pelo, 0.3), tinta = "#2b1f1a";
        var s = path(c.cabeza, piel);
        // orejas
        s += espejo('<ellipse cx="78" cy="52" rx="4.3" ry="6" fill="' + piel + '"/>' +
                    '<ellipse cx="78.6" cy="52.5" rx="2" ry="3.6" fill="' + osc(piel, 0.14) + '"/>');
        // mejillas
        s += espejo('<ellipse cx="86.5" cy="61.5" rx="5" ry="3.4" fill="#ff6b6b" opacity="' + (fem ? ".24" : ".14") + '"/>');
        // ojos
        s += espejo('<ellipse cx="91" cy="51" rx="4.5" ry="3.7" fill="#ffffff"/>' +
                    '<circle cx="91.6" cy="51.2" r="2.7" fill="' + tinta + '"/>' +
                    '<circle cx="92.5" cy="50.2" r="0.95" fill="#ffffff"/>' +
                    trazo("M86.6 48.6Q91 46 95.6 48.4", osc(piel, 0.35), 1.1, ' opacity=".8"'));
        if (fem) {
            s += espejo(trazo("M86.4 49.8Q85.6 48 84 47.6", tinta, 1.5));
            s += espejo(trazo("M85.5 43.4Q91 39.4 96.5 42.4", ceja, 1.9));
        } else {
            s += espejo(trazo("M85 43Q91 40 97 42.2", ceja, 2.8));
        }
        // nariz y boca
        s += trazo("M100 53.5L98.6 59.6Q100 61.2 101.6 59.8", osc(piel, 0.3), 1.5, ' opacity=".85"');
        if (fem) {
            s += path("M93.6 67Q96.8 65.4 100 66.8Q103.2 65.4 106.4 67Q100 73.4 93.6 67Z", "#c85a6a") +
                 trazo("M93.8 67Q100 68.6 106.2 67", "#9c3d4c", 0.9);
        } else {
            s += trazo("M94 67Q100 72.2 106 67", osc(piel, 0.55), 2.1);
        }
        return s;
    }

    /* ---------- Pelo ---------- */

    function brilloPelo(color, d) { return trazo(d, acl(color, 0.28), 2.4, ' opacity=".7"'); }

    function peloAtras(cfg) {
        var p = cfg.colores.pelo, sombra = osc(p, 0.18), tipo = cfg.pelo;
        if (tipo === "largo") {
            return path("M72 42C62 70 62 112 66 142Q100 152 134 142C138 112 138 70 128 42Z", p) +
                   path("M72 100C68 118 68 132 68 142Q100 150 132 142C132 132 132 118 128 100Q100 112 72 100Z", sombra, ' opacity=".5"');
        }
        if (tipo === "melena") {
            return path("M72 40C65 60 64 80 70 94Q81 99 90 91L110 91Q119 99 130 94C136 80 135 60 128 40Z", p);
        }
        if (tipo === "coleta") {
            return path("M117 24C137 18 148 44 142 72C139 88 132 100 127 112C124 98 130 84 128 70C126 54 121 42 113 32Z", p) +
                   path("M141 70C139 88 132 100 127 112C125 104 126 98 127 92C133 86 138 78 141 70Z", sombra, ' opacity=".55"');
        }
        if (tipo === "chongo") {
            return '<circle cx="100" cy="13" r="12.5" fill="' + p + '"/>' +
                   '<circle cx="96" cy="9" r="4.5" fill="' + acl(p, 0.22) + '" opacity=".55"/>';
        }
        if (tipo === "rizado") {
            var rulos = [[76, 36, 12], [86, 22, 13], [100, 17, 14.5], [114, 22, 13], [124, 36, 12], [73, 52, 9.5], [127, 52, 9.5], [78, 26, 9], [122, 26, 9]];
            return rulos.map(function (r) { return '<circle cx="' + r[0] + '" cy="' + r[1] + '" r="' + r[2] + '" fill="' + p + '"/>'; }).join("");
        }
        return "";
    }

    function peloFrente(cfg) {
        var col = cfg.colores, p = col.pelo, tipo = cfg.pelo, sombra = osc(p, 0.2), s = "";
        if (tipo === "corto") {
            s += path("M76 51C72 26 86 14 101 14C118 14 129 27 124 51C122 44 120 38 115 33C106 38 93 37 84 31C80 37 78 44 76 51Z", p);
            s += brilloPelo(p, "M88 22Q100 16 113 22");
            s += path("M84 31C93 37 106 38 115 33", "none", ' stroke="' + sombra + '" stroke-width="1.2" opacity=".5"');
        } else if (tipo === "puntas") {
            s += path("M76 51C72 38 74 30 78 25L77 12L87 21L92 6L100 19L108 5L113 20L123 10L122 25C126 31 127 41 124 51C122 44 120 39 116 36C106 40 94 40 84 36C80 40 78 45 76 51Z", p);
            s += brilloPelo(p, "M90 17L93 11M108 16L110 10");
        } else if (tipo === "rizado") {
            var f = [[83, 33, 8.5], [93, 29, 8.5], [104, 28, 8.5], [114, 31, 8.5], [121, 38, 6.5], [79, 40, 6.5]];
            s += f.map(function (r) { return '<circle cx="' + r[0] + '" cy="' + r[1] + '" r="' + r[2] + '" fill="' + p + '"/>'; }).join("");
            s += '<circle cx="90" cy="26" r="2.4" fill="' + acl(p, 0.3) + '" opacity=".6"/><circle cx="108" cy="25" r="2.2" fill="' + acl(p, 0.3) + '" opacity=".6"/>';
        } else if (tipo === "largo") {
            s += path("M75 50C70 24 86 13 101 13C118 13 130 25 125 50C124 44 122 38 118 33C112 32 104 26 100 20C98 28 90 33 83 34C79 38 77 44 75 50Z", p);
            s += path("M76 46C67 70 63 104 68 134Q79 144 91 132C87 104 88 76 88 54Z", p);
            s += path("M124 46C133 70 137 104 132 134Q121 144 109 132C113 104 112 76 112 54Z", p);
            s += trazo("M77 74C73 92 73 110 75 124M123 74C127 92 127 110 125 124", acl(p, 0.3), 2, ' opacity=".35"');
        } else if (tipo === "melena") {
            s += path("M75 50C70 24 86 13 101 13C118 13 130 25 125 50L127 86Q120 92 113 88C114 76 116 62 114 46C108 42 98 36 92 28C88 36 82 44 86 56C87 68 87 78 87 88Q80 92 73 86Z", p);
            s += path("M86 28C94 40 106 43 116 38C118 42 118 46 118 50C108 48 94 42 86 28Z", p);
            s += brilloPelo(p, "M90 22Q100 17 112 21");
        } else if (tipo === "coleta") {
            s += path("M76 51C72 26 86 14 101 14C118 14 129 27 124 51C122 44 120 37 115 32C106 34 94 34 85 30C80 36 78 44 76 51Z", p);
            s += brilloPelo(p, "M88 22Q100 16 113 22");
            s += '<ellipse cx="121" cy="32" rx="3.6" ry="5" fill="' + col.superior + '" transform="rotate(-25 121 32)"/>';
        } else if (tipo === "chongo") {
            s += path("M76 51C72 26 86 14 101 14C118 14 129 27 124 51C122 44 120 38 115 33C106 37 93 37 85 33C80 38 78 44 76 51Z", p);
            s += brilloPelo(p, "M88 22Q100 16 113 22");
            s += '<rect x="93" y="19" width="14" height="4" rx="2" fill="' + col.superior + '"/>';
        } else if (tipo === "rapado") {
            s += path("M77 48C75 30 87 21 100 21C113 21 125 30 123 48C121 40 116 34 100 33C84 34 79 40 77 48Z", p, ' opacity=".9"');
        }
        return s;
    }

    /* ---------- Ropa superior ---------- */

    function mangas(c, color, hasta, extra) {
        var m = c.brazo;
        return espejo(path(miembro(m, 0, hasta, extra), color) + redondoEn(m, 0, extra) + ' fill="' + color + '"/>');
    }
    function puño(c, color, desde, hasta, extra) {
        return espejo(path(miembro(c.brazo, desde, hasta, extra), osc(color, 0.16)));
    }

    function superior(cfg, c) {
        var col = cfg.colores.superior, tipo = cfg.superior, s = "", sombra = osc(col, 0.16), vivo = contraste(col);
        var xn = 100 - c.cuello - 1;
        if (tipo === "tirantes") {
            var a = 100 - c.cuello - 1, ext = ladoX(c, 98) + 11;
            var mitad = "M101 112Q" + n(a - 2) + " 112 " + n(a - 2) + " 91L" + n(a - 12) + " 90Q" + n(ext - 2) + " 106 " + n(ladoX(c, 124)) + " 124" +
                lineas(bordes(c, 128, 160, 0)) + "L101 160Z";
            s += espejo(path(mitad, col));
            s += espejo(path(bandaMitad(c, 155, 160, 0), sombra));
            s += espejo(trazo("M" + n(a - 2) + " 96Q" + n(a - 2) + " 111 101 112", sombra, 1.4, ' opacity=".6"'));
            return s;
        }
        var yb = 164, h = 1.2, prof = 98, esc = "r";
        if (tipo === "sudadera") { yb = 172; h = 4; prof = 95; }
        if (tipo === "jersey") { prof = 110; esc = "v"; yb = 166; }
        if (tipo === "polo") { prof = 96; }

        if (tipo === "sudadera") {
            s += espejo(trazo("M84 96Q80 80 90 76", osc(col, 0.3), 9));
        }
        // mangas (debajo del cuerpo de la prenda no hace falta: van antes para que el torso las tape en el hombro)
        var largo = (tipo === "manga_larga" || tipo === "sudadera") ? 0.97 : 0.36;
        var holg = tipo === "sudadera" ? 7 : 4;
        s += mangas(c, col, largo, holg);
        s += espejo(path(torsoMitad(c, yb, h, prof, esc), col));
        // sombras de costado y dobladillo
        s += espejo(path(bandaMitad(c, yb - 5, yb, h), sombra));
        s += espejo(trazo("M" + n(ladoX(c, 122) - h + 2.5) + " 118Q" + n(ladoX(c, 140) - h + 5) + " 138 " + n(ladoX(c, 156) - h + 2.5) + " " + (yb - 6), sombra, 3, ' opacity=".35"'));

        if (tipo === "playera") {
            s += espejo(trazo("M" + n(xn) + " 90Q" + n(xn + 3) + " 98 101 98", sombra, 2.2));
            s += espejo(path(miembro(c.brazo, 0.30, 0.36, holg), sombra, ' opacity=".9"'));
        } else if (tipo === "manga_larga") {
            s += espejo(trazo("M" + n(xn) + " 90Q" + n(xn + 3) + " 98 101 98", sombra, 2.2));
            s += puño(c, col, 0.9, 0.97, holg);
        } else if (tipo === "sudadera") {
            s += puño(c, col, 0.88, 0.97, holg);
            s += espejo(trazo("M" + n(xn + 1) + " 94Q" + n(xn + 3) + " 100 100 99", sombra, 2));
            // bolsillo canguro y cordones
            s += path("M76 146Q100 140 124 146L129 168Q100 174 71 168Z", osc(col, 0.1), ' opacity=".55"');
            s += trazo("M76 147L72 167M124 147L128 167", sombra, 1.3);
            s += espejo(trazo("M96 99L95 118", acl(col, 0.8), 1.5));
            s += espejo('<circle cx="95" cy="119.5" r="1.4" fill="' + acl(col, 0.8) + '"/>');
        } else if (tipo === "polo") {
            s += espejo(path("M" + n(xn - 2) + " 88L100 91L99 105L92 98Z", acl(col, 0.14)) +
                        trazo("M" + n(xn - 2) + " 88L92 98L99 105", sombra, 1.1));
            s += trazo("M100 100L100 126", sombra, 1.2);
            s += '<circle cx="100" cy="108" r="1.3" fill="' + sombra + '"/><circle cx="100" cy="117" r="1.3" fill="' + sombra + '"/>';
            s += espejo(path(miembro(c.brazo, 0.30, 0.36, holg), sombra));
        } else if (tipo === "jersey") {
            s += espejo(trazo("M" + n(xn) + " 90L101 109", vivo, 3.2));
            s += espejo(path(miembro(c.brazo, 0.29, 0.36, holg), vivo));
            var franja = bordes(c, 124, yb - 7, h).map(function (q) { return [q[0] + 5, q[1]]; });
            s += espejo(trazo("M" + n(franja[0][0]) + " " + n(franja[0][1]) + lineas(franja.slice(1)), vivo, 2.4));
        }
        return s;
    }

    /* ---------- Ropa inferior ---------- */

    function pantalonBase(c, color, extra, hasta) {
        var m = c.pierna;
        var frag = path(miembro(m, 0, hasta, extra), color) + redondoEn(m, 0, extra) + ' fill="' + color + '"/>';
        return espejo(frag) + espejo(path(caderaMitad(c, 152, 1.2), color));
    }

    function inferior(cfg, c) {
        var col = cfg.colores.inferior, tipo = cfg.inferior, sombra = osc(col, 0.18), s = "", vivo = contraste(col);
        var m = c.pierna;
        if (tipo === "falda") {
            var fx = c.faldaX, bx = ladoX(c, 156) - 1.2;
            var mitad = "M101 154L" + n(bx) + " 154L" + n(fx) + " 226Q" + n(fx + 22) + " 233 101 230Z";
            s += espejo(path(mitad, col));
            s += espejo(path(bandaMitad(c, 154, 161, 1.2), sombra));
            s += espejo(trazo("M" + n(bx + 8) + " 162L" + n(fx + 14) + " 229M" + n(bx + 17) + " 162L" + n(fx + 30) + " 231", sombra, 1.3, ' opacity=".7"'));
            s += espejo(trazo("M" + n(fx) + " 226Q" + n(fx + 22) + " 233 101 230", sombra, 2.2));
            return s;
        }
        var hasta = 0.94, extra = 3;
        if (tipo === "short") { hasta = 0.5; extra = 5; }
        if (tipo === "leggings") { extra = 0.5; }
        if (tipo === "pants") { extra = 4; hasta = 0.9; }
        s += pantalonBase(c, col, extra, hasta);
        s += espejo(path(bandaMitad(c, 152, 160, 1.2), sombra));
        if (tipo === "pantalon") {
            s += espejo(path(miembro(m, 0.9, 0.94, extra), sombra));
            s += espejo(trazo("M96 162L96 178", sombra, 1.2, ' opacity=".8"'));
        } else if (tipo === "short") {
            s += espejo(path(miembro(m, 0.46, 0.5, extra), sombra));
        } else if (tipo === "pants") {
            s += espejo(trazo(
                "M" + n(ladoX(c, 168) + 2) + " 166L" + n(bez(m, 0.5)[0] - grosor(m, 0.5) / 2 + 0.5) + " " + n(bez(m, 0.5)[1]) + "L" + n(bez(m, 0.9)[0] - grosor(m, 0.9) / 2 + 1) + " " + n(bez(m, 0.9)[1]),
                vivo, 2.2));
            s += espejo(path(miembro(m, 0.9, 0.97, 0.5), sombra));
            s += trazo("M96 158L95 168M104 158L105 168", acl(col, 0.7), 1.2);
        } else if (tipo === "leggings") {
            s += espejo(path(miembro(m, 0.93, 0.96, extra), sombra));
        }
        return s;
    }

    /* ---------- Calzado ---------- */

    function calzado(cfg, c) {
        var col = cfg.colores.calzado, tipo = cfg.calzado, m = c.pierna, piel = cfg.colores.piel;
        var ax = m.p[2][0], sombra = osc(col, 0.22), luz = acl(col, 0.3), s = "";
        if (tipo === "tenis") {
            var cuerpo = "M" + n(ax - 10) + " 250L" + n(ax + 10) + " 250Q" + n(ax + 13) + " 260 " + n(ax + 13.5) + " 269Q" + n(ax + 13.5) + " 277 " + n(ax + 6) + " 277L" + n(ax - 10) + " 277Q" + n(ax - 16) + " 276 " + n(ax - 14.5) + " 269Q" + n(ax - 13) + " 259 " + n(ax - 10) + " 250Z";
            s += espejo(path(cuerpo, col) +
                '<rect x="' + n(ax - 16.5) + '" y="273" width="31" height="6.5" rx="3.2" fill="#f4f4f4"/>' +
                path("M" + n(ax - 13) + " 268Q" + n(ax - 2) + " 262 " + n(ax + 11) + " 268L" + n(ax + 12) + " 272L" + n(ax - 14) + " 272Z", luz, ' opacity=".55"') +
                trazo("M" + n(ax - 6) + " 256L" + n(ax + 5) + " 259M" + n(ax - 7) + " 260.5L" + n(ax + 5) + " 263.5", "#ffffff", 1.5) +
                trazo("M" + n(ax - 14.5) + " 270L" + n(ax + 13) + " 270", sombra, 0.9, ' opacity=".6"'));
        } else if (tipo === "botas") {
            var bota = "M" + n(ax - 11) + " 236L" + n(ax + 11) + " 236L" + n(ax + 11.5) + " 256Q" + n(ax + 15) + " 262 " + n(ax + 15) + " 270Q" + n(ax + 15) + " 277 " + n(ax + 7) + " 277L" + n(ax - 10) + " 277Q" + n(ax - 17) + " 276 " + n(ax - 15.5) + " 269Q" + n(ax - 14) + " 262 " + n(ax - 11.5) + " 256Z";
            s += espejo(path(bota, col) +
                '<rect x="' + n(ax - 17.5) + '" y="273" width="33" height="7" rx="3.4" fill="' + osc(col, 0.45) + '"/>' +
                path("M" + n(ax - 11.2) + " 236L" + n(ax + 11.2) + " 236L" + n(ax + 11.3) + " 243L" + n(ax - 11.3) + " 243Z", acl(col, 0.18), ' opacity=".7"') +
                trazo("M" + n(ax - 11) + " 252L" + n(ax + 11) + " 252", sombra, 1.2, ' opacity=".6"'));
        } else if (tipo === "zapatos") {
            var zap = "M" + n(ax - 9.5) + " 252L" + n(ax + 9.5) + " 252Q" + n(ax + 12) + " 262 " + n(ax + 13) + " 269Q" + n(ax + 13) + " 275 " + n(ax + 6) + " 275L" + n(ax - 10) + " 275Q" + n(ax - 15.5) + " 274 " + n(ax - 14) + " 268Q" + n(ax - 12) + " 260 " + n(ax - 9.5) + " 252Z";
            s += espejo(path(zap, col) +
                '<rect x="' + n(ax - 16) + '" y="272" width="30" height="4.5" rx="2.2" fill="' + osc(col, 0.5) + '"/>' +
                path("M" + n(ax - 11) + " 266Q" + n(ax - 2) + " 261 " + n(ax + 9) + " 266Q" + n(ax - 1) + " 264.5 " + n(ax - 11) + " 266Z", acl(col, 0.55), ' opacity=".7"'));
        } else if (tipo === "sandalias") {
            var pie = "M" + n(ax - 8.5) + " 250L" + n(ax + 8.5) + " 250Q" + n(ax + 11) + " 260 " + n(ax + 12) + " 268Q" + n(ax + 12) + " 274 " + n(ax + 6) + " 274L" + n(ax - 9) + " 274Q" + n(ax - 14) + " 273 " + n(ax - 13) + " 268Q" + n(ax - 11) + " 259 " + n(ax - 8.5) + " 250Z";
            s += espejo('<ellipse cx="' + n(ax - 1) + '" cy="275" rx="14.5" ry="4" fill="' + col + '"/>' +
                path(pie, piel) +
                [-9, -4.5, 0, 4.5, 9].map(function (dx) {
                    return '<circle cx="' + n(ax + dx - 1) + '" cy="272.6" r="2.3" fill="' + piel + '"/>' +
                           '<path d="M' + n(ax + dx - 3) + " 273.4Q" + n(ax + dx - 1) + " 275 " + n(ax + dx + 1) + ' 273.4" fill="none" stroke="' + osc(piel, 0.2) + '" stroke-width=".7" opacity=".7"/>';
                }).join("") +
                trazo("M" + n(ax - 9.8) + " 262Q" + n(ax - 1) + " 258 " + n(ax + 10) + " 262", col, 2.6) +
                trazo("M" + n(ax - 8) + " 252L" + n(ax + 8) + " 252", col, 2.6) +
                trazo("M" + n(ax - 1) + " 259.4L" + n(ax - 1) + " 269", col, 1.8));
        }
        return s;
    }

    /* ---------- Dibujo completo ---------- */

    function dibujar(cfg) {
        var c = CUERPOS[cfg.genero], col = cfg.colores, piel = col.piel, s = "";
        s += '<ellipse cx="100" cy="279" rx="48" ry="5.5" fill="#000000" opacity=".16"/>';
        s += peloAtras(cfg);
        s += brazosPiel(c, piel);
        s += piernasPiel(c, piel);
        s += torsoPiel(c, piel);
        s += cuello(c, piel);
        if (cfg.calzado !== "botas") s += calzado(cfg, c);
        s += inferior(cfg, c);
        if (cfg.calzado === "botas") s += calzado(cfg, c);
        s += superior(cfg, c);
        s += cabezaYCara(cfg, c);
        s += peloFrente(cfg);
        return s;
    }

    // vista: completo | busto | cabeza | torso | piernas | pies.  etiqueta: texto para lectores de pantalla.
    function svg(entrada, opciones) {
        opciones = opciones || {};
        var cfg = normalizar(entrada);
        var vista = VISTAS[opciones.vista] ? opciones.vista : "completo";
        var etiqueta = opciones.etiqueta;
        var accesible = etiqueta ? 'role="img" aria-label="' + String(etiqueta).replace(/[&<>"]/g, "") + '"' : 'aria-hidden="true"';
        return '<svg class="avatar-svg" xmlns="http://www.w3.org/2000/svg" viewBox="' + VISTAS[vista] + '" ' + accesible +
            ' preserveAspectRatio="xMidYMid ' + (opciones.ajuste === "cubrir" ? "slice" : "meet") + '">' + dibujar(cfg) + "</svg>";
    }

    // Dibuja los elementos <... data-avatar='{...}' data-vista="busto"> (perfil, clasificación).
    function pintarTodos(raiz) {
        var nodos = (raiz || document).querySelectorAll("[data-avatar]");
        Array.prototype.forEach.call(nodos, function (el) {
            var datos = null;
            try { datos = JSON.parse(el.getAttribute("data-avatar")); } catch (e) { datos = null; }
            el.innerHTML = svg(datos, {
                vista: el.getAttribute("data-vista") || "completo",
                etiqueta: el.getAttribute("data-etiqueta") || "Avatar",
                ajuste: el.getAttribute("data-ajuste") || "meet"
            });
        });
    }

    global.Avatar = {
        CATALOGO: CATALOGO, ORDEN: ORDEN, PALETAS: PALETAS, PREDETERMINADO: PREDETERMINADO, VISTAS: VISTAS,
        normalizar: normalizar, svg: svg, pintarTodos: pintarTodos
    };

    if (typeof document !== "undefined") {
        if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { pintarTodos(); });
        else pintarTodos();
    }
})(window);
