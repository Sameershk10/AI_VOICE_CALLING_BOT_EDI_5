"""Run a local voice turn using deterministic speech substitutes."""
import io
import sys
import wave
from pathlib import Path
from types import SimpleNamespace


async def run_mock_turn(customer, campaign, session_id: str) -> dict:
    root = Path(__file__).resolve().parents[3]
    voice_root = root / "ai-voice-calling-agent-feature-voice-engine"
    for directory in (root, voice_root):
        if str(directory) not in sys.path:
            sys.path.insert(0, str(directory))

    from ai_engine.src.conversation import process_conversation
    from voice_engine.conversation import VoiceConversationEngine

    class MockSpeech:
        async def transcribe_bytes(self, audio, **kwargs):
            return SimpleNamespace(transcript="yes i am interested", language_code="en-IN")

        async def synthesize(self, text, **kwargs):
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(8000)
                output.writeframes(bytes(1280))
            return SimpleNamespace(audio_bytes=buffer.getvalue())

    result = {}

    async def ai_handler(transcript):
        result.update(process_conversation(
            customer_id=str(customer.id),
            customer_name=customer.name,
            transcript=transcript,
            campaign_id=str(campaign.id),
            session_id=session_id,
            product_info={
                "name": campaign.product_name,
                "description": campaign.product_description,
                "price": campaign.price,
                "benefits": campaign.benefits,
            },
        ))
        return result["response"]

    speech = MockSpeech()
    engine = VoiceConversationEngine(stt=speech, tts=speech, ai_handler=ai_handler, telephony_mode=False)
    session = engine.create_session(session_id, language_code="en-IN")
    audio = await engine.process_audio(session, b"mock audio")
    if not audio or not session.turns or "error" in result.get("metadata", {}):
        raise RuntimeError("Mock voice turn failed")
    return result
