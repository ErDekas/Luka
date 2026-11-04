"""Herramientas que el LLM puede invocar (function calling) y su implementación."""
import datetime
import json
import os
import re
import shutil
import subprocess
import webbrowser
from urllib.parse import quote_plus

import psutil

from . import config, ollama
from .utilidades import extraer_codigo


def _tool(nombre, descripcion, propiedades=None, requeridos=None):
    return {"type": "function", "function": {
        "name": nombre, "description": descripcion,
        "parameters": {"type": "object", "properties": propiedades or {}, "required": requeridos or []}}}


def _lanzar(comando: str):
    """Abre una aplicación según el sistema operativo. Lanza FileNotFoundError si no la encuentra."""
    if config.SO == "Windows":
        try:
            os.startfile(comando)  # equivale a "Ejecutar": rutas, nombres registrados y URIs (steam://...)
        except OSError:
            ruta = shutil.which(comando)  # p. ej. "code" -> code.cmd
            if not ruta:
                raise FileNotFoundError(comando)
            subprocess.Popen([ruta])
    elif config.SO == "Darwin":
        if subprocess.run(["open", "-a", comando], capture_output=True).returncode != 0:
            raise FileNotFoundError(comando)
    else:
        ruta = shutil.which(comando)
        if not ruta:
            raise FileNotFoundError(comando)
        subprocess.Popen([ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def _acceso_directo(nombre: str):
    """Busca en los Menús Inicio un acceso directo cuyo nombre coincida con 'nombre'
    (sin importar tildes, mayúsculas ni guiones). Devuelve su ruta o None."""
    from pathlib import Path
    import glob as _glob
    objetivo = _normalizar_leve(nombre)
    if not objetivo:
        return None
    carpetas = [Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu",
                Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu"]
    # cacheamos el listado en memoria: escanear cada vez sería lento
    global _CACHE_LNK
    if _CACHE_LNK is None:
        rutas = []
        for carpeta in carpetas:
            if str(carpeta):
                rutas.extend(_glob.glob(str(carpeta / "**" / "*.lnk"), recursive=True))
        _CACHE_LNK = {(_normalizar_leve(os.path.splitext(os.path.basename(r))[0]), r): Path(r).stat().st_mtime
                      for r in rutas}
    mejor, puntos = None, 0
    for (clave, ruta), _ in _CACHE_LNK.items():
        if clave == objetivo:
            return ruta
        if objetivo in clave or clave in objetivo:
            p = min(len(objetivo), len(clave))
            if p > puntos:
                mejor, puntos = ruta, p
    return mejor


_CACHE_LNK = None  # {clave_normalizada -> info} de la última exploración del Menú Inicio


def _normalizar_leve(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn" and c not in " -_")


class Herramientas:
    def __init__(self, bus, catalogo, al_apagar):
        self.bus = bus
        self.catalogo = catalogo
        self.al_apagar = al_apagar
        self.acciones = {
            "abrir": self.abrir,
            "buscar_en_internet": self.buscar_en_internet,
            "hora_y_fecha": self.hora_y_fecha,
            "estado_sistema": self.estado_sistema,
            "anotar": self.anotar,
            "leer_notas": self.leer_notas,
            "generar_codigo": self.generar_codigo,
            "apagar_asistente": self.apagar_asistente,
        }

    # ── Esquema que se envía al LLM (se reconstruye con cada petición, así ve tu JSON actualizado) ──
    def esquema(self) -> list:
        self.catalogo.recargar_si_cambio()
        conocidos = ", ".join(self.catalogo.nombres()) or "ninguno"
        return [
            _tool("abrir", "Abre cualquier aplicación, juego o sitio web del ordenador. "
                  f"Conocidos de memoria: {conocidos}; pero puedes intentar abrir cualquier otro.",
                  {"nombre": {"type": "string", "description": "Nombre de la aplicación o sitio, p. ej. 'youtube'"}},
                  ["nombre"]),
            _tool("buscar_en_internet", "Busca algo en Google o reproduce/busca vídeos en YouTube.",
                  {"consulta": {"type": "string", "description": "Texto a buscar"},
                   "plataforma": {"type": "string", "enum": ["google", "youtube"], "description": "Por defecto google"}},
                  ["consulta"]),
            _tool("hora_y_fecha", "Devuelve la hora actual y la fecha de hoy."),
            _tool("estado_sistema", "Devuelve el uso de CPU, memoria y batería del ordenador."),
            _tool("anotar", "Guarda una nota de texto en el archivo de notas del usuario.",
                  {"texto": {"type": "string", "description": "Contenido de la nota"}}, ["texto"]),
            _tool("leer_notas", "Lee las últimas notas guardadas por el usuario."),
            _tool("generar_codigo",
                  "Escribe código nuevo con un modelo especializado y lo guarda en un archivo. "
                  "Úsala cuando el usuario pida programar, crear un script, una clase, una web, etc.",
                  {"prompt": {"type": "string", "description": "Descripción detallada de lo que debe hacer el código"},
                   "archivo": {"type": "string", "description": "Nombre del archivo con extensión, p. ej. 'snake.py'"}},
                  ["prompt", "archivo"]),
            _tool("apagar_asistente", "Apaga el asistente cuando el usuario se despide o pide cerrarlo."),
        ]

    def ejecutar(self, nombre: str, args) -> str:
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {}
        funcion = self.acciones.get(nombre)
        if funcion is None:
            resultado = f"Error: la herramienta '{nombre}' no existe."
        else:
            try:
                resultado = funcion(**args)
            except TypeError as e:
                resultado = f"Error en los parámetros: {e}"
            except Exception as e:
                resultado = f"Error: {e}"
        self.bus.log("SYS", f"{nombre}({json.dumps(args, ensure_ascii=False)[:100]}) -> {str(resultado)[:100]}")
        return str(resultado)[:800]

    # ── Herramientas ──
    def abrir(self, nombre: str) -> str:
        self.catalogo.recargar_si_cambio()
        hallado = self.catalogo.buscar(nombre)
        if hallado:
            tipo, nombre_real, valor = hallado
            if tipo == "sitio":
                webbrowser.open(valor)
                return f"Abierto {nombre_real}."
            try:
                _lanzar(valor)
                return f"Abierto {nombre_real}."
            except FileNotFoundError:
                pass  # probamos con los respaldos de Windows antes de rendirnos

        nombre = nombre.strip()
        # Respaldo 1: ejecutable en PATH (p. ej. "code", "spotify"...)
        if shutil.which(nombre) or shutil.which(nombre + ".exe"):
            _lanzar(nombre)
            return f"Abierto {nombre}."
        # Respaldo 2: como comando del sistema ("Ejecutar"): calc, notepad, msconfig...
        if config.SO == "Windows":
            ruta = _acceso_directo(nombre)
            if ruta:
                _lanzar(str(ruta))
                return f"Abierto {nombre}."
        # Respaldo 3: intento directo y, si falla, con "start" de Windows (URIs y asociaciones)
        try:
            _lanzar(nombre)
            return f"Abierto {nombre}."
        except FileNotFoundError:
            if config.SO == "Windows":
                try:
                    subprocess.run(["cmd", "/c", "start", "", nombre], capture_output=True, timeout=10)
                    return f"Abierto {nombre}."
                except Exception:
                    pass
            extra = f" ({self.catalogo.error})" if self.catalogo.error else ""
            return (f"No logré abrir '{nombre}'{extra}. "
                    "Puedes añadir su ruta en config/aplicaciones.json si quieres que quede fija.")

    def buscar_en_internet(self, consulta: str, plataforma: str = "google") -> str:
        youtube = str(plataforma).lower() == "youtube"
        base = "https://www.youtube.com/results?search_query=" if youtube else "https://www.google.com/search?q="
        webbrowser.open(base + quote_plus(consulta))
        return f"Búsqueda de '{consulta}' abierta en {'YouTube' if youtube else 'Google'}."

    def hora_y_fecha(self) -> str:
        a = datetime.datetime.now()
        return f"Son las {a:%H:%M} del {config.DIAS[a.weekday()]} {a.day} de {config.MESES[a.month - 1]} de {a.year}."

    def estado_sistema(self) -> str:
        partes = [f"CPU al {psutil.cpu_percent(interval=0.5):.0f} por ciento",
                  f"memoria al {psutil.virtual_memory().percent:.0f} por ciento"]
        bateria = getattr(psutil, "sensors_battery", lambda: None)()
        if bateria:
            partes.append(f"batería al {bateria.percent:.0f} por ciento, "
                          f"{'cargando' if bateria.power_plugged else 'con batería'}")
        return ", ".join(partes) + "."

    def anotar(self, texto: str) -> str:
        with open(config.ARCHIVO_NOTAS, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M}] {texto}\n")
        return "Nota guardada."

    def leer_notas(self) -> str:
        if not config.ARCHIVO_NOTAS.exists():
            return "No hay notas guardadas."
        lineas = config.ARCHIVO_NOTAS.read_text(encoding="utf-8").strip().splitlines()[-5:]
        if not lineas:
            return "No hay notas guardadas."
        return "Últimas notas: " + " | ".join(re.sub(r"^\[.*?\]\s*", "", x) for x in lineas)

    def generar_codigo(self, prompt: str, archivo: str) -> str:
        """Pide código al LLM y lo guarda SOLO dentro de CARPETA_CODIGO. Nunca lo ejecuta."""
        nombre = os.path.basename(str(archivo).strip().replace("\\", "/"))  # sin rutas: evita ../../
        nombre = re.sub(r"[^\w.\-]", "_", nombre)
        if not nombre or nombre.startswith("."):
            return "Error: nombre de archivo no válido."
        base, ext = os.path.splitext(nombre)
        if not ext:
            nombre, ext = nombre + ".py", ".py"
        if ext.lower() not in config.EXT_PERMITIDAS:
            return f"Error: extensión {ext} no permitida. Permitidas: {', '.join(sorted(config.EXT_PERMITIDAS))}."

        carpeta = config.CARPETA_CODIGO
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / nombre
        if ruta.exists():  # nunca pisamos un archivo existente
            ruta = carpeta / f"{base}_{datetime.datetime.now():%H%M%S}{ext}"

        self.bus.log("SYS", f"Generando código con {config.MODELO_CODIGO}...")
        mensaje = ollama.chat(
            [{"role": "system", "content": (
                f"Eres un programador experto. Devuelve ÚNICAMENTE el contenido completo del archivo "
                f"'{ruta.name}', dentro de un único bloque de código, sin explicaciones. "
                "Comenta el código en español.")},
             {"role": "user", "content": prompt}],
            modelo=config.MODELO_CODIGO, opciones={"temperature": 0.2}, timeout=300)
        codigo = extraer_codigo(mensaje.get("content", ""))
        if not codigo.strip():
            return "Error: el modelo no devolvió código."
        ruta.write_text(codigo, encoding="utf-8")
        if config.ABRIR_EDITOR_TRAS_GENERAR and (code := shutil.which("code")):
            subprocess.Popen([code, str(ruta)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Código guardado en {ruta} ({len(codigo.splitlines())} líneas)."

    def apagar_asistente(self) -> str:
        self.al_apagar()
        return "Apagando sistemas."
