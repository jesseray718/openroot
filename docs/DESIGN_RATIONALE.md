# OpenRoot Design Rationale

- **Canonical JSON (`sort_keys=True`, `separators=(",", ":")`):** Prevents hash drift across Python, JS, and shell serializers.
- **Fork-first lineage (`parent_record_sha256` + `dissent_position`):** Keeps disagreement auditable without rewriting `prev_hash` chains.
- **Zero-dependency Python bootstrap:** Preserves Termux/Android and low-RAM execution without external runtimes.
- **Dual-channel zero-literacy access:** Combines audio playback with SVG diagrams so stripped WebViews still convey build steps.
