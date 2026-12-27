# AI Voice Calling Agent

A four-layer outbound calling application with a FastAPI orchestration server, a local AI engine, a Sarvam/Exotel voice engine, and a React 18 dashboard. The unified server runs on port 8000 and serves the built dashboard. SQLite uses WAL mode.

## Setup

Install Python 3.12 and Node.js with npm. From the repository root run

```powershell
py -3.12 setup_project.py
```

On macOS or Linux use `python3.12 setup_project.py`. Setup creates a virtual environment, installs Python dependencies, evaluates the included models, builds the frontend, and creates a local `.env` if one does not exist. It trains any missing models. Use `--train` to regenerate all three models.

Start the server on Windows

```powershell
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux use `.venv/bin/python main.py`. Open http://localhost:8000 for the dashboard and http://localhost:8000/docs for the API. For frontend development, run `npm run dev` in `ai-voice-calling-agent-feature-frontend/frontend` while the server runs. The development dashboard calls port 8000.

## Mock mode

The example configuration sets `MOCK_CALLS=true`. Upload a CSV through Customers, create and start a campaign, and run consenting calls from Campaigns. The local mock uses deterministic speech substitutes and the trained AI pipeline. It makes no telephone calls. Pending and revoked customers are excluded from the queue. Call logs and analytics are stored in the configured SQLite database.

CSV columns include `name`, `phone_number`, `language_preference`, and `consent_status`. Consent defaults to pending. Record given consent only when it has actually been obtained.

## Live providers

Edit the local `.env` with the provider settings before setting `MOCK_CALLS=false`.

| Setting | Purpose |
| --- | --- |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini reply generation. The default model identifier follows the supplied specification. Confirm availability with your provider. |
| `GEMINI_TEMPERATURE`, `GEMINI_MAX_TOKENS` | Reply generation settings |
| `SARVAM_API_KEY` | Sarvam speech recognition and synthesis |
| `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`, `EXOTEL_ACCOUNT_SID`, `EXOTEL_EXOPHONE` | Exotel account and caller configuration |
| `EXOTEL_FLOW_URL` | Exotel flow used for live outbound calls |
| `STATUS_CALLBACK_URL` | Public voice status endpoint, when configured |
| `DATABASE_URL` | SQLite SQLAlchemy URL, for example `sqlite:///./voice_calling.db` |
| `VOICE_ENGINE_URL`, `AI_ENGINE_URL` | Internal API base URLs |
| `HOST`, `PORT`, `ALLOWED_ORIGINS` | Server binding and development origins |
| `MAX_CONCURRENT_CALLS`, `MAX_RETRY_ATTEMPTS`, `RETRY_DELAY_SECONDS` | Queue and retry settings |

Live calls require a configured provider flow that supplies audio to the voice endpoint. The voice status endpoint currently logs events without updating call records. Live status persistence remains incomplete, and the existing webhook verification has not been reviewed or validated. Do not enable live calling until those items have been addressed and the provider flow has been tested. Credentials belong in the local environment and must not be committed.

To retry failed calls, use `POST /campaigns/{id}/retry` to requeue eligible calls, then `POST /campaigns/{id}/run`. The retry delay setting is reserved for future scheduling.

## Models

The three `ai_engine/models/*.joblib` artifacts are included in Git and were generated using the pinned Python dependencies. The intent model uses character n-gram TF-IDF and logistic regression over nine classes. Confidence below 0.35 triggers escalation. Hindi and Marathi use separate binary classifiers. English sentiment defaults to neutral. The sentiment scripts split the supplied validation data for training and internal validation, and evaluate on the separate test files. The datasets are small or synthetic, so these scores do not establish live-call accuracy. Banking77 training is optional and is not used by the runtime loader.

Regenerate and evaluate

```powershell
.\.venv\Scripts\python.exe ai_engine/training/train_conversation_intent.py
.\.venv\Scripts\python.exe ai_engine/training/train_sentiment.py
.\.venv\Scripts\python.exe ai_engine/evaluate_models.py
```

The latest held-out results are intent accuracy 0.9297 and macro-F1 0.9213 on 128 examples, Hindi accuracy 0.8136 and macro-F1 0.8136 on 998 examples, and Marathi accuracy 0.7335 and macro-F1 0.7332 on 998 examples.

## Verification

With the virtual environment activated, run these commands from the root.

```text
cd Backend_ai_voice_calling/backend
python -m pytest
cd ../..
cd ai-voice-calling-agent-feature-voice-engine
python -m pytest
cd ..
python -m pytest ai_engine/tests
cd ai-voice-calling-agent-feature-frontend/frontend
npm install
npx tsc --noEmit
npm run build
cd ../..
```

For the integration test, start the unified server with `MOCK_CALLS=true` and a separate test database. In another terminal run `python test_integration.py`. It uploads synthetic customers, creates and runs a campaign, checks that pending consent is excluded, and verifies the resulting call log and analytics. It creates records in the selected database.

## Repository layout

- `main.py` mounts the APIs and built dashboard.
- `Backend_ai_voice_calling/backend` contains the database, routes and queue.
- `ai_engine` contains language detection, classifiers, conversation policy and training data.
- `ai-voice-calling-agent-feature-voice-engine` contains speech and telephony integration.
- `ai-voice-calling-agent-feature-frontend/frontend` contains the dashboard.
