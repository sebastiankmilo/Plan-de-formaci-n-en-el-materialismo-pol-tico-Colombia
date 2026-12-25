#!/usr/bin/env python3
"""Regenera site/propuestas/ y las incrusta en index.html.

Toma las propuestas originales de ../recursos/, les aplica el puente de avance
compartido (clave mp-formacion-avance-v1) y escribe copias autocontenidas en
propuestas/. Después incrusta cada copia en base64 dentro de index.html entre
los marcadores PROPUESTAS-EMBEBIDAS para que la página funcione sin resolver
rutas relativas (file://, vistas previas) y sin peticiones externas.

Uso, desde site/:
    python3 datos/incrustar_propuestas.py
"""
import base64
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
RECURSOS = SITE.parent / "recursos"
PROPUESTAS = SITE / "propuestas"
DATOS = SITE / "datos"
INDEX = SITE / "index.html"

LS_KEY = "mp-formacion-avance-v1"
PILARES = {
    "filosofia": "Filosofía",
    "historia": "Historia",
    "politologia": "Politología",
    "economia": "Economía política",
}


def leer_datos():
    """Devuelve la lista de semestres de datos/ (sin el respaldo)."""
    manifest = json.loads((DATOS / "semestres.json").read_text(encoding="utf-8"))
    return [
        json.loads((DATOS / nombre).read_text(encoding="utf-8"))
        for nombre in manifest["archivos"]
    ]


# ----------------------------------------------------------------------
# Ruta por fases: la propuesta ya usaba la misma clave y los mismos ids.
# Solo necesita avisar al sitio cuando cambia el avance y escuchar cambios.
# ----------------------------------------------------------------------
RUTA_OLD = (
    "  function saveDone(){ try { localStorage.setItem(LS_KEY, "
    "JSON.stringify(Array.from(done))); } catch (e) {} }"
)
RUTA_NEW = """  function notifyParent(){
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ source: 'mp-formacion-avance', ids: Array.from(done) }, '*');
      }
    } catch (e) {}
  }
  function saveDone(){
    try { localStorage.setItem(LS_KEY, JSON.stringify(Array.from(done))); } catch (e) {}
    notifyParent();
  }
  window.addEventListener('message', function(e){
    var d = e.data;
    if (!d || d.source !== 'mp-formacion-padre' || !Array.isArray(d.ids)) return;
    done = new Set(d.ids);
    updateSelection();
  });
  window.addEventListener('storage', function(e){
    if (e.key !== LS_KEY) return;
    try { done = e.newValue ? new Set(JSON.parse(e.newValue)) : new Set(); } catch (err) { done = new Set(); }
    updateSelection();
  });"""


def build_ruta(original):
    if RUTA_OLD not in original:
        raise SystemExit("No se encontró saveDone() en la propuesta Ruta por fases")
    return original.replace(RUTA_OLD, RUTA_NEW, 1)


# ----------------------------------------------------------------------
# Biblioteca que vuelve: agrega casillas de lectura en la ficha y un
# contador de avance; comparte la misma clave e ids.
# ----------------------------------------------------------------------
BIBLIO_OLD = """      const li = document.createElement('li');
      if (lecturaId && r.id === lecturaId) li.className = 'is-seleccion';"""
BIBLIO_NEW = """      const li = document.createElement('li');
      li.dataset.lectura = r.id;
      if (lecturaId && r.id === lecturaId) li.className = 'is-seleccion';"""

