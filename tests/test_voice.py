import json
import unittest
import zlib
from unittest.mock import AsyncMock, Mock
from voice.core import Assistant
from voice.stream import FORMAT, receive


class Routes(unittest.TestCase):
    def setUp(self):
        self.llm = Mock(return_value='respuesta')
        self.bot = Assistant(answer=self.llm)

    def test_device(self):
        for verb, state in [('enciende', True), ('apaga', False)]:
            self.assertEqual(self.bot.ask('Hola ESP, '+verb+' la luz de la cocina')[0], 'LOCAL_DEVICE')
            self.assertIs(self.bot.devices['luz de la cocina'], state)
        self.llm.assert_not_called()

    def test_unknown(self):
        for text in ('enciende la luz de la sala','no enciendas la luz de la cocina',''):
            self.assertEqual(self.bot.ask(text)[0], 'CLARIFICATION')
        self.llm.assert_not_called()

    def test_facts(self):
        self.assertEqual(self.bot.ask('¿Dónde está el gateway?')[0],'INSTITUTIONAL_KNOWLEDGE')
        self.llm.assert_not_called()

    def test_model(self):
        self.assertEqual(self.bot.ask('¿Qué es CUDA?'), ('GENERAL_KNOWLEDGE','respuesta'))

    def test_profile(self):
        self.assertEqual(Assistant('laboratorio').ask('enciende luz del laboratorio')[0], 'LOCAL_DEVICE')


class Stream(unittest.IsolatedAsyncioTestCase):
    def source(self, data=b'abcd', **changes):
        end = dict(type='audio_end', id=2, bytes=len(data), samples=len(data)//2,
                   overflow=0, crc32=format(zlib.crc32(data),'08x'))
        end.update(changes)
        ws = Mock()
        ws.recv = AsyncMock(side_effect=[json.dumps(dict(FORMAT,id=2)),data,json.dumps(end)])
        return ws

    async def test_good(self):
        self.assertEqual(await receive(self.source()), b'abcd')

    async def test_reject(self):
        for changes in [dict(id=3),dict(overflow=1),dict(crc32='00000000'),dict(samples=0),
                        dict(data=b'a'),dict(data=bytes(512002)),dict(duration_ms=5),dict(bytes=0)]:
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                await receive(self.source(**changes))
