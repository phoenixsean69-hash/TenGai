# TENGAI — feature-phone experience and CAIMEX prompt studio

Install over the previously installed Neni Training Update, from the project root. No dependency installation or model replacement is required. This patch replaces `web/index.html`, `tengai/app.py`, adds `tengai/intelligence.py` and `tests/test_zzzzz_assistant.py`. Back up local edits before extracting. Existing SQLite data, credentials and model files are not included or modified.

## Customer workspace
- Interactive CSS feature phone: input, multi-tap ABC/123 keys, backspace, send, options and new conversation. The user may type with their computer keyboard as well.
- Auto mode calls the CAIMEX router to choose commerce, general, education, agriculture or translation. Shop uses the existing Neni/commerce pipeline. Ask AI selects the general knowledge prompt explicitly, clears pending checkout, and retains up to three recent knowledge exchanges per demo session in bounded process memory. In Auto mode, pending checkout/details messages stay in the commerce pipeline; switch to Ask AI to exit checkout and ask a question.
- Use fictional messages only. Sensitive pattern detection is limited; it is not comprehensive anonymisation. General CAIMEX answers have no tool or payment access. The assistant rejects overlong answers rather than truncating them. Up to 300 characters is not a guarantee of one SMS segment (encoding matters). Real inbound SMS continues using the old local-only commerce handler.
- The display uses actual catalogue counts, recent order counts (API limit 100), candidate synthetic benchmark and inference results. No fictional metrics are hardcoded. Device clock/network decoration are simulator UI.

## Desktop workspaces
Neni Lab retains benchmark, confusion matrix, raw inference and model comparison and adds a read-only Prompt Studio with versioned prompts and a quick test action. Merchant inventory and Activity & orders retain existing functionality. The candidate is still experimental and is not promoted into live commerce.

## Verification
37 Python unittest tests passed in the build environment (29 existing + 8 new). New provider tests are mocked; no live credentials were used. Node syntax check passed. Chromium localhost browser navigation was blocked by administrator policy; manual visual and keypad verification is still needed. The original payment and carrier limitations remain. General AI in real SMS, stronger model retraining, automated prompt quality evaluation and production hardening are future work.
