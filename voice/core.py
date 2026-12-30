"""Local reference implementation. Device actions are simulations."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def normalize(text):
    text = unicodedata.normalize('NFC', text).casefold()
    text = ' '.join(re.sub(r'[¿?¡!.,]', ' ', text).split())
    return re.sub(r'^(?:hola e?sp|esp)(?: |$)', '', text)


class Assistant:
    def __init__(self, profile='casa', answer=None):
        config = json.loads((ROOT / 'profiles' / (profile + '.json')).read_text('utf8'))
        self.devices = {normalize(d): None for d in config['devices']}
        self.facts = {normalize(k): v for k, v in config['knowledge'].items()}
        self.answer = answer

    def ask(self, text):
        query = normalize(text)
        match = re.fullmatch(r'(enciende|apaga) (?:la )?(.+)', query)
        if match:
            action, name = match.groups()
            if name not in self.devices:
                return 'CLARIFICATION', 'No tengo acceso al dispositivo ' + name
            self.devices[name] = action == 'enciende'
            return 'LOCAL_DEVICE', 'Simulación: ' + name + (' encendida' if self.devices[name] else ' apagada')
        if query in self.facts:
            return 'INSTITUTIONAL_KNOWLEDGE', self.facts[query]
        if re.match(r'^(qué|cómo|cuándo|quién|dónde|por qué|cuánto) .+', query):
            return 'GENERAL_KNOWLEDGE', self.answer(query) if self.answer else 'Modelo local sin configurar'
        return 'CLARIFICATION', '¿Puedes reformular la solicitud?'
