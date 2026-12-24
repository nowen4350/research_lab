"""Opt-in local inference. Read approved excerpts on stdin, write translations on stdout."""

import argparse
import hashlib
import http.client
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path


class LocalConnection(http.client.HTTPConnection):
    """Only talk to a local llama.cpp process over a Unix socket."""

    def __init__(self, path):
        super().__init__("localhost", timeout=60)
        self.path = str(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


@contextmanager
def vulkan(root):
    """Run one pinned GPU model over a private Unix socket for this batch only."""
    root = root.resolve()
    tools = json.loads(Path(__file__).with_name("translation-inputs.json").read_bytes())["tools"]
    server = root / "llama-b13678" / "llama-server"
    model = root / "Hy-MT2-1.8B-Q6_K.gguf"
    for path, expected in [(model, tools["gpu"]["sha256"]), (server, tools["runner"]["binary"])]:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Unexpected build or model {path.name}")
    with tempfile.TemporaryDirectory(prefix="lab-mt-") as tmp:
        path = Path(tmp) / "batch.sock"
        cmd = [
            str(server),
            "--offline",
            "--host",
            str(path),
            "--no-ui",
            "--no-slots",
            "-m",
            str(model),
            "--device",
            "Vulkan0",
            "-ngl",
            "99",
            "-c",
            "1536",
            "-b",
            "128",
            "-ub",
            "64",
            "-np",
            "1",
            "--threads",
            "2",
            "--poll",
            "0",
            "--no-warmup",
            "--jinja",
            "--no-cache-prompt",
            "-lv",
            "4",
        ]
        env = {"LD_LIBRARY_PATH": str(server.parent), "HOME": tmp, "LLAMA_CACHE": tmp}
        with subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=sys.stderr) as child:
            try:
                deadline = time.monotonic() + 90
                while child.poll() is None and time.monotonic() < deadline:
                    if path.is_socket():
                        conn = LocalConnection(path)
                        try:
                            conn.request("GET", "/health")
                            if conn.getresponse().status == 200:
                                break
                        finally:
                            conn.close()
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Local GPU model did not become ready")
                yield path
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        child.kill()


def year_bounds(text):
    """Read the complete digit sequence before the inclusive age marker."""
    pattern = r"(?<![0-9.])([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)年以上"
    return list(dict.fromkeys(re.findall(pattern, text)))


def prompt(lang, text, terms=None):
    hits = []
    for src, tgt in (terms or {}).get(lang, {}).items():
        if lang == "zh" and src == "{n}年以上":
            for number in year_bounds(text):
                duration = "one year" if number == "1" else f"{number} years"
                hits.append((src.format(n=number), tgt.format(duration=duration)))
        elif src in text:
            hits.append((src, tgt))
    if lang == "zh":
        prefix = "参考下面的翻译：\n" if hits else ""
        prefix += "".join(f"{src} 翻译成 {tgt}\n" for src, tgt in hits)
        return prefix + "将以下文本翻译为英语,注意只需要输出翻译后的结果,不要额外解释:\n\n" + text
    if lang == "fr":
        prefix = "Reference the following translations:\n" if hits else ""
        prefix += "".join(f"{src} translates to {tgt}\n" for src, tgt in hits)
        return (
            prefix + "Translate the following into English. Return only the translation.\n\n" + text
        )
    raise ValueError("Expected Chinese or French")


def gpu(path, lang, text, terms):
    body = json.dumps(
        {
            "messages": [{"role": "user", "content": prompt(lang, text, terms)}],
            "temperature": 0,
            "seed": 17,
            "max_tokens": 256,
            "repeat_penalty": 1.05,
            "stream": False,
        }
    )
    conn = LocalConnection(path)
    try:
        conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Local inference returned HTTP {response.status}")
        result = json.load(response)
    finally:
        conn.close()
    (choice,) = result["choices"]
    if choice["finish_reason"] != "stop":
        raise ValueError("Incomplete translation")
    return choice["message"]["content"].strip()


def cpu(root, lang):
    # Optional dependencies. The archive and model checks use only the locked lab environment.
    import ctranslate2
    import sentencepiece

    if lang not in {"zh", "fr"}:
        raise ValueError("Unexpected source language")
    model = root / f"translate-{lang}_en-1_9"
    tok = sentencepiece.SentencePieceProcessor(model_file=str(model / "sentencepiece.model"))
    tr = ctranslate2.Translator(
        str(model / "model"), device="cpu", compute_type="float32", inter_threads=1, intra_threads=1
    )

    def run(text):
        source = tok.encode(text, out_type=str)
        (output,) = tr.translate_batch([source], beam_size=4, max_decoding_length=256)
        best = output.hypotheses[0]
        if len(best) >= 256:
            raise ValueError("Check output length")
        return tok.decode(best).replace("▁", " ").strip()

    return run


def translate(rows, server, argos, terms):
    runners = {}
    out = {}
    for key, row in rows.items():
        lang, text = row["lang"], row["text"]
        if lang not in {"zh", "fr"} or not text.strip():
            raise ValueError(f"Invalid source for {key}")
        if server:
            target = gpu(server, lang, text, terms)
        else:
            if lang not in runners:
                runners[lang] = cpu(argos, lang)
            target = runners[lang](text)
        if not target:
            raise ValueError(f"No translation for {key}")
        if lang == "zh":
            for number in year_bounds(text):
                value = r"(?:one|1)" if number == "1" else re.escape(number)
                if not re.search(rf"\bat least {value} years?\b", target, re.IGNORECASE):
                    print(
                        f"Review {key!r} for the inclusive {number}-year boundary", file=sys.stderr
                    )
        out[key] = {"input": hashlib.sha256(text.encode()).hexdigest(), "english": target}
    if not out:
        raise ValueError("Empty batch")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    engine = p.add_mutually_exclusive_group(required=True)
    engine.add_argument(
        "--vulkan", type=Path, help="directory with pinned GGUF and llama.cpp build"
    )
    engine.add_argument("--socket", type=Path)
    engine.add_argument("--argos", type=Path)
    p.add_argument("--terms", action="store_true", help="apply this study's reviewed terminology")
    args = p.parse_args()
    if args.terms and args.argos:
        p.error("Terminology prompts require the local chat model")
    terms = json.loads(Path(__file__).with_name("terms.json").read_bytes()) if args.terms else {}
    rows = json.load(sys.stdin)
    with vulkan(args.vulkan) if args.vulkan else nullcontext(args.socket) as server:
        out = translate(rows, server, args.argos, terms)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
