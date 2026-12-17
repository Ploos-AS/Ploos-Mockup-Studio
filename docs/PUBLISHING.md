# Publishing Core (experimental)

Local CLI only. No network calls, platform credentials, external publishing or automatic retries.

```sh
python -m renderer.publishing --database publishing.sqlite3 add product.zip --platform pinterest --account freshteez
python -m renderer.publishing --database publishing.sqlite3 list
python -m renderer.publishing --database publishing.sqlite3 approve 1
python -m renderer.publishing --database publishing.sqlite3 dry-run 1
python -m renderer.publishing --database publishing.sqlite3 audit 1
```

Use the actual returned job ID. Pending and approved jobs can be cancelled. A dry-run records simulated state only; it does not validate platform API acceptance. Exact archive digest plus platform/account is unique. Package media checksums are checked again before approval and simulation. Keep package files immutable and accessible. Actor is a local operator-supplied label, not authenticated identity.

Future connectors must use immutable staged content, destination-specific validation, credential references outside SQLite, explicit approval bound to destination and payload, durable execution leases, remote idempotency/reconciliation and redacted audit logs. Exact ZIP hash deduplication does not detect semantically identical repackaged content. No automatic publishing until qualification gates pass.
