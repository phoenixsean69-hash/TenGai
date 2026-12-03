# TENGAI — development prototype

Bringing AI to every phone. E-commerce is the first application. Feature phones use their native SMS application; Neni runs on a server, not the handset. No customer mobile data is needed for SMS, but network coverage and airtime may be required.

## 1. Start on Windows (PowerShell)

Install Python 3.11 or 3.12 (64-bit). Extract the zip into Documents. Then:

```powershell
cd "$HOME\Documents\TENGAI"
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn tengai.app:app --host 127.0.0.1 --port 8000
```

If only Python 3.12 is installed, replace `-3.11` with `-3.12`. No Node/npm, API keys or GPU are required for the local demo. PyTorch is a large dependency; the saved model itself is small. Open http://127.0.0.1:8000 in your browser. Swagger API docs: http://127.0.0.1:8000/docs.

## 2. Demonstrate the complete local loop

1. SMS simulator: send `Ndoda 2kg yeshuga under $5 in Bindura`.
2. Send `1`, then `YES`. The backend reserves fictional stock and creates an unpaid demo order.
3. Send `track order`. Inspect Activity & orders.
4. Open Neni Lab to view the actual learned predictions and held-out evaluation. Compare the raw model output with the validated commerce trace. Numeric extraction and alias normalization are deterministic, not learned predictions.
5. Merchant inventory: add sample products. Seller SMS requests are held for review, not automatically published. There is no real money movement.

## 3. Run tests and retrain

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe train.py
```

The ZIP includes already trained weights (`models/neni.pt`) and the exact synthetic data and metrics. Training uses CUDA if available, otherwise CPU. Do not load untrusted replacement weight files. The architecture is a character CNN + hashed word embeddings + bidirectional GRU with intent and BIO entity heads. All weights are learned from scratch, no external LLM weights. The neural model is **not** a generative LLM. It is not yet quantized, and PyTorch runtime memory is larger than its weight file.

The dataset is synthetic, with a disjoint template split and exact duplicate removal. This first run has weak held-out generalization; accuracy is not a production or multilingual proficiency claim. The class sizes are uneven due to deduplication of fixed templates. Entity metric is token-level macro F1 excluding O, not exact span F1. CPU p95 is forward-pass latency on the build environment, not network latency. The next iteration should collect independently written, consented, native-speaker reviewed data and compare with rules and CAIMEX on a fresh held-out split.

## 4. CAIMEX integration (opt-in)

Official docs: https://api.caimex.ai/quickstart and https://api.caimex.ai/models-and-routing . Copy `.env.example` to `.env` and set `CAIMEX_ENABLED=1`, `CAIMEX_API_KEY`, and an available `CAIMEX_MODEL` (default `caimex/auto`). Restart the server. Low-confidence demo messages or missing product fields trigger the chat-completions fallback. The API returns a constrained JSON intent and catalogue product, then the backend validates it. CAIMEX never executes an order. It is disabled for real inbound SMS in this build; the demo path is for fictional messages only and has a basic sensitive-text filter, not a complete privacy solution. No real CAIMEX credential was used during build verification; the automated test mocks the documented API response. Semantic embeddings, distillation and teacher-assisted training are future work, not implemented.

## 5. Real native SMS (controlled pilot only)

Textbee docs: https://textbee.dev/docs/receiving-sms and https://textbee.dev/docs/webhooks and https://textbee.dev/docs/sending-sms/sending-sms .

- Use a dedicated Android gateway phone with a test SIM, internet and SMS airtime, register it in Textbee, grant the required permissions, and enable inbound SMS forwarding. A second phone is the customer. Check carrier terms first.
- Set `TEXTBEE_API_KEY`, `TEXTBEE_DEVICE_ID`, `TEXTBEE_WEBHOOK_SECRET` (random at least 20 chars), `SMS_TEST_ALLOWLIST` (consenting test numbers in international E.164 format, comma-separated), and a strong `ADMIN_TOKEN` in `.env`. Do not share the file. Generate secrets with `python -c "import secrets; print(secrets.token_hex(32))"`.
- Run the server behind a protected HTTPS reverse proxy or secure tunnel. Expose only `/webhooks/textbee` publicly; keep the operator console private, or use additional authentication. Create a Textbee webhook for `MESSAGE_RECEIVED` at your public HTTPS URL plus `/webhooks/textbee`, with the matching signing secret and selected gateway device.
- Send the sample query from the allowlisted second phone, with mobile data disabled. Inspect Activity & orders to see if the gateway accepted the reply. A gateway acceptance is **not** a handset delivery confirmation. The actual feature phone and provider APIs have not been live-tested here.

The webhook validates timestamped HMAC signatures, checks the device and allowlist, and deduplicates by smsId. The local background task is not a durable production worker; after a crash queued/processing rows may require operator reconciliation. Automatic retries on uncertain outbound sends are disabled to avoid duplicate texts. Do not expose this single-process prototype to general users. There is no live EcoCash adapter, direct Econet carrier access, multi-merchant authentication, delivery tracking, full cancellation workflow, or production-grade security/retention/rate limiting. No real payment requests are sent. SQLite is intentionally used for V1 rather than Appwrite to allow local startup without cloud setup.

## 6. Project map

- `tengai/model.py`: neural network and inference.
- `tengai/data.py`, `train.py`: reproducible synthetic dataset generation and model training.
- `tengai/app.py`: FastAPI, inventory, conversation state, orders, CAIMEX and Textbee adapters.
- `web/index.html`: responsive operator console / simulator / lab / merchant / activity.
- `models/`: trained weights, data and measured results.
- `tests/`: local and mocked provider tests.

## Hackathon note

This is AI-assisted pre-event development. Disclose it and verify the organisers' permitted pre-event work before submitting. The published rules require fair competition and credit for code, data and AI tools relied upon: https://econet-e-novate-hackathon-2026.devpost.com/rules .
