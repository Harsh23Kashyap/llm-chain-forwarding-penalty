# tests

Tests for `src/chainerr` and the runners (17 tests): retention sizes and ties at the cutoff, random forwarding plans, the rank ensemble, the penalty and the selection plus transfer split, macro F1, the verdict rules, data counts and the slice rule, McNemar and Holm, pair groups, and the runners' seal and no-overwrite checks.

```sh
environment/.venv/bin/python -m pytest -q tests
```

Expected: `17 passed`. The data test reads the NRC zip, so run `scripts/fetch_inputs.py` first on a new machine. These files are sealed in `results/freeze.json`.
