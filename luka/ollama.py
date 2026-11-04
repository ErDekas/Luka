"""Cliente mínimo de la API de Ollama."""
import requests

from . import config


class ErrorOllama(RuntimeError):
    """Error con un mensaje ya pensado para mostrarle al usuario."""


def chat(mensajes, modelo=None, herramientas=None, opciones=None, timeout=120) -> dict:
    modelo = modelo or config.MODELO
    cuerpo = {"model": modelo, "messages": mensajes, "stream": False}
    if herramientas:
        cuerpo["tools"] = herramientas
    if opciones:
        cuerpo["options"] = opciones
    r = requests.post(f"{config.OLLAMA_URL}/api/chat", json=cuerpo, timeout=timeout)
    if r.status_code != 200:
        try:
            detalle = r.json().get("error", r.text)
        except ValueError:
            detalle = r.text
        if r.status_code == 404 or "not found" in detalle:
            raise ErrorOllama(f"el modelo '{modelo}' no está descargado. Ejecuta: ollama pull {modelo}")
        if "tools" in detalle:
            raise ErrorOllama(f"el modelo '{modelo}' no admite herramientas; prueba llama3.2, llama3.1 o qwen2.5")
        raise ErrorOllama(detalle)
    return r.json()["message"]


def modelos_instalados(timeout: float = 2):
    """Lista de modelos descargados, o None si Ollama no responde."""
    try:
        r = requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=timeout)
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]
    except (requests.RequestException, ValueError):
        return None


def modelo_instalado(nombre: str, instalados) -> bool:
    return any(m == nombre or m == f"{nombre}:latest" for m in instalados)
