"""comfy_gen.py — Generate character sprite with custom prompt."""
import json
import urllib.request
import urllib.error
import uuid
import time
import os

COMFY = "http://127.0.0.1:8188"


def queue_prompt(prompt: dict) -> str:
    data = json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(f"{COMFY}/prompt", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["prompt_id"]


def wait_for_prompt(prompt_id: str, timeout: int = 300):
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


def get_image(filename: str, subfolder: str, output_dir: str):
    url = f"{COMFY}/view?filename={filename}&subfolder={subfolder}&type=output"
    urllib.request.urlretrieve(url, os.path.join(output_dir, filename))


def main():
    positive = (
        "(masterpiece, best quality, highres:1.2), full body shot, "
        "1boy, solo, young man, standing, complete limbs, arms at sides, "
        "black hair, short hair, messy hair, black eyes, round face, "
        "soft facial features, smiling, gentle expression, pale skin, "
        "wearing black t-shirt, \\\"Jeep SPIRIT\\\" logo on chest, "
        "holding a folding fan, wooden beads bracelet, casual wear, "
        "simple background, muted green background, anime style, "
        "cel shading, clean lines, detailed eyes, 8k"
    )

    negative = (
        "worst quality, low quality, blurry, deformed anatomy, "
        "missing limbs, incomplete body, cut off legs, cut off feet, "
        "missing hands, extra fingers, mutated hands, bad face, "
        "long sharp jaw, overly skinny, photorealistic, 3d render, "
        "text, watermark, signature, logo, clutter background, "
        "harsh lighting, cropped image, upper body, half body, "
        "portrait, out of frame, distorted proportions"
    )

    prompt = {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": 777,
                "steps": 30,
                "cfg": 8.0,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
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
            "inputs": {"width": 512, "height": 768, "batch_size": 1},
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": positive, "clip": ["4", 1]},
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative, "clip": ["4", 1]},
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["3", 0], "vae": ["4", 2]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": "char_v3", "images": ["8", 0]},
        },
    }

    print("Generating character...")
    pid = queue_prompt(prompt)
    print(f"Prompt ID: {pid}")

    outputs = wait_for_prompt(pid)
    out_dir = os.path.join(os.path.dirname(__file__), "comfy_output")
    os.makedirs(out_dir, exist_ok=True)

    for node_id, node_output in outputs.items():
        for img in node_output.get("images", []):
            get_image(img["filename"], img.get("subfolder", ""), out_dir)
            print(f"Saved: {out_dir}/{img['filename']}")


if __name__ == "__main__":
    main()
