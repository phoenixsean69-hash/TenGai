# TENGAI — Operations Console UI update

This is a frontend-only update for the installed Telecom Lab version. Replace `web/index.html` with the file from this ZIP. No backend, database, model weights or credentials are overwritten.

Changes: navy header, compact left navigation across all five workspaces, flat white panels, solid blue primary buttons, plain simulation notice, icon-based message route, live counters, readable timeline, searchable recent queue and scenario/status filters. Raw inference trace is expandable. Simulate outage switches to SMS Simulator and selects the gateway-offline scenario; send a message to initiate it. Retailer feeds, recovery and processing buttons continue to use existing APIs. Search is restricted to the up-to-50 recent records supplied by the existing API. No live carrier connection or retailer integration is implied.

Verification: all 47 existing Python regression tests passed on a reconstructed Telecom Lab installation with this HTML. Node JavaScript syntax check passed, duplicate-ID and literal JavaScript ID reference checks passed. Live browser navigation to localhost was blocked by the test environment's administrator policy, so visual and interactive browser verification must be completed on the user's PC. No new dependency is required.