BIBLIO_BRIDGE = r"""
<script>
(function(){
  'use strict';
  var LS_KEY = 'mp-formacion-avance-v1';
  var done = new Set();
  function readStorage(){
    try {
      var s = localStorage.getItem(LS_KEY);
      return s ? new Set(JSON.parse(s)) : new Set();
    } catch (e) { return new Set(); }
  }
  function notifyParent(){
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ source: 'mp-formacion-avance', ids: Array.from(done) }, '*');
      }
    } catch (e) {}
  }
  function writeStorage(){
    try { localStorage.setItem(LS_KEY, JSON.stringify(Array.from(done))); } catch (e) {}
    notifyParent();
  }
  done = readStorage();

  var style = document.createElement('style');
  style.id = 'mp-avance-estilo';
  style.textContent = [
    '.blib-book.is-leida{box-shadow:inset 0 0 0 2px #356b43;}',
    '.blib-book.is-leida::after{content:"\u2713";position:absolute;right:2px;bottom:2px;width:clamp(11px,1.1cqw,15px);height:clamp(11px,1.1cqw,15px);border-radius:50%;background:#356b43;color:#fff;font-family:var(--blib-sans,sans-serif);font-size:clamp(7px,.75cqw,10px);font-weight:700;line-height:1;display:grid;place-items:center;pointer-events:none;z-index:3;}',
    '.blib-ficha-list li.is-leida{border-color:#356b43;background:rgba(196,220,196,.5);}',
    '.blib-done{display:inline-flex;align-items:center;gap:6px;margin-top:7px;font-size:11px;font-weight:700;color:#285434;cursor:pointer;user-select:none;}',
    '.blib-done input{width:14px;height:14px;accent-color:#356b43;margin:0;cursor:pointer;}',
    '.blib-avance{margin:0 0 0 auto;font-size:11.5px;font-weight:700;color:#5a3d24;background:rgba(255,246,230,.7);border:1px solid rgba(113,85,54,.35);border-radius:999px;padding:4px 10px;white-space:nowrap;}',
    '@media (max-width:560px){.blib-avance{margin-left:0;}}'
  ].join('\n');
  document.head.appendChild(style);

  var lecturaIds = {};
  if (window.__BLIB__ && Array.isArray(window.__BLIB__.lecturas)) {
    window.__BLIB__.lecturas.forEach(function(r){ lecturaIds[r.id] = true; });
  }
  var avanceEl = null;
  function syncAvance(){
    var row = document.querySelector('.blib-control-row');
    if (!row) return;
    if (!avanceEl) {
      avanceEl = document.createElement('p');
      avanceEl.className = 'blib-avance';
      avanceEl.id = 'blib-avance';
      avanceEl.setAttribute('aria-live', 'polite');
      row.appendChild(avanceEl);
    }
    var total = Object.keys(lecturaIds).length;
    var n = 0;
    Object.keys(lecturaIds).forEach(function(id){ if (done.has(id)) n++; });
    avanceEl.textContent = 'Leídas: ' + n + ' de ' + total;
  }
  function syncBooks(){
    Array.prototype.forEach.call(document.querySelectorAll('.blib-book[data-lectura]'), function(b){
      b.classList.toggle('is-leida', done.has(b.dataset.lectura));
    });
  }
  function fichaList(){
    return document.getElementById('blib-ficha-list');
  }
  function decorateFicha(){
    var list = fichaList();
    if (!list) return;
    Array.prototype.forEach.call(list.children, function(li){
      var id = li.dataset.lectura;
      if (!id) return;
      var row = li.querySelector('.blib-ficha-row');
      if (!row) return;
      var cb = row.querySelector('input[data-done]');
      if (!cb) {
        var label = document.createElement('label');
        label.className = 'blib-done';
        cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.setAttribute('data-done', id);
        var txt = document.createElement('span');
        txt.textContent = 'Marcar como leída';
        label.appendChild(cb);
        label.appendChild(txt);
        row.appendChild(label);
        var range = row.querySelector('.blib-ficha-range');
        var sem = li.querySelector('.blib-ficha-sem');
        cb.setAttribute('aria-label', 'Marcar como leída ' + (sem ? 'la lectura de ' + sem.textContent + ' · ' : 'la lectura · ') + (range ? range.textContent : ''));
      } else {
        cb.setAttribute('data-done', id);
      }
      cb.checked = done.has(id);
      li.classList.toggle('is-leida', done.has(id));
    });
  }
  function refreshAll(){
    syncBooks();
    decorateFicha();
    syncAvance();
  }

  var list = fichaList();
  if (list) {
    new MutationObserver(function(){ refreshAll(); }).observe(list, { childList: true });
    list.addEventListener('change', function(e){
      var cb = e.target.closest ? e.target.closest('input[data-done]') : null;
      if (!cb) return;
      var id = cb.getAttribute('data-done');
      if (cb.checked) done.add(id); else done.delete(id);
      writeStorage();
      refreshAll();
    });
  }
  window.addEventListener('message', function(e){
    var d = e.data;
    if (!d || d.source !== 'mp-formacion-padre' || !Array.isArray(d.ids)) return;
    done = new Set(d.ids);
    refreshAll();
  });
  window.addEventListener('storage', function(e){
    if (e.key !== LS_KEY) return;
    done = readStorage();
    refreshAll();
  });
  refreshAll();
})();
</script>
"""


def build_biblioteca(original):
    if BIBLIO_OLD not in original:
        raise SystemExit("No se encontró abrirFicha() en la propuesta Biblioteca")
    out = original.replace(BIBLIO_OLD, BIBLIO_NEW, 1)
    if "</body>" not in out:
        raise SystemExit("La propuesta Biblioteca no tiene </body>")
    return out.replace("</body>", BIBLIO_BRIDGE + "</body>", 1)


