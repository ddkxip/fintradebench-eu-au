"""Vertex AI chat adapter (gemini via global endpoint, ADC token auth)."""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.request

# Every call is billed to this project. Set GOOGLE_CLOUD_PROJECT to override;
# the default is the current project (research-finbot has ended).
PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "access-cis261465-604948")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
ENDPOINT = ("https://aiplatform.googleapis.com/v1/projects/{project}/"
            "locations/{location}/publishers/google/models/{model}:generateContent")

_token: dict = {"value": None, "expires": 0.0}


def access_token() -> str:
    if _token["value"] and time.time() < _token["expires"]:
        return _token["value"]
    env = dict(os.environ, CLOUDSDK_PYTHON=r"C:\Python314\python.exe")
    # Application-default credentials first (they outlive the gcloud user
    # login); the billed project is set per request via x-goog-user-project.
    tok, err = "", ""
    for cmd in (["gcloud", "auth", "application-default", "print-access-token"],
                ["gcloud", "auth", "print-access-token"]):
        out = subprocess.run(cmd, capture_output=True, text=True, env=env,
                             timeout=60, shell=True)
        tok, err = out.stdout.strip(), out.stderr
        if tok.startswith("ya29"):
            break
    if not tok.startswith("ya29"):
        raise RuntimeError(f"gcloud token failed: {err[:200]}")
    _token.update(value=tok, expires=time.time() + 45 * 60)
    return tok


# Thinking budget. The Ollama path runs the open-weights models with
# "think": False, so an API model left on default (extended) thinking is NOT
# a matched comparison -- test-time reasoning would be confounded with model
# identity. Set FTB_THINKING_BUDGET=0 to match; leave unset for the model
# default. Note only flash-tier models accept 0; both Pro models reject it.
THINKING_BUDGET = os.environ.get("FTB_THINKING_BUDGET", "")


def chat_vertex(system: str, user: str, model: str,
                temperature: float = 0.7, timeout: int = 120,
                max_retries: int = 4) -> str:
    gen_cfg = {
        "temperature": float(temperature),
        "maxOutputTokens": 2000,
        "responseMimeType": "application/json",
    }
    if THINKING_BUDGET != "":
        gen_cfg["thinkingConfig"] = {"thinkingBudget": int(THINKING_BUDGET)}
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": gen_cfg,
    }
    url = ENDPOINT.format(project=PROJECT, location=LOCATION, model=model)
    last_err = None
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(
                url, data=json.dumps(payload).encode(),
                headers={"Authorization": f"Bearer {access_token()}",
                         "x-goog-user-project": PROJECT,
                         "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                obj = json.loads(r.read().decode())
            return obj["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as exc:  # 429/5xx/network: backoff and retry
            last_err = exc
            time.sleep(2 ** attempt * 3)
    raise RuntimeError(f"vertex chat failed after {max_retries} tries: {last_err}")
