import argparse
import json
from .core import Assistant, ROOT
from .models import Local

parser = argparse.ArgumentParser()
parser.add_argument('text', nargs='*')
parser.add_argument('--profile', choices=[p.stem for p in (ROOT/'profiles').glob('*.json')], default='casa')
parser.add_argument('--wav')
parser.add_argument('--speak', help='WAV de salida nuevo')
parser.add_argument('--models', help='archivo JSON de configuración local')
args = parser.parse_args()
models = Local(args.models) if args.models else None
if (args.wav or args.speak) and not models:
    parser.error('Audio requiere --models')
if args.wav and args.text:
    parser.error('Elige audio o texto')
bot = Assistant(args.profile, models.answer if models else None)
for query in ([models.transcribe(args.wav)] if args.wav else args.text):
    route, response = bot.ask(query)
    print(json.dumps(dict(route=route, response=response), ensure_ascii=False))
    if args.speak:
        if len(args.text) > 1:
            parser.error('Una sola respuesta por WAV')
        models.speak(response, args.speak)
if not args.wav and not args.text:
    parser.print_help()