# ----------------------------------------------------------------------
# De la montaña al mar: llega ya construida con el puente de avance
# (mp-formacion-avance-v1, mensajes padre/hijo) desde ../recursos o desde
# la propia carpeta propuestas/. Solo se valida y se incrusta tal cual.
# ----------------------------------------------------------------------
def build_montana(original):
    for marca in ("mp-formacion-avance-v1", "mp-formacion-padre", "mp-formacion-alto"):
        if marca not in original:
            raise SystemExit(
                "La propuesta De la montaña al mar no trae el puente de avance (%s)" % marca
            )
    return original


# ----------------------------------------------------------------------
# Incrustar en index.html
# ----------------------------------------------------------------------
BLOQUES = [
    ("Ruta", "propuesta-ruta-por-fases.html"),
    ("Biblioteca", "propuesta-biblioteca-que-vuelve.html"),
    ("Montana", "propuesta-de-la-montana-al-mar.html"),
]


def bloque_embebido(copias):
    lineas = [
        "<!-- PROPUESTAS-EMBEBIDAS: inicio (generado por datos/incrustar_propuestas.py) -->"
    ]
    for nombre, _ in BLOQUES:
        html = copias[nombre].encode("utf-8")
        b64 = base64.b64encode(html).decode("ascii")
        lineas.append(
            '<script type="text/plain" id="propSrc%s">%s</script>' % (nombre, b64)
        )
    lineas.append("<!-- PROPUESTAS-EMBEBIDAS: fin -->")
    return "\n".join(lineas)


def main():
    if not RECURSOS.is_dir():
        raise SystemExit("No se encontró la carpeta ../recursos junto a site/")
    datos = leer_datos()
    montana_path = PROPUESTAS / "propuesta-de-la-montana-al-mar.html"
    if not montana_path.exists():
        alt = RECURSOS / "propuesta-de-la-montana-al-mar.html"
        if alt.exists():
            montana_path = alt
        else:
            raise SystemExit("No se encontró propuesta-de-la-montana-al-mar.html")
    copias = {
        "Ruta": build_ruta((RECURSOS / "propuesta-ruta-por-fases.html").read_text(encoding="utf-8")),
        "Biblioteca": build_biblioteca((RECURSOS / "propuesta-biblioteca-que-vuelve.html").read_text(encoding="utf-8")),
        "Montana": build_montana(montana_path.read_text(encoding="utf-8")),
    }
    PROPUESTAS.mkdir(exist_ok=True)
    for nombre, archivo in BLOQUES:
        (PROPUESTAS / archivo).write_text(copias[nombre], encoding="utf-8")

    html = INDEX.read_text(encoding="utf-8")
    bloque = bloque_embebido(copias)
    inicio = "<!-- PROPUESTAS-EMBEBIDAS: inicio"
    fin = "<!-- PROPUESTAS-EMBEBIDAS: fin -->"
    if inicio in html and fin in html:
        i = html.index(inicio)
        j = html.index(fin, i) + len(fin)
        html = html[:i] + bloque + html[j:]
    else:
        marca = "<!-- DATOS-RESPALDO: inicio (generado por datos/actualizar_respaldo.py) -->"
        if marca not in html:
            raise SystemExit("No se encontró el marcador de DATOS-RESPALDO en index.html")
        html = html.replace(marca, bloque + "\n\n" + marca, 1)
    INDEX.write_text(html, encoding="utf-8")

    print("Propuestas regeneradas en propuestas/:")
    for nombre, archivo in BLOQUES:
        print("  %-28s %7d bytes" % (archivo, len(copias[nombre].encode("utf-8"))))
    print("Incrustadas en index.html (%d KB en base64)." % (len(bloque) // 1024))

    # Aviso si las propuestas originales traen datos viejos.
    ruta = copias["Ruta"]
    m = re.search(r"window\.__DATA__ = (\[.*?\]);\s*\n", ruta, re.S)
    if m and json.loads(m.group(1)) != datos:
        print("AVISO: los datos incrustados en la Ruta por fases original no coinciden con datos/.")
    bib = copias["Biblioteca"]
    m = re.search(r"window\.__BLIB__ = (\{.*?\});\s*\n", bib, re.S)
    if m:
        ids_bib = sorted(x["id"] for x in json.loads(m.group(1)).get("lecturas", []))
        ids_site = sorted(b["id"] for s in datos for b in s["libros"])
        if ids_bib != ids_site:
            print("AVISO: los datos incrustados en la Biblioteca original no coinciden con datos/.")


if __name__ == "__main__":
    main()
