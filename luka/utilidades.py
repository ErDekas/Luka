"""Funciones pequeñas y sin estado que usan varios módulos."""
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from . import config


def limpiar(texto: str) -> str:
    """Minúsculas y sin signos de puntuación (conserva acentos)."""
    texto = re.sub(r"[¿?¡!,.;:]", " ", texto.lower())
    return re.sub(r"\s+", " ", texto).strip()


def normalizar(texto: str) -> str:
    """Como limpiar(), pero también sin acentos: sirve para comparar nombres."""
    sin = unicodedata.normalize("NFD", limpiar(texto))
    return "".join(c for c in sin if unicodedata.category(c) != "Mn")


def extraer_orden(frase: str):
    """Devuelve lo que sigue a la palabra de activación ('' si no hay nada) o None si no me llaman."""
    t = limpiar(frase)
    for palabra in config.PALABRAS_ACTIVACION:
        m = re.search(rf"\b{palabra}\b", t)
        if m:
            return t[m.end():].strip()
    return None


def extraer_codigo(respuesta: str) -> str:
    """Saca el contenido del primer bloque ``` de la respuesta del LLM (o todo si no hay bloque)."""
    m = re.search(r"```[\w+#-]*\n(.*?)```", respuesta, re.DOTALL)
    return (m.group(1) if m else respuesta).strip("\n") + "\n"


def reproducir_wav(ruta: str):
    if config.SO == "Windows":
        import winsound
        winsound.PlaySound(ruta, winsound.SND_FILENAME)
    elif config.SO == "Darwin":
        subprocess.run(["afplay", ruta], check=False)
    else:
        for reproductor in ("paplay", "aplay"):
            if shutil.which(reproductor):
                subprocess.run([reproductor, ruta], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return


def migrar_datos_antiguos():
    """Tras el cambio de nombre Jarvis -> Luka, conserva tus notas y proyectos generados."""
    pares = ((Path.home() / "jarvis_notas.txt", config.ARCHIVO_NOTAS),
             (Path.home() / "jarvis_proyectos", config.CARPETA_CODIGO))
    for viejo, nuevo in pares:
        if viejo.exists() and not nuevo.exists():
            try:
                shutil.move(str(viejo), str(nuevo))
            except OSError:
                pass
