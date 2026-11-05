# Runpod serverless worker for MiniMax H3 video (J's Lab).
# Official worker-comfyui 5.10.0 (CUDA 12.8 for Blackwell GPUs), with ComfyUI moved to the
# commit that ran H3 on 2026-11-05, video outputs written to the network volume, and the
# volume model layout extended (diffusion_models, text_encoders, latent_upscale_models).
FROM docker.io/runpod/worker-comfyui:5.10.0-base-cuda12.8.1

ARG COMFYUI_COMMIT=7ad7adb
RUN git clone --filter=blob:none https://github.com/Comfy-Org/ComfyUI.git /tmp/ComfyUI \
    && cd /tmp/ComfyUI && git checkout ${COMFYUI_COMMIT} \
    && cp -a /comfyui/custom_nodes/. /tmp/ComfyUI/custom_nodes/ 2>/dev/null || true \
    && rm -rf /comfyui && mv /tmp/ComfyUI /comfyui \
    && uv pip install -r /comfyui/requirements.txt

COPY src/extra_model_paths.yaml /comfyui/extra_model_paths.yaml
COPY handler.py /handler.py

# Quick import check so a broken build fails here, not on the first job
RUN cd /comfyui && timeout 300 python main.py --quick-test-for-ci --cpu

CMD ["/start.sh"]
