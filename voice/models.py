"""Optional offline CLI adapters. Use trusted executables only."""
import json
import subprocess
import tempfile
import wave
from pathlib import Path


class Local:
    def __init__(self, path):
        self.config = json.loads(Path(path).read_text('utf8'))

    def run(self, key, arguments, stdin=''):
        cmd = [self.config[key], '-m', self.config[key + '_model']] + arguments
        return subprocess.run(cmd, input=stdin, capture_output=True, text=True,
                              check=True, timeout=180).stdout.strip()

    def transcribe(self, filename):
        with wave.open(filename) as audio:
            if audio.getparams()[:3] != (1, 2, 16000) or not 0 < audio.getnframes() <= 256000:
                raise ValueError('Se requiere PCM16 mono 16 kHz, máximo 16 s')
        return self.run('whisper', ['-l','es','-nt','-np','-f',str(Path(filename).resolve())])

    def answer(self, text):
        prompt = ('<|im_start|>system\nResponde brevemente en español.<|im_end|>\n'
                  '<|im_start|>user\n' + text + '<|im_end|>\n<|im_start|>assistant\n')
        return self.run('llama', ['-ngl','0','-c','2048','-n','96','-no-cnv',
                                  '--no-display-prompt','-p',prompt])

    def speak(self, text, output):
        with tempfile.TemporaryDirectory() as folder:
            wav = Path(folder) / 'voice.wav'
            self.run('piper', ['-f', str(wav)], text + '\n')
            with wave.open(str(wav)) as audio:
                if not audio.getnframes():
                    raise ValueError('WAV vacío')
            with open(output, 'xb') as target:
                target.write(wav.read_bytes())
