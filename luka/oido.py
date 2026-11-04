"""Entrada de voz: faster-whisper (local) si está instalado; si no, el reconocimiento de Google (online)."""
from . import config

try:
    import speech_recognition as sr
except ImportError:
    sr = None
try:
    import numpy as np
    from faster_whisper import WhisperModel
except ImportError:
    np = WhisperModel = None


class Oido:
    def __init__(self, bus):
        if sr is None:
            raise RuntimeError("falta SpeechRecognition (pip install -r requirements.txt)")
        self.bus = bus
        self.rec = sr.Recognizer()
        self.rec.dynamic_energy_threshold = True
        self.rec.pause_threshold = 0.35   # corta en cuanto haces una pausa breve: respuesta rápida
        self.rec.phrase_threshold = 0.15  # detecta el inicio de frase casi al instante
        self.rec.non_speaking_duration = 0.25  # debe ser <= pause_threshold
        self.rec.energy_threshold = 300   # punto de partida antes de calibrar
        with sr.Microphone(sample_rate=16000) as fuente:
            bus.log("SYS", "Calibrando ruido ambiente...")
            self.rec.adjust_for_ambient_noise(fuente, duration=1)
        self.whisper = None
        if WhisperModel is not None:
            bus.log("SYS", f"Cargando faster-whisper '{config.WHISPER_MODELO}' (la 1ª vez se descarga)...")
            self.whisper = WhisperModel(config.WHISPER_MODELO, device="cpu", compute_type="int8")
            bus.log("SYS", "Oído: faster-whisper (local).")
        else:
            bus.log("SYS", "Oído: reconocimiento de Google (necesita internet).")

    def escuchar(self, timeout: int = 2, limite: int = 12) -> str:
        with sr.Microphone(sample_rate=16000) as fuente:
            try:
                audio = self.rec.listen(fuente, timeout=timeout, phrase_time_limit=limite)
            except sr.WaitTimeoutError:
                return ""
        if self.whisper:
            return self._transcribir(audio)
        try:
            return self.rec.recognize_google(audio, language=config.IDIOMA_STT)
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            self.bus.log("SYS", f"Error del reconocimiento de Google: {e}", error=True)
            return ""

    def _transcribir(self, audio) -> str:
        """Transcribe con faster-whisper y descarta lo que parece alucinación (ruido)."""
        pcm = np.frombuffer(audio.get_raw_data(), dtype=np.int16).astype(np.float32) / 32768.0
        # Susurros de silencio puro hacen alucinar a Whisper: ignoramos audio demasiado corto
        if pcm.size < int(16000 * 0.3):
            return ""
        segmentos, _ = self.whisper.transcribe(
            pcm, language="es", vad_filter=True, beam_size=1,
            temperature=0.0,
            condition_on_previous_text=False,      # cada frase desde cero: sin bucles de repetición
            no_speech_threshold=0.6,               # descarta trozos de silencio/ruido
            log_prob_threshold=-1.0,
            without_timestamps=True,
            initial_prompt="Órdenes en español a un asistente: " + ", ".join(config.PALABRAS_ACTIVACION)
                           + ", abre, busca, pon, dime, la hora, la fecha.")
        partes = []  # confianza: no_speech_prob alto o log_probs bajos = ruido entendido como palabras
        for s in segmentos:
            if s.avg_logprob > -1.0 and s.no_speech_prob < 0.6 and s.text.strip():
                partes.append(s.text.strip())
        return " ".join(partes).strip()
        try:
            return self.rec.recognize_google(audio, language=config.IDIOMA_STT)
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            self.bus.log("SYS", f"Error del reconocimiento de Google: {e}", error=True)
            return ""
