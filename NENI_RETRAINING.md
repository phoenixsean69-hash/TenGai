# TENGAI-Neni V1 — experimental retraining and comparison

This update adds a separate candidate, not a replacement for the active model. No payment, SMS gateway or CAIMEX configuration changes. No database changes. The existing `models/neni.pt` and `models/metrics.json` are not replaced.

## What changed

- The same 168,052-parameter word/character CNN + BiGRU with intent and entity heads was retrained from scratch on 3,012 distinct synthetic text examples. The expanded templates include English, Shona, Ndebele, mixed expressions and common attached prefixes. These are AI-authored, not native-speaker-validated.
- A 213-message validation split selects the checkpoint and temperature. A 357-message test split uses distinct template families and excludes exact normalized duplicates from the new training/validation and original training sets. The test set is a synthetic development benchmark, not independent real-user evidence. Class counts are uneven (especially non-commerce intents). Training uses class-balanced sampling, word masking, label smoothing and gradient clipping.
- A character n-gram TF-IDF + logistic regression intent classifier trained on the same new training examples is a simple comparison baseline. It is not deployed and entity scores are not measured for it.
- Candidate weights and metrics live in `models/neni_candidate.pt` and `models/candidate_metrics.json`; the old weights are backed up as `models/neni_original.pt` for reproducible comparison. `models/expanded_{train,valid,test}.jsonl` contains labelled rows and their source template families. `training_candidate.log` records the run. Reproduce with `python train_expanded.py` from the project root; this trains on CPU and writes only candidate assets. The original synthetic train file from the base project is required.
- Neni Lab now compares both raw neural predictions without CAIMEX, rules, transactions or inventory changes. The active model uses its original uncalibrated confidence; the candidate reports both raw and temperature-scaled confidence. Neither is guaranteed calibrated in real-world deployment.

## Results and release decision

Common test set: original vs retrained intent accuracy 36.97% vs 57.98%; macro F1 26.31% vs 45.79%; entity token macro F1 (excluding O) 49.50% vs 63.79%. The logistic baseline scores 77.31% accuracy and 57.83% macro F1. Temperature scaling decreased candidate high-confidence errors at threshold 0.78 from 26 to 19, also decreasing coverage from 34.17% to 20.73%. These are not production guarantees. Candidate file is 678,029 bytes, excluding runtime; CPU forward-pass p95 was 0.84 ms on the build environment, not handset or network latency. Weights are not quantized.

Candidate direct activation failed 1 of 26 existing regression tests (the short `ndoda sugar` request fell below the current 0.78 routing threshold after temperature scaling). Therefore candidate remains lab-only. The original active model plus the comparison feature passed all 29 automated tests; provider tests are mocked. Browser and physical SMS were not tested in this update.

Known diagnostic examples such as `Please find sweetener in Bindura` are regression probes, not independent held-out evidence. The candidate identifies the buy intent and a generic product span, not a specific recommendation; no new neural recommender or conversation-state training was added. CAIMEX remains responsible for semantic suggestions where configured.

## Next dataset milestone

Use `native_speaker_review.csv` as a blank collection template. Ask consenting participants to write fresh fictional SMS requests in their own words, avoid real phone numbers, names, IDs or payment information, and label intent plus product/location spans. Have a second speaker review the labels and language. Keep a separate author-disjoint test set before training, not just randomized variants of a template. Aim for balanced intent/language coverage including negation, ambiguity, unfamiliar products, buy/sell confusion and multi-turn follow-ups. Report per-language and per-intent metrics and compare to the simple baseline before promoting a new active model. Do not tune on the held-out test set.
