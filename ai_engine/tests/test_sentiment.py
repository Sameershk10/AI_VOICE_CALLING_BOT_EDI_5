import pytest

from ai_engine.src.sentiment import SentimentAnalyzer


@pytest.fixture(scope="module")
def analyzer():
    return SentimentAnalyzer()


@pytest.mark.parametrize("language,text", [
    ("hindi", "यह उत्पाद बहुत अच्छा है"),
    ("marathi", "हे उत्पादन खूप चांगले आहे"),
    ("hi", "मुझे यह पसंद है"),
    ("mr", "मला हे आवडते"),
])
def test_trained_sentiment_models(analyzer, language, text):
    result = analyzer.predict(text, language)
    assert "error" not in result
    assert result["sentiment"] in {"positive", "negative"}
    assert 0 <= result["confidence"] <= 1


def test_empty_sentiment_rejected(analyzer):
    with pytest.raises(ValueError):
        analyzer.predict(" ", "hindi")
