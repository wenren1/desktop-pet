"""comfy_faceid.py — IP-Adapter FaceID generation with reference photo."""
import json, urllib.request, urllib.error, uuid, time, os

COMFY = "http://127.0.0.1:8188"


def queue_prompt(prompt):
    data = json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode()
    req = urllib.request.Request(f"{COMFY}/prompt", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["prompt_id"]


def wait_for_prompt(pid, timeout=300):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{pid}") as resp:
                history = json.loads(resp.read())
            if pid in history:
                return history[pid]["outputs"]
        except (urllib.error.HTTPError, json.JSONDecodeError):
            pass
        time.sleep(2)
    raise TimeoutError("Timeout")


def get_image(filename, subfolder, out_dir):
    url = f"{COMFY}/view?filename={filename}&subfolder={subfolder}&type=output"
    urllib.request.urlretrieve(url, os.path.join(out_dir, filename))


def main():
    positive = (
        "(masterpiece, best quality:1.2), semi-realistic anime style, "
        "Chinese art style, 1boy, young man, handsome, "
        "short black hair, neat side part, angular jaw, symmetrical face, "
        "fair skin, calm gentle expression, wide-set eyes, asian eyes, "
        "wearing black t-shirt, average build, "
        "standing pose, holding a paper fan, "
        "clean composition, muted green background, soft lighting, "
        "detailed face, sharp focus on facial features, 8k"
    )
    negative = (
        "worst quality, low quality, blurry, deformed face, bad anatomy, "
        "distorted face, different face, ugly, extra fingers, mutated hands, "
        "text, watermark, signature, photorealistic, 3d render, "
        "cropped, out of frame, portrait, multiple people"
    )

    prompt = {
        "1": {
            "class_type": "LoadImage",
            "inputs": {"image": "reference.jpg"},
        },
        "2": {
            "class_type": "PrepImageForClipVision",
            "inputs": {"image": ["1", 0], "interpolation": "LANCZOS", "crop_position": "center", "sharpening": 0.1},
        },
        "3": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"},
        },
        "4": {
            "class_type": "IPAdapterUnifiedLoaderFaceID",
            "inputs": {
                "preset": "FACEID PORTRAIT UNNORM - SDXL only (strong)",
                "model": ["3", 0],
                "lora_strength": 0.9,
                "provider": "CPU",
            },
        },
        "5": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": positive, "clip": ["3", 1]},
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative, "clip": ["3", 1]},
        },
        "7": {
            "class_type": "IPAdapterFaceID",
            "inputs": {
                "weight": 0.9,
                "weight_faceidv2": 0.95,
                "weight_type": "ease in-out",
                "combine_embeds": "concat",
                "start_at": 0.0,
                "end_at": 1.0,
                "embeds_scaling": "V only",
                "model": ["4", 0],
                "ipadapter": ["4", 1],
                "image": ["2", 0],
            },
        },
        "8": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": 768, "height": 1024, "batch_size": 1},
        },
        "9": {
            "class_type": "KSampler",
            "inputs": {
                "seed": 42,
                "steps": 30,
                "cfg": 7.0,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
                "model": ["7", 0],
                "positive": ["5", 0],
                "negative": ["6", 0],
                "latent_image": ["8", 0],
            },
        },
        "10": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["9", 0], "vae": ["3", 2]},
        },
        "11": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": "faceid_test", "images": ["10", 0]},
        },
    }

    print("Generating with FaceID...")
    pid = queue_prompt(prompt)
    print(f"ID: {pid}")

    outputs = wait_for_prompt(pid)
    out_dir = os.path.join(os.path.dirname(__file__), "comfy_output")
    os.makedirs(out_dir, exist_ok=True)
    for _, node_output in outputs.items():
        for img in node_output.get("images", []):
            get_image(img["filename"], img.get("subfolder", ""), out_dir)
            print(f"Saved: {out_dir}/{img['filename']}")


if __name__ == "__main__":
    main()
