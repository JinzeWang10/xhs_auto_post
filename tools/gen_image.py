"""Generate one image via DashScope (Aliyun) and save locally.

Supports two model families:
  - qwen-image-2.0-pro / qwen-image-2.0 / qwen-image-max: SYNC multimodal-generation endpoint
  - wanx2.1-t2i-* / wanx2.5-t2i-* / qwen-image / qwen-image-plus: ASYNC text2image endpoint

Dispatch is by model name prefix.

Usage:
    python gen_image.py "<prompt>" "<output_path>" [--model qwen-image-2.0-pro] [--size 1728*2368]

Reads DASHSCOPE_API_KEY from env or from .env at project root.
Prints the saved absolute path to stdout on success.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://dashscope.aliyuncs.com/api/v1"

NEGATIVE_DEFAULT = "低分辨率，低画质，肢体畸形，手指畸形，画面过饱和，蜡像感，人脸无细节，过度光滑，画面具有AI感，构图混乱，文字模糊扭曲"


def load_dotenv():
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, "..", ".env"), os.path.join(os.getcwd(), ".env")):
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def is_sync_model(model: str) -> bool:
    """qwen-image-2.0 series and qwen-image-max use the sync multimodal-generation endpoint."""
    return model.startswith("qwen-image-2.") or model == "qwen-image-max"


def gen_sync(prompt, model, size, api_key):
    """Sync multimodal-generation endpoint. Returns image URL directly."""
    payload = {
        "model": model,
        "input": {"messages": [{"role": "user", "content": [{"text": prompt}]}]},
        "parameters": {
            "size": size,
            "negative_prompt": NEGATIVE_DEFAULT,
            "prompt_extend": True,
            "watermark": False,
        },
    }
    req = urllib.request.Request(
        f"{BASE}/services/aigc/multimodal-generation/generation",
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        body = json.loads(r.read())
    try:
        return body["output"]["choices"][0]["message"]["content"][0]["image"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"unexpected response: {body}") from e


def gen_async(prompt, model, size, api_key):
    """Async text2image endpoint (wanx, qwen-image-plus). Submit + poll."""
    submit_payload = {
        "model": model,
        "input": {"prompt": prompt},
        "parameters": {"size": size, "n": 1},
    }
    req = urllib.request.Request(
        f"{BASE}/services/aigc/text2image/image-synthesis",
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        },
        data=json.dumps(submit_payload).encode("utf-8"),
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        task_id = json.loads(r.read())["output"]["task_id"]
    print(f"[gen_image] task_id={task_id}", file=sys.stderr)

    poll_req = urllib.request.Request(
        f"{BASE}/tasks/{task_id}",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    start = time.time()
    transient = 0
    while time.time() - start < 180:
        try:
            with urllib.request.urlopen(poll_req, timeout=30) as r:
                body = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 500, 502, 503, 504) and transient < 5:
                transient += 1
                time.sleep(2 ** transient)
                continue
            raise
        status = body["output"]["task_status"]
        if status == "SUCCEEDED":
            return body["output"]["results"][0]["url"]
        if status in ("FAILED", "CANCELED", "UNKNOWN"):
            raise RuntimeError(f"task {task_id} ended {status}: {body}")
        time.sleep(2)
    raise TimeoutError(f"task {task_id} timed out")


def download(url, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    urllib.request.urlretrieve(url, path)


def main():
    load_dotenv()
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        sys.exit("ERROR: DASHSCOPE_API_KEY not set (env or .env)")

    p = argparse.ArgumentParser()
    p.add_argument("prompt")
    p.add_argument("output")
    p.add_argument("--model", default="qwen-image-2.0-pro")
    p.add_argument("--size", default="1728*2368")
    args = p.parse_args()

    print(f"[gen_image] model={args.model} size={args.size}", file=sys.stderr)
    if is_sync_model(args.model):
        url = gen_sync(args.prompt, args.model, args.size, api_key)
    else:
        url = gen_async(args.prompt, args.model, args.size, api_key)
    print(f"[gen_image] image_url={url}", file=sys.stderr)
    download(url, args.output)

    out_abs = os.path.abspath(args.output)
    index_path = os.path.join(os.path.dirname(out_abs), "_index.jsonl")
    with open(index_path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"file": os.path.basename(out_abs), "prompt": args.prompt, "model": args.model}, ensure_ascii=False) + "\n")

    print(out_abs)


if __name__ == "__main__":
    main()
