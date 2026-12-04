# TENGAI Telecom Lab

This additive update targets the previously installed TENGAI Feature Phone Update. It leaves the existing trained models, datasets, SQLite database, CAIMEX adapter and real TextBee adapter untouched. `tengai/app.py` and `web/index.html` are updated; back up local edits before extracting.

## Demonstration architecture

Virtual handset -> HTTP simulated SMSC -> persistent SQLite message queue -> operator-driven gateway dispatch -> existing TENGAI assistant (Neni, CAIMEX, commerce) -> simulated outbound SMSC -> virtual delivery receipt -> handset.

7000 is a fictional local service address, NOT an allocated shortcode. Virtual subscriber identifiers are generated locally; no physical SMS, carrier connection, real phone numbers, paid SMS gateway or hosted server are needed. The AI and commerce engine run real application code. CAIMEX may incur usage costs; use only available credits, or select Shop with CAIMEX disabled for the local-only path. Enter only fictional, non-sensitive text: queue bodies and traces are persisted locally, and eligible demo text may be passed to CAIMEX.

## Try it

1. Open the SMS Simulator, select Shop and Normal delivery. Send `Ndoda 2kg yeshuga under $5 in Bindura`. Check the virtual network lifecycle panel. Select an option by number, then confirm YES. With original demo inventory, market A is $3.60; actual results depend on your database. All orders are unpaid demo orders.
2. Open Network operations. Select a message ID to see recorded timestamps, lifecycle, AI trace, estimated SMS segments, and simulated delivery receipt. Select the matching demo retailer to see the order in its order feed.
3. Test Gateway unavailable. No application inference or order mutation occurs until Restore virtual connection dispatches the message. Test Handset unavailable: inference/checkout executes once, but the reply is stored. Restoring delivers the stored reply without rerunning checkout. Switch back to Normal delivery after the test.
4. Use New conversation to generate another virtual subscriber. Try `YES` without an outstanding confirmation; no order should be created for the new subscriber.
5. In Auto or Ask AI, try `Explain photosynthesis` when CAIMEX is configured. The new network layer preserves the existing assistant and prompt profiles. It does not change Neni's weights.

## Interfaces and limits

- POST /api/network/submit: validate and persist a uniquely identified envelope; duplicate IDs return the existing record, conflicting payloads are rejected.
- POST /api/network/messages/{id}/process: atomically claim a queued message, invoke existing assistant, then record delivery outcome.
- POST /api/network/messages/{id}/restore: restore a simulated gateway or handset outage. A stored outbound reply is never inferred again.
- GET /api/network and /api/network/messages/{id}: local operator counters and trace.
- GET /api/network/retailers and /api/network/retailers/{id}/orders: operator-only mock retailer views backed by local inventory and orders; no independently deployed merchant systems or merchant authentication are implied.

The queue persists across restarts but is explicitly dispatched by the UI or operator, not an autonomous background worker. If the process crashes after claiming a message, it can remain `processing`; the operator must reconcile before any new purchase confirmation. There is no exactly-once guarantee across the commerce transaction and network journal, no production scaling or automatic retry. An uncertain failure is not automatically replayed. Delivery receipts, network failures, subscriber numbers and SMS encoding/segment counts are simulation/estimates, not carrier records. The demo uses HTTP; it does not implement wire-level SMPP, GSM radio protocols or a live mobile core. Real merchant integrations, EcoCash, direct Econet access and production security are not delivered by this update. General AI remains a fictional simulator capability.

## Verification

47 automated tests passed with CAIMEX disabled by default; provider calls in tests are mocked. Node JavaScript syntax check and HTML IDs check passed. The local browser test could not be completed due to an environment administrator restriction. Verify the UI and live CAIMEX on your own computer.
