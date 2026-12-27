"""Install dependencies, generate missing models, and build the dashboard."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "ai-voice-calling-agent-feature-frontend" / "frontend"


def run(args, cwd=ROOT):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), cwd=cwd, check=True,
                   env={**os.environ, "PYTHONUTF8": "1"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true", help="Regenerate all required models")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Use Python 3.12 to match the tested model dependencies.")
    env = ROOT / ".venv"
    if not env.exists():
        venv.create(env, with_pip=True)
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run([python, "-m", "pip", "install", "-r", "requirements-unified.txt"])
    models = ROOT / "ai_engine/models"
    if args.train or not (models / "conversation_intent.joblib").exists():
        run([python, "ai_engine/training/train_conversation_intent.py"])
    if args.train or any(not (models / f"sentiment_{lang}.joblib").exists()
                         for lang in ("hindi", "marathi")):
        run([python, "ai_engine/training/train_sentiment.py"])
    run([python, "ai_engine/evaluate_models.py"])
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Node.js and npm are required.")
    run([npm, "ci"], FRONTEND)
    run([npm, "run", "build"], FRONTEND)
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
    print("Setup complete. Start with:", python, "main.py")


if __name__ == "__main__":
    main()
