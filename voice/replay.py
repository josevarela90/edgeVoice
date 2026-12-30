import asyncio
import wave
import sys
import json
import zlib
from .stream import FORMAT


async def replay(pcm):
    from websockets.asyncio.client import connect
    async with connect('ws://127.0.0.1:8765') as ws:
        await ws.send(json.dumps(dict(FORMAT, id=1)))
        for i in range(0, len(pcm), 1024):
            await ws.send(pcm[i:i+1024])
        await ws.send(json.dumps(dict(type='audio_end', id=1, samples=len(pcm)//2,
                                      bytes=len(pcm), overflow=0, crc32=format(zlib.crc32(pcm),'08x'))))
        return await ws.recv()


if __name__ == '__main__':
    pcm = bytes(32000)
    if len(sys.argv)>1:
        with wave.open(sys.argv[1]) as audio:
            if audio.getparams()[:3] != (1,2,16000) or audio.getnframes()>256000:
                raise ValueError('Formato incorrecto')
            pcm = audio.readframes(audio.getnframes())
    print(asyncio.run(replay(pcm)))
