# Operations

Start local infrastructure and API:

```bash
bash scripts/dev-start.sh
```

Start the worker in the background:

```bash
bash scripts/run-worker.sh --background
```

Submit a run:

```bash
curl -s -X POST http://127.0.0.1:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"requirement":"Create a small todo API with tests","project_path":"/absolute/path/to/project","base_ref":"HEAD"}'
```

Approve a spec:

```bash
curl -s -X POST http://127.0.0.1:8000/api/runs/<run_id>/approve-spec \
  -H "Content-Type: application/json" \
  -d '{"feedback":"Spec approved. Continue implementation."}'
```

Inspect Temporal UI:

```text
http://127.0.0.1:8088
```

Artifacts are stored under `artifacts/<run_id>/`.

Stop local services:

```bash
bash scripts/dev-stop.sh
```

