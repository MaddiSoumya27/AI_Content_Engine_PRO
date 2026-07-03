"""
api_utils.py — Shared Pollinations.ai request helper with retry + backoff.
Handles 429 Too Many Requests gracefully across all modules.
"""
import time
import requests
from config import POLLINATIONS_TEXT_URL, TEXT_MODEL, MAX_RETRIES, RETRY_DELAY_BASE


def pollinations_chat(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    retries: int = MAX_RETRIES,
    error_prefix: str = "Error",
) -> str:
    """
    POST a chat completion request to Pollinations.ai with exponential backoff.

    Retries on:
      - 429 Too Many Requests  (rate limit — wait and retry)
      - 5xx Server Errors      (transient server issue — retry)
      - Network/timeout errors (retry)

    Returns the model's text reply, or an error string on total failure.
    """
    payload = {
        "model": TEXT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt},
        ],
        "temperature": temperature,
    }

    last_error = None
    for attempt in range(retries):
        try:
            r = requests.post(POLLINATIONS_TEXT_URL, json=payload, timeout=60)

            # Rate-limited: wait with exponential backoff then retry
            if r.status_code == 429:
                wait = RETRY_DELAY_BASE ** (attempt + 1)  # 2s, 4s, 8s ...
                time.sleep(wait)
                last_error = f"429 rate limit (attempt {attempt + 1})"
                continue

            r.raise_for_status()

            # Parse response — handle both JSON and plain-text
            content_type = r.headers.get("Content-Type", "")
            if "application/json" in content_type:
                data = r.json()
                if "choices" in data:
                    return (data["choices"][0]["message"].get("content") or "").strip()
                if "text" in data:
                    return data["text"].strip()
                return str(data).strip()
            else:
                return r.text.strip()

        except requests.exceptions.Timeout:
            last_error = "request timed out"
            wait = RETRY_DELAY_BASE ** (attempt + 1)
            time.sleep(wait)

        except requests.exceptions.RequestException as e:
            last_error = str(e)
            # Only retry on 5xx; bail immediately on 4xx (except 429 handled above)
            if hasattr(e, "response") and e.response is not None:
                if 400 <= e.response.status_code < 500:
                    break
            wait = RETRY_DELAY_BASE ** (attempt + 1)
            time.sleep(wait)

        except Exception as e:
            last_error = str(e)
            break

    return f"[{error_prefix}: {last_error}]"
