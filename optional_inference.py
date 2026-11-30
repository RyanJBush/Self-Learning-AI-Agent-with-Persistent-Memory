"""One local, read-only model demonstration. Run only with a preexisting snapshot."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from evaluation.run import invoke


def generate(snapshot, formatted):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      TOKENIZERS_PARALLELISM="false")
    attempted = []

    def offline(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
            attempted.append(event)
            raise PermissionError("offline demonstration")
    sys.addaudithook(offline)
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    kwargs = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(snapshot, **kwargs)
    model = AutoModelForCausalLM.from_pretrained(snapshot, use_safetensors=True, **kwargs).eval()
    messages = [{"role": "user", "content":
                 "Repeat this project update exactly. Preserve the line breaks and add no commentary.\n\n"
                 + formatted}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt")
    start = time.perf_counter()
    with torch.inference_mode():
        result = model.generate(**inputs, do_sample=False, max_new_tokens=64, use_cache=True)
    tokens = result[0, inputs["input_ids"].shape[1]:]
    output = tokenizer.decode(tokens, skip_special_tokens=True).strip()
    return {"model": model.config.model_type, "snapshot": snapshot.name,
            "transformers": transformers.__version__, "torch": torch.__version__,
            "device": "cpu", "max_new_tokens": 64, "new_tokens": len(tokens),
            "generation_seconds": round(time.perf_counter() - start, 3),
            "socket_attempts": attempted, "input_update": formatted, "output": output,
            "exact_render_match": output == formatted}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.snapshot.is_dir():
        parser.error("provide an existing local model snapshot directory")
    if args.worker:
        print(json.dumps(generate(args.snapshot, sys.stdin.read()), indent=2))
        return
    with tempfile.TemporaryDirectory(dir=".") as folder:
        db = Path(folder) / "optional.sqlite3"
        for key, value in (("layout", "bullets"), ("detail", "brief")):
            if invoke(db, "remember", "iris", key=key, value=value)["exit"]:
                raise RuntimeError("could not prepare synthetic profile")
        response = invoke(db, "respond", "iris", done="Atlas parser landed.",
                          next="Replay the fixture.", note="Two checks passed.")
        if response["exit"] or not all(response["out"]["trace"]["sources"].values()):
            raise RuntimeError("missing approved source")
        # The worker receives only rendered text. It has no memory interface.
        proc = subprocess.run([sys.executable, __file__, "--worker", "--snapshot", str(args.snapshot)],
                              input=response["out"]["text"], text=True, capture_output=True, timeout=120)
        if proc.returncode:
            raise RuntimeError(proc.stderr[-2400:])
        print(proc.stdout.strip())


if __name__ == "__main__":
    main()
