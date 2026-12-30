"""Loopback transport for validating terminal captures. One utterance per connection."""
import asyncio
import json
import zlib
import wave
import tempfile
from pathlib import Path
from .core import ROOT

FORMAT = dict(type='audio_start', sample_rate=16000, bits=16, channels=1, encoding='pcm_s16le', mode='stream')


async def receive(ws):
    start = json.loads(await ws.recv())
    if not isinstance(start, dict) or type(start.get('id')) is not int or any(start.get(k) != v for k,v in FORMAT.items()):
        raise ValueError('inicio inválido')
    pcm = bytearray()
    while True:
        frame = await ws.recv()
        if isinstance(frame, str):
            break
        if not frame or len(pcm) + len(frame) > 512000:
            raise ValueError('tamaño inválido')
        pcm.extend(frame)
    end = json.loads(frame)
    if not pcm or len(pcm)%2 or not isinstance(end,dict):
        raise ValueError('PCM incompleto')
    expected = dict(type='audio_end', id=start['id'], bytes=len(pcm), samples=len(pcm)//2, overflow=0)
    if any(end.get(k)!=v for k,v in expected.items()) or end.get('abort') or end.get('dropped_bytes'):
        raise ValueError('cierre inconsistente')
    if str(end.get('crc32')).lower() != format(zlib.crc32(pcm), '08x'):
        raise ValueError('CRC incorrecto')
    if 'duration_ms' in end and end['duration_ms'] != len(pcm)/32:
        raise ValueError('duración incorrecta')
    return pcm


async def handler(ws):
    try:
        pcm = await asyncio.wait_for(receive(ws), 25)
    except (ValueError, asyncio.TimeoutError, RecursionError):
        await ws.close(code=1008, reason='invalid audio')
        return
    folder = ROOT / 'private'
    folder.mkdir(exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=folder, suffix='.wav', delete=False) as f:
        with wave.open(f, 'wb') as audio:
            audio.setparams((1,2,16000,0,'NONE','NONE'))
            audio.writeframes(pcm)
    await ws.send(json.dumps(dict(file=Path(f.name).name, bytes=len(pcm))))


async def main():
    from websockets.asyncio.server import serve
    async with serve(handler, '127.0.0.1', 8765, max_size=512000, compression=None):
        await asyncio.Future()


if __name__ == '__main__':
    asyncio.run(main())
