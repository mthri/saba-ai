"""Unit tests for capacitive touch sensor triggers (wake from standby & abort speech to standby)."""
from __future__ import annotations

import asyncio
import json
import unittest
from unittest.mock import AsyncMock, MagicMock

from server.ai.assistant import AssistantState, RoboDeskAssistant
from server.core.server import RoboDeskHostServer
from server.core.session import RobotSession


class DummyWebSocket:
    def __init__(self) -> None:
        self.sent_messages: list[str | bytes] = []

    async def send(self, data: str | bytes) -> None:
        self.sent_messages.append(data)


def _make_assistant() -> tuple[RoboDeskAssistant, RobotSession, list[tuple[str, dict]]]:
    ws = DummyWebSocket()
    session = RobotSession(websocket=ws)
    recorded_requests: list[tuple[str, dict]] = []

    async def fake_send_request(method: str, params: dict | None = None, timeout: float = 4.0) -> dict:
        recorded_requests.append((method, params or {}))
        return {'v': '1.0', 'kind': 'res', 'id': 'mock-id', 'status': 'ok', 'result': {}}

    session.send_request = fake_send_request  # type: ignore[method-assign]

    asr_mgr = MagicMock()
    asr_mgr.create_streaming_vad.return_value = MagicMock()
    tts_engine = MagicMock()
    tts_engine.async_synthesize_sentence = AsyncMock(return_value=b'\x00' * 3200)

    assistant = RoboDeskAssistant(session=session, asr_mgr=asr_mgr, tts_engine=tts_engine)
    session.assistant = assistant
    return assistant, session, recorded_requests


class TestTouchTrigger(unittest.IsolatedAsyncioTestCase):
    async def test_touch_in_standby_wakes_and_listens(self) -> None:
        assistant, _, requests = _make_assistant()
        assistant.state = AssistantState.STANDBY

        await assistant.handle_touch_trigger()
        self.assertIsNotNone(assistant._current_task)
        await assistant._current_task

        self.assertEqual(assistant.state, AssistantState.ACTIVE_LISTENING)
        assistant._cancel_inactivity_timer()

        methods = [(m, p) for m, p in requests]
        self.assertIn(('display.clear_text', {}), methods)
        self.assertIn(('audio.set_mic_capture', {'stream': True}), methods)
        self.assertIn(('face.set_expression', {'name': 'normal', 'duration_ms': 0}), methods)

    async def test_touch_while_speaking_aborts_to_standby(self) -> None:
        assistant, _, requests = _make_assistant()
        speaking_started = asyncio.Event()

        async def slow_speak() -> None:
            assistant.state = AssistantState.SPEAKING
            speaking_started.set()
            await asyncio.sleep(5.0)
            assistant.state = AssistantState.ACTIVE_LISTENING

        assistant._current_task = asyncio.create_task(slow_speak())
        await speaking_started.wait()

        await assistant.handle_touch_trigger()

        self.assertEqual(assistant.state, AssistantState.STANDBY)
        methods = [m for m, _ in requests]
        self.assertIn('audio.abort', methods)
        self.assertIn(('face.set_expression', {'name': 'sleepy', 'duration_ms': 0}), requests)
        self.assertIn(('audio.set_mic_capture', {'stream': True}), requests)

    async def test_touch_while_processing_llm_aborts_to_standby(self) -> None:
        assistant, _, requests = _make_assistant()
        llm_started = asyncio.Event()

        async def slow_llm() -> None:
            assistant.state = AssistantState.PROCESSING_LLM
            llm_started.set()
            await asyncio.sleep(5.0)

        assistant._current_task = asyncio.create_task(slow_llm())
        await llm_started.wait()

        await assistant.handle_touch_trigger()

        self.assertEqual(assistant.state, AssistantState.STANDBY)
        self.assertIn(('face.set_expression', {'name': 'sleepy', 'duration_ms': 0}), requests)
        self.assertIn(('audio.set_mic_capture', {'stream': True}), requests)

    async def test_touch_while_session_playing_audio_stops_and_enters_standby(self) -> None:
        assistant, session, requests = _make_assistant()
        assistant.state = AssistantState.ACTIVE_LISTENING
        session.is_playing_audio = True

        async def fake_stop() -> None:
            session.is_playing_audio = False
            await session.send_request('audio.abort')

        session.stop_audio_playback = AsyncMock(side_effect=fake_stop)  # type: ignore[method-assign]

        await assistant.handle_touch_trigger()

        session.stop_audio_playback.assert_awaited_once()
        self.assertEqual(assistant.state, AssistantState.STANDBY)
        self.assertIn(('face.set_expression', {'name': 'sleepy', 'duration_ms': 0}), requests)

    async def test_server_dispatches_touch_sensor_trigger(self) -> None:
        server = RoboDeskHostServer()
        assistant, session, _ = _make_assistant()
        assistant.handle_touch_trigger = AsyncMock()  # type: ignore[method-assign]

        payload = json.dumps({
            'v': '1.0',
            'kind': 'event',
            'topic': 'sensor.trigger',
            'data': {'sensor': 'touch', 'type': 'tap', 'intensity': 1.0},
        })
        await server.handle_text_frame(session, payload)
        await asyncio.sleep(0)

        assistant.handle_touch_trigger.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
