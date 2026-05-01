import modal
import base64
import io

app = modal.App("storyteller-scene-generator")

# Volume caches downloaded models — avoids re-downloading on every cold start
volume = modal.Volume.from_name("storyteller-model-cache", create_if_missing=True)
MODEL_CACHE_DIR = "/model-cache"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "diffusers>=0.25.0",
        "transformers>=4.35.0",
        "accelerate>=0.24.0",
        "torch",
        "Pillow",
        "huggingface_hub",
        "fastapi[standard]",
    )
)


@app.cls(
    image=image,
    gpu="T4",
    secrets=[modal.Secret.from_name("huggingface-secret")],
    volumes={MODEL_CACHE_DIR: volume},
    scaledown_window=300,
)
class SceneGenerator:

    @modal.enter()
    def load_model(self):
        import os
        import torch
        from diffusers import StableDiffusionXLControlNetPipeline, ControlNetModel

        hf_token = os.environ.get("HF_TOKEN")

        controlnet_cache = f"{MODEL_CACHE_DIR}/kid-sketch-controlnet"
        base_model_cache = f"{MODEL_CACHE_DIR}/dreamshaper-xl"

        print("Loading ControlNet...")
        self.controlnet = ControlNetModel.from_pretrained(
            controlnet_cache if os.path.exists(controlnet_cache) else "borhen999/kid-sketch-controlnet",
            torch_dtype=torch.float16,
            token=hf_token,
        )

        print("Loading Dreamshaper XL pipeline...")
        self.pipe = StableDiffusionXLControlNetPipeline.from_pretrained(
            base_model_cache if os.path.exists(base_model_cache) else "Lykon/dreamshaper-xl-v2-turbo",
            controlnet=self.controlnet,
            torch_dtype=torch.float16,
            token=hf_token,
        ).to("cuda")

        # Save to volume cache on first run
        if not os.path.exists(controlnet_cache):
            print("Caching ControlNet to volume...")
            self.controlnet.save_pretrained(controlnet_cache)
            volume.commit()

        if not os.path.exists(base_model_cache):
            print("Caching Dreamshaper XL to volume...")
            self.pipe.save_pretrained(base_model_cache)
            volume.commit()

        print("Models ready on GPU.")

    @modal.fastapi_endpoint(method="POST")
    def generate(self, data: dict):
        from PIL import Image

        prompt          = data["prompt"]
        negative_prompt = data.get("negative_prompt", "")
        control_b64     = data["control_image"]

        image_bytes   = base64.b64decode(control_b64)
        control_image = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((768, 768))

        result = self.pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=control_image,
            num_inference_steps=35,
            guidance_scale=7.5,
            controlnet_conditioning_scale=0.65,
            width=1024,
            height=1024,
        ).images[0]

        buffer = io.BytesIO()
        result.save(buffer, format="PNG")
        result_b64 = base64.b64encode(buffer.getvalue()).decode()

        return {"image": result_b64}
