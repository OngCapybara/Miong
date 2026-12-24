import threading
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
from faster_whisper import WhisperModel

class EarsSTT:
    def __init__(self, model_size="small"):
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
        self.recording = False
        self.rekaman = []

    def mulai_rekam(self):
        if self.recording:
            return
        self.recording = True
        self.rekaman = []
        threading.Thread(target=self._loop_rekam, daemon=True).start()

    def _loop_rekam(self, fs=16000):
        def callback(indata, frames, time, status):
            if self.recording:
                self.rekaman.append(indata.copy())
        with sd.InputStream(samplerate=fs, channels=1, dtype="int16", callback=callback):
            while self.recording:
                sd.sleep(50)

    def stop_dan_transkrip(self, fs=16000) -> str:
        self.recording = False
        sd.sleep(100)
        if not self.rekaman:
            return ""
        audio_np = np.concatenate(self.rekaman, axis=0)
        write("/tmp/input_master.wav", fs, audio_np)
        segments, _ = self.model.transcribe(
            "/tmp/input_master.wav",
            language="id",
            initial_prompt="Obrolan santai antara Master Ong-capy dan asisten AI bernama Miong."
        )
        return " ".join([seg.text for seg in segments]).strip()
