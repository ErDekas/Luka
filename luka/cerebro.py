"""Cerebro: conversa con el LLM y ejecuta las herramientas que éste pida (function calling)."""
import requests

from . import config, ollama


class Cerebro:
    def __init__(self, bus, herramientas):
        self.bus = bus
        self.herramientas = herramientas
        self.historial = []

    def procesar(self, texto: str) -> str:
        self.historial.append({"role": "user", "content": texto})
        mensajes = [{"role": "system", "content": config.PERSONALIDAD}] + self.historial[-12:]
        esquema = self.herramientas.esquema()
        respuesta, ultimo_resultado = "", ""
        try:
            for _ in range(config.MAX_RONDAS_HERRAMIENTAS):
                mensaje = ollama.chat(mensajes, herramientas=esquema)
                mensajes.append(mensaje)
                llamadas = mensaje.get("tool_calls") or []
                if not llamadas:
                    respuesta = (mensaje.get("content") or "").strip()
                    break
                for llamada in llamadas:
                    f = llamada["function"]
                    ultimo_resultado = self.herramientas.ejecutar(f["name"], f.get("arguments") or {})
                    mensajes.append({"role": "tool", "tool_name": f["name"], "content": ultimo_resultado})
            else:  # demasiadas rondas de herramientas seguidas
                respuesta = ultimo_resultado
        except requests.ConnectionError:
            self.historial.pop()
            return "No tengo el cerebro conectado. Abra Ollama para que pueda trabajar."
        except requests.Timeout:
            self.historial.pop()
            return "El modelo está tardando demasiado en responder. Pruebe con uno más ligero."
        except ollama.ErrorOllama as e:
            self.historial.pop()
            return f"Problema con el modelo: {e}"
        except Exception as e:
            self.historial.pop()
            return f"He tenido un problema al pensar: {e}"
        respuesta = respuesta or ultimo_resultado or f"Hecho, {config.TRATAMIENTO}."
        self.historial.append({"role": "assistant", "content": respuesta})  # sin el ruido de las herramientas
        return respuesta
