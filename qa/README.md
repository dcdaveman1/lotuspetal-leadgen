# QA

The delivery checker (`check_delivery.py`), the v3 `spec.json` and its tests. A checker Bot runs the checker against `spec.json` on every file before delivery. Mani builds and maintains both, and reviews failures. Dave approves changes and oversees.

On 17 Dec 2026 those files are not on this branch. They are on `cursor/qa-delivery-checker-fe13` at `b0ba63f`: `qa/spec.json`, `qa/check_delivery.py` (Python standard library only), and 41 synthetic tests. That branch is held until Mani says to open a pull request. The spec at that commit still lists `clay` in `data_source`. This branch does not write `clay`.
