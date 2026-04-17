#config.py
import os

OLLAMA_HOST  = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:latest")
HEADLESS     = os.getenv("HEADLESS", "false").lower() == "true"

SEARCHES     = ["DevOps", "AWS"]
MAX_RETRIES  = 3
RETRY_DELAY  = 5
NAV_TIMEOUT  = 30_000
WAIT_TIMEOUT = 10_000

OUTPUT_DIR   = os.getenv("OUTPUT_DIR", "output")
LOGS_DIR     = os.getenv("LOGS_DIR",   "logs")
