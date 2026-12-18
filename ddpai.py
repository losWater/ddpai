"""Small command-line front end for local MAME experiments."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from transport import ROOT, locate

GAME = "ddpdojblk"


def check():
    exe, roms = locate()
    if not Path(exe).is_file():
        raise FileNotFoundError(f"MAME missing: {exe}. Set DOJ_MAME or install in mame/.")
    if not Path(roms).is_dir():
        raise FileNotFoundError(f"ROM directory missing: {roms}. Set DOJ_ROMS.")
    version = subprocess.check_output([exe, "-version"], timeout=30).decode(errors="replace").strip()
    print(f"MAME {version} | {roms}", flush=True)
    if not version.startswith("0.289"):
        print("Warning: the reference runs used 0.289. Other versions may desync.")
    subprocess.run([exe, "-noreadconfig", "-rompath", roms, "-verifyroms", GAME],
                   check=True, timeout=90)


def smoke():
    from train import Agent, B
    os.environ["HORIZON"] = str(B)
    reference = json.loads((ROOT / "reference.json").read_text())
    folder = ROOT / "smoke"
    folder.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=folder))
    print("Test output:", run, flush=True)
    started = time.monotonic()
    agent = Agent(run)
    try:
        # Repeat the first policy after the second one, including a cache restore.
        for index, ref in enumerate(reference + reference[:1], 1):
            result = agent.play(index, ref["edits"])
            detail = (run / f"detail{index}.csv").read_text(encoding="ascii")
            sha = hashlib.sha256(detail.encode("ascii")).hexdigest()
            print(f"{ref['branch']} #{ref['id']} score={result['score']} "
                  f"frame={result['frame']} cache={result['cache']}", flush=True)
            if (result["score"] != ref["score"] or result["frame"] != ref["frame"]
                    or sha != ref["sha256"] or (index > 1 and result["cache"] < 2230)):
                raise ValueError(f"Mismatch on #{ref['id']} (expected score {ref['score']}, "
                                 f"frame {ref['frame']}, hash {ref['sha256']}, got {sha}).")
    finally:
        agent.stop()
    print(f"PASS: 3 x 1185 recorded states, including restores, in {time.monotonic()-started:.1f}s")


def search(args):
    import train
    import evaluate
    counts = []
    for w in range(6):
        path = ROOT / "run" / str(w) / "scores.jsonl"
        if path.is_file():
            counts.append(len(path.read_text().splitlines()))
    if counts and max(counts) > args.trials:
        raise ValueError("Existing run is longer. Specify a larger --trials target or use a new copy.")
    train.search(ROOT / "run", args.trials, args.workers)
    n = evaluate.scan()
    if n != args.trials * 6:
        raise RuntimeError("Unexpected number of results. Check run/ and metrics.jsonl.")
    rows = evaluate.get()
    for name in ("normal", "ring"):
        print(name, evaluate.totals([r for r in rows if r["branch"] == name]))


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="verify MAME version and ROM set")
    sub.add_parser("smoke", help="compare two reference policies and one restore")
    train = sub.add_parser("train", help="run or resume six independent search pools")
    train.add_argument("--workers", type=int, default=2, help="concurrency, 1 to 6")
    train.add_argument("--trials", type=int, default=2, help="target per pool, 1 to 1000")
    sub.add_parser("stage1", help="verify the historical full stage 1 policy")
    play = sub.add_parser("play", help="play a locally recorded INP")
    play.add_argument("path", type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O so verification checks are enabled.")
    for env in ("NO_RELEASE", "FIXED_OBS", "SINGLE", "PLAY", "LOCK", "SIM_SCRIPT", "HORIZON"):
        os.environ.pop(env, None)
    check()
    if args.command == "smoke":
        smoke()
    elif args.command == "train":
        search(args)
    elif args.command == "stage1":
        out = ROOT / "stage1" / "checks"
        out.mkdir(exist_ok=True)
        test = Path(tempfile.mkdtemp(dir=out))
        subprocess.run([sys.executable, "validate.py", "reference.json", str(test)],
                       cwd=ROOT / "stage1", check=True)
        print("PASS. Replay:", test / "6185" / "record" / "stage1.inp")
    elif args.command == "play":
        exe, roms = locate()
        inp = args.path.resolve(strict=True)
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([exe, GAME, "-noreadconfig", "-nonvram_save", "-skip_gameinfo",
                            "-rompath", roms, "-input_directory", str(inp.parent),
                            "-playback", inp.name, "-exit_after_playback", "-window"],
                           cwd=tmp, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError, AssertionError) as error:
        print(f"FAILED: {type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(1)
