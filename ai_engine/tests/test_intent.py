import pytest

from ai_engine.src.conversation.engine import ConversationEngine
from ai_engine.src.intent import IntentPredictor
from ai_engine.src.language import detect_language


@pytest.fixture(scope="module")
def predictor():
    return IntentPredictor()


def test_trained_intent_model(predictor):
    assert len(predictor.model.classes_) == 9
    result = predictor.predict("please call me tomorrow", return_probabilities=True)
    assert result["intent"] in predictor.model.classes_
    assert 0 <= result["confidence"] <= 1
    assert sum(result["all_probabilities"].values()) == pytest.approx(1)


@pytest.mark.parametrize("text,language", [
    ("Hello, how are you?", "english"),
    ("आप कैसे हैं", "hindi"),
    ("तुम्ही कसे आहात", "marathi"),
    ("मला price सांगा", "hinglish"),
    ("", "unknown"),
])
def test_language_detection(text, language):
    assert detect_language(text)["language"] == language


def test_confidence_escalation_boundary():
    engine = ConversationEngine.__new__(ConversationEngine)
    assert engine._identify_action("interested", 0.349)[0] == "human_escalation"
    assert engine._identify_action("interested", 0.35)[0] == "mark_interested"


def test_empty_intent_rejected(predictor):
    with pytest.raises(ValueError):
        predictor.predict("  ")
