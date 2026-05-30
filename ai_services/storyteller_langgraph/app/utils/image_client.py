import os
import time
import base64
import logging
import httpx

logger = logging.getLogger(__name__)

NEGATIVE_PROMPT = (
    "realistic, photorealistic, dark, scary, violence, blood, adult, horror, uncanny, "
    "text, words, ugly, bad anatomy, deformed, watercolor, vintage, retro, old fashioned, "
    "faded colors, grainy, low quality, blurry, sketch, pencil, monochrome, washed out"
)


def generate_image(
    prompt: str,
    control_image_b64: str,
    max_attempts: int = 2,
    controlnet_scale: float = 0.9,
) -> str:
    endpoint = os.environ.get("HF_API_URL", "")
    if not endpoint:
        logger.warning("HF_API_URL not set — returning empty image")
        return ""

    last_error: Exception = RuntimeError("Image generation failed")

    for attempt in range(max_attempts):
        try:
            with httpx.Client(timeout=600.0, follow_redirects=True) as client:
                response = client.post(
                    endpoint,
                    json={
                        "prompt": prompt,
                        "negative_prompt": NEGATIVE_PROMPT,
                        "control_image": control_image_b64,
                        "controlnet_conditioning_scale": controlnet_scale,
                    },
                )
            if not response.is_success:
                body = response.text[:500]
                logger.error(f"Colab returned {response.status_code}: {body}")
            response.raise_for_status()
            return response.json()["image"]  # base64 PNG

        except Exception as exc:
            last_error = exc
            if attempt < max_attempts - 1:
                logger.warning(f"Image attempt {attempt + 1} failed ({exc}), retrying in 3s...")
                time.sleep(3)

    logger.error(f"Image generation failed after {max_attempts} attempts: {last_error}")
    return ""


def load_template(beat_type: str) -> str:
    assets_dir = os.path.join(os.getcwd(), "assets", "scene_templates")
    path = os.path.join(assets_dir, f"{beat_type}.png")

    if not os.path.exists(path):
        logger.warning(f"Template not found: {path}, using fallback encounter.png")
        path = os.path.join(assets_dir, "encounter.png")

    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()
