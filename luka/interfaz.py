"""Ventana de escritorio (pywebview): muestra interfaz/index.html y la conecta con el asistente.

Python -> JS: window.lukaEvento({...})      JS -> Python: window.pywebview.api.comando(...) / .mic()
"""
import json
import os
import queue
import threading
import traceback

from . import config
from .asistente import Asistente
from .diagnostico import diagnostico
from .monitor import esperar_ollama, telemetria


class Api:
    """Métodos que el JavaScript de la interfaz puede llamar (los que empiezan por _ quedan ocultos)."""

    def __init__(self, cola: queue.Queue):
        self._cola = cola

    def comando(self, texto):
        texto = str(texto).strip()[:500]
        if texto:
            self._cola.put(("texto", texto))

    def mic(self):
        self._cola.put(("mic", None))


def iniciar(bus, cola: queue.Queue, mudo=False, texto=False, depurar=False, arranque=False):
    import webview  # import tardío: el resto del proyecto funciona sin pywebview

    ventana = webview.create_window(
        "L.U.K.A.", url=str(config.CARPETA_INTERFAZ / "index.html"), js_api=Api(cola),
        width=1100, height=720, min_size=(900, 600), background_color="#020617",
        minimized=arranque)

    def enviar(ev):
        ventana.evaluate_js(f"window.lukaEvento({json.dumps(ev, ensure_ascii=False)})")

    suscrito = threading.Event()

    def al_cargar():  # la página ya existe: conectamos el bus (reproduce lo ocurrido hasta ahora)
        if not suscrito.is_set():
            suscrito.set()
            bus.suscribir(enviar)

    ventana.events.loaded += al_cargar

    def trabajo():
        """Corre en un hilo aparte; todo (voz, oído, LLM) se crea aquí, en el mismo hilo que lo usa."""
        try:
            threading.Thread(target=telemetria, args=(bus,), daemon=True).start()
            if arranque:
                esperar_ollama(bus)
            for ok, mensaje in diagnostico():
                bus.log("SYS", mensaje, error=(ok is False))
            asistente = Asistente(bus, cola, mudo=mudo, texto=texto)
            asistente.bucle(saludar=not arranque)
            ventana.destroy()  # el usuario dijo "apágate"
        except Exception as e:
            traceback.print_exc()
            bus.log("SYS", f"Error fatal: {e}", error=True)

    webview.start(trabajo, debug=depurar)
    os._exit(0)  # ventana cerrada: salida limpia aunque queden hilos esperando
