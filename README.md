# runpod-h3-worker

Private Runpod Serverless worker that runs **MiniMax H3** video in ComfyUI (licensed to J & G Solutions, 2026-11-05).

- Base: `runpod/worker-comfyui:5.10.0-base-cuda12.8.1`, ComfyUI pinned to `7ad7adb`.
- Models live on the network volume `h3-models` (US-NC-2) under `/runpod-volume/models/...`; nothing is baked into the image.
- Video outputs are copied to `/runpod-volume/outputs/<job_id>/` and returned as `{"type": "volume_path"}`; download them with the volume's S3 API.
- Deploy: Runpod console, Serverless, New Endpoint, Import Git Repository. Publish a GitHub **release** to rebuild.
