"""Comprueba qué está instalado y qué falta. Devuelve [(ok, mensaje)]; ok: True / False / None (aviso)."""
import importlib.util

from . import config, ollama
from .catalogo import Catalogo


def diagnostico() -> list:
    res = []

    # Ollama y modelos
    instalados = ollama.modelos_instalados()
    if instalados is None:
        res.append((False, f"Ollama no responde en {config.OLLAMA_URL}. Abre la aplicación de Ollama "
                           "(o ejecuta 'ollama serve') y reinicia Luka."))
    else:
        res.append((True, "Ollama conectado."))
        roles = {}
        roles.setdefault(config.MODELO, []).append("chat")
        roles.setdefault(config.MODELO_CODIGO, []).append("código")
        for modelo, para in roles.items():
            if ollama.modelo_instalado(modelo, instalados):
                res.append((True, f"Modelo '{modelo}' listo ({', '.join(para)})."))
            else:
                res.append((False, f"Falta el modelo '{modelo}' ({', '.join(para)}). Ejecuta: ollama pull {modelo}"))

    # Oído
    if importlib.util.find_spec("faster_whisper") and importlib.util.find_spec("numpy"):
        res.append((True, f"faster-whisper instalado (modelo '{config.WHISPER_MODELO}')."))
    else:
        res.append((None, "faster-whisper no instalado: usaré Google (online). "
                          "Opcional: pip install -r requirements-audio-local.txt"))
    try:
        import speech_recognition as sr
        micros = sr.Microphone.list_microphone_names()
        res.append((True, "Micrófono detectado.") if micros else (False, "No se detecta ningún micrófono."))
    except Exception:
        res.append((False, "No puedo acceder al micrófono (¿PyAudio instalado?). Puedes usar la caja de texto."))

    # Voz
    json_voz = config.PIPER_VOZ.with_name(config.PIPER_VOZ.name + ".json")
    if importlib.util.find_spec("piper") and config.PIPER_VOZ.exists() and json_voz.exists():
        res.append((True, f"Voz Piper lista ({config.PIPER_VOZ.name})."))
    elif importlib.util.find_spec("piper"):
        res.append((None, f"Piper instalado pero falta la voz {config.PIPER_VOZ.name} (y su .json) en "
                          f"{config.PIPER_VOZ.parent}. Ver GUIA_INSTALACION.md, paso 4."))
    else:
        res.append((None, "Piper no instalado: usaré la voz del sistema (pyttsx3)."))

    # Aplicaciones
    catalogo = Catalogo()
    if catalogo.error:
        res.append((False, catalogo.error))
    else:
        res.append((True, f"{len(catalogo.nombres())} aplicaciones/sitios en aplicaciones.json."))
    return res
