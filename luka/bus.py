"""Bus de eventos: el núcleo publica (logs, estados, telemetría) y la interfaz se suscribe."""
import threading
from collections import deque


class Bus:
    def __init__(self):
        self._suscriptores = []
        self._historial = deque(maxlen=200)  # últimos logs, para la interfaz que conecta tarde
        self._estado = "idle"
        self._lock = threading.Lock()

    def suscribir(self, funcion):
        """Registra una función que recibe cada evento. Antes le reproduce el historial."""
        with self._lock:
            pasado = list(self._historial)
            estado = self._estado
            self._suscriptores.append(funcion)
        for ev in pasado:
            self._entregar(funcion, ev)
        self._entregar(funcion, {"tipo": "estado", "estado": estado})

    def emitir(self, **ev):
        with self._lock:
            if ev.get("tipo") == "log":
                self._historial.append(ev)
            elif ev.get("tipo") == "estado":
                self._estado = ev["estado"]
            suscriptores = list(self._suscriptores)
        for funcion in suscriptores:
            self._entregar(funcion, ev)

    @staticmethod
    def _entregar(funcion, ev):
        try:
            funcion(ev)
        except Exception:
            pass  # un suscriptor roto (p. ej. ventana cerrada) no debe tumbar al asistente

    def log(self, emisor: str, texto: str, error: bool = False):
        self.emitir(tipo="log", emisor=emisor, texto=texto, error=error)

    def estado(self, estado: str):
        self.emitir(tipo="estado", estado=estado)
