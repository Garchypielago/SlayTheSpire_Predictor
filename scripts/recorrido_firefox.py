"""Recorrido de la web en Firefox sin ventana (Marionette): elegir cartas y reliquias, pedir predicción, capturar.

Uso: python3 scripts/recorrido_firefox.py <url_base> <carpeta_salida> <ancho>
(url_base: p. ej. http://$(docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" test-spire))
Imprime predicciones, si cargó cada imagen y las infracciones de la CSP; guarda recorrido-<ancho>.png.
"""
import base64
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BASE, SALIDA, ANCHO = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
perfil = tempfile.mkdtemp(prefix="ff-marionette-")
Path(perfil, "user.js").write_text('user_pref("marionette.port", 2829);\n')
ff = subprocess.Popen(["firefox", "--headless", "--marionette", "--profile", perfil, "--no-remote"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class M:
    def __init__(self):
        for _ in range(300):
            try:
                self.s = socket.create_connection(("127.0.0.1", 2829), timeout=60)
                break
            except OSError:
                time.sleep(0.2)
        self.f = self.s.makefile("rb")
        self._leer()
        self.n = 0

    def _leer(self):
        largo = b""
        while (c := self.f.read(1)) != b":":
            largo += c
        return json.loads(self.f.read(int(largo)))

    def __call__(self, cmd, **params):
        self.n += 1
        datos = json.dumps([0, self.n, cmd, params]).encode()
        self.s.sendall(str(len(datos)).encode() + b":" + datos)
        r = self._leer()
        if r[2]:
            raise RuntimeError(f"{cmd}: {r[2]}")
        return r[3]


try:
    m = M()
    m("WebDriver:NewSession", capabilities={})
    m("WebDriver:SetWindowRect", width=ANCHO, height=1000)
    m("WebDriver:Navigate", url=BASE + "/main.html?char=Ironclad")
    escribir = """
      const [id, texto] = arguments;
      const el = document.getElementById(id);
      el.value = texto;
      el.dispatchEvent(new KeyboardEvent('keyup', {bubbles: true}));
      const sug = [...document.querySelectorAll('#suggestions-' + id.replace('-search', '') + ' .suggestion-item')]
                    .find(s => s.innerText === texto);
      if (sug) sug.click();   // como una persona: pulsar la sugerencia
    """
    violaciones = """
      window.__csp = [];
      document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));
    """
    m("WebDriver:ExecuteScript", script=violaciones, args=[])
    for i, carta in enumerate(["Inflame", "Offering", "Clumsy"], 1):
        m("WebDriver:ExecuteScript", script=escribir, args=[f"card{i}-search", carta])
    for i, reliquia in enumerate(["Vajra", "Anchor", "Bag of Marbles"], 1):
        m("WebDriver:ExecuteScript", script=escribir, args=[f"relic{i}-search", reliquia])
    # añadir una carta al mazo con el buscador + «Add»
    m("WebDriver:ExecuteScript", script=escribir, args=["card0-search", "Pommel Strike"])
    m("WebDriver:ExecuteScript", script="document.getElementById('add-card').click()", args=[])
    estado = m("WebDriver:ExecuteScript", script="""
      return {cards: !document.getElementById('choose-better-cards').disabled,
              relics: !document.getElementById('choose-better-relics').disabled,
              mazo: [...document.querySelectorAll('.card-item')].map(li => li.firstChild.textContent)};
    """, args=[])["value"]
    m("WebDriver:ExecuteScript", script="document.getElementById('choose-better-cards').click();"
                                        "document.getElementById('choose-better-relics').click();", args=[])
    resultado = m("WebDriver:ExecuteAsyncScript", script="""
      const fin = arguments[arguments.length - 1];
      const ids = ['card1-prediction','card2-prediction','card3-prediction','skip-prediction',
                   'relic1-prediction','relic2-prediction','relic3-prediction','relic-skip-prediction'];
      const t0 = Date.now();
      (function mirar() {
        const v = ids.map(id => document.getElementById(id).textContent);
        const cargadas = [...document.querySelectorAll('.card-image, .relic-image')].every(i => i.complete);
        if ((v.every(x => x) && cargadas) || Date.now() - t0 > 12000) {
          const imgs = [...document.querySelectorAll('.card-image, .relic-image')]
                         .map(i => [i.alt, i.complete && i.naturalWidth > 0, i.classList.contains('image-missing')]);
          const externos = performance.getEntriesByType('resource').map(e => e.name).filter(u => !u.startsWith(location.origin));
          fin({predicciones: v, imagenes: imgs, csp: window.__csp, externos: externos});
        } else setTimeout(mirar, 100);
      })();
    """, args=[], scriptTimeout=15000)["value"]
    png = m("WebDriver:TakeScreenshot", full=True)["value"]
    (SALIDA / f"recorrido-{ANCHO}.png").write_bytes(base64.b64decode(png))
    print(json.dumps({"botones_activos": estado, **resultado}, ensure_ascii=False, indent=1))
finally:
    ff.terminate()
    ff.wait(timeout=20)
    shutil.rmtree(perfil, ignore_errors=True)   # el perfil temporal de Firefox
