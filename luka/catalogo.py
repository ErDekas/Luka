"""Catálogo de aplicaciones y sitios que Luka puede abrir, leído de config/aplicaciones.json."""
import json
from pathlib import Path

from . import config
from .utilidades import normalizar


class Catalogo:
    def __init__(self, ruta=None):
        self.ruta = Path(ruta or config.ARCHIVO_APPS)
        self.sitios = {}  # nombre normalizado -> (nombre, url)
        self.apps = {}    # nombre o alias normalizado -> (nombre, comando)
        self.error = None
        self._mtime = None
        self.recargar_si_cambio()

    def recargar_si_cambio(self):
        """Relee el JSON solo si lo has editado: así no hace falta reiniciar Luka."""
        try:
            mtime = self.ruta.stat().st_mtime
        except OSError:
            self.error = f"No encuentro {self.ruta}"
            return
        if mtime == self._mtime:
            return
        self._mtime = mtime
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (ValueError, OSError) as e:
            self.error = f"aplicaciones.json no es válido: {e}"
            return
        self.error = None

        sitios, apps = {}, {}
        for nombre, url in (datos.get("sitios") or {}).items():
            if not nombre.startswith("_") and isinstance(url, str) and url.startswith(("http://", "https://")):
                sitios[normalizar(nombre)] = (nombre, url)
        for nombre, info in (datos.get("aplicaciones") or {}).items():
            if nombre.startswith("_") or not isinstance(info, dict):
                continue
            comando = info.get(config.SO) or info.get("todos")
            if not comando:
                continue  # esta app no está definida para tu sistema operativo
            for n in [nombre, *info.get("alias", [])]:
                apps[normalizar(n)] = (nombre, comando)
        self.sitios, self.apps = sitios, apps

    def nombres(self) -> list:
        return sorted({n for n, _ in self.sitios.values()} | {n for n, _ in self.apps.values()})

    def buscar(self, consulta: str):
        """Devuelve (tipo, nombre, valor) del mejor candidato, o None. tipo = 'sitio' | 'app'."""
        objetivo = normalizar(consulta)
        candidatos = []
        for tipo, tabla in (("sitio", self.sitios), ("app", self.apps)):
            for clave, (nombre, valor) in tabla.items():
                if objetivo == clave:
                    puntos = 1000
                elif clave in objetivo:
                    puntos = len(clave)
                else:
                    continue
                candidatos.append((puntos, tipo == "app", tipo, nombre, valor))
        if not candidatos:
            return None
        return max(candidatos, key=lambda c: (c[0], c[1]))[2:]
