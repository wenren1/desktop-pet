"""comfy_test.py — Test ComfyUI generation with SDXL."""
import json
import urllib.request
import urllib.error
import uuid
import time
import os

COMFY = "http://127.0.0.1:8188"


def queue_prompt(prompt: dict) -> str:
    """Submit a prompt to ComfyUI, return prompt_id."""
    data = json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(f"{COMFY}/prompt", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["prompt_id"]


def wait_for_prompt(prompt_id: str, timeout: int = 120):
    """Wait for generation to complete, return output images dict."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{prompt_id}") as resp:
                history = json.loads(resp.read())
            if prompt_id in history:
                outputs = history[prompt_id]["outputs"]
                return outputs
        except (urllib.error.HTTPError, json.JSONDecodeError):
            pass
        time.sleep(2)
    raise TimeoutError("Generation timed out")


def get_image(filename: str, subfolder: str, output_dir: str = "."):
    """Download generated image from ComfyUI."""
    url = f"{COMFY}/view?filename={filename}&subfolder={subfolder}&type=output"
    urllib.request.urlretrieve(url, os.path.join(output_dir, filename))


def main():
    # Minimal SDXL txt2img workflow
    prompt = {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": 42,
                "steps": 20,
                "cfg": 7.0,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
                "model": ["4", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "4": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"},
        },
        "5": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": 512, "height": 512, "batch_size": 1},
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": "a cute chibi anime boy character, front view, idle standing pose, "
                        "simple flat art style, clean lines, soft pastel colors, "
                        "white background, full body, 2D game sprite style, "
                        "dark brown hair, blue hoodie, "
                        "128x128 pixel art aesthetic, centered composition",
                "clip": ["4", 1],
            },
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": "ugly, blurry, deformed, low quality, text, watermark, "
                        "nsfw, photorealistic, 3D render, complex background, "
                        "extra limbs, bad anatomy",
                "clip": ["4", 1],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["3", 0], "vae": ["4", 2]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": "test_chibi", "images": ["8", 0]},
        },
    }

    print("Queueing test image...")
    pid = queue_prompt(prompt)
    print(f"Prompt ID: {pid}, waiting...")

    outputs = wait_for_prompt(pid)
    for node_id, node_output in outputs.items():
        for img in node_output.get("images", []):
            fname = img["filename"]
            sub = img.get("subfolder", "")
            print(f"Image: {fname} (subfolder: {sub})")
            # Save to test output
            out_dir = os.path.join(os.path.dirname(__file__), "comfy_output")
            os.makedirs(out_dir, exist_ok=True)
            get_image(fname, sub, out_dir)
            print(f"Saved to: {out_dir}/{fname}")


if __name__ == "__main__":
    main()
