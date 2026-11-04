"""Asistente: junta oído, cerebro y voz, y atiende órdenes de la cola (voz, MIC o caja de texto)."""
import queue

from .catalogo import Catalogo
from .cerebro import Cerebro
from .herramientas import Herramientas
from .oido import Oido
from .utilidades import extraer_orden
from .voz import Voz
from . import config


class Asistente:
    def __init__(self, bus, cola: queue.Queue, mudo: bool = False, texto: bool = False):
        self.bus, self.cola = bus, cola
        self.activo = True
        self.catalogo = Catalogo()
        self.voz = Voz(bus, silenciar=mudo)
        self.cerebro = Cerebro(bus, Herramientas(bus, self.catalogo, al_apagar=self.apagar))
        self.oido = None
        if not texto:
            try:
                self.oido = Oido(bus)
            except Exception as e:
                bus.log("SYS", f"No pude usar el micrófono ({e}). Modo texto.", error=True)

    def apagar(self):
        self.activo = False

    def atender(self, texto: str):
        self.bus.log("USER", texto)
        self.bus.estado("processing")
        respuesta = self.cerebro.procesar(texto)
        self.bus.estado("idle")
        self.voz.decir(respuesta)

    def _escuchar_orden(self, timeout: int) -> str:
        self.bus.estado("listening")
        try:
            return self.oido.escuchar(timeout=timeout)
        finally:
            self.bus.estado("idle")

    def bucle(self, saludar: bool = True):
        if saludar:
            self.voz.decir(f"¡Hola! Soy {config.NOMBRE}. Aquí ando, dime qué necesitas.")
        else:  # arranque automático: sin voz al iniciar sesión
            self.bus.log("LUKA", f"En marcha. Dime «{config.NOMBRE}» cuando me necesites.")
        while self.activo:
            try:
                tipo, dato = self.cola.get(timeout=0.1 if self.oido else 0.5)
            except queue.Empty:
                tipo, dato = None, None

            if tipo == "texto":
                self.atender(dato)
            elif tipo == "mic":
                if not self.oido:
                    self.bus.log("SYS", "Micrófono no disponible.", error=True)
                    continue
                frase = self._escuchar_orden(timeout=8)
                if frase:
                    self.atender(frase)
                else:
                    self.bus.log("SYS", "No he captado nada.")
            elif tipo is None and self.oido:
                frase = self.oido.escuchar(timeout=2)  # escucha pasiva: solo reacciona a "Luka"
                orden = extraer_orden(frase) if frase else None
                if orden is None:
                    continue
                if not orden:
                    self.voz.decir("Dígame.")
                    orden = self._escuchar_orden(timeout=6)
                if orden:
                    self.atender(orden)
