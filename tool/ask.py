"""Tells the person at the preview what to do now. python3 tool/ask.py <character> <step> "What to do" [--show drawing] [--view "motion=walk&view=face"]
--working: nothing to do, the agent is busy with this step. --done: the character is finished, the steps go away. Prints the address to give the person."""
import argparse, json, os

STEPS = ["Drawings", "Landmarks", "Dummy", "Body and head", "Clothes", "Hair", "Finish"]
a = argparse.ArgumentParser(); a.add_argument("character"); a.add_argument("step", type=int, choices=range(1, len(STEPS) + 1)); a.add_argument("text", nargs="?", default=""); a.add_argument("--show", choices=["drawing", "model"], default="model"); a.add_argument("--view", default=""); a.add_argument("--working", action="store_true"); a.add_argument("--done", action="store_true"); a = a.parse_args()
home = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "characters", a.character); file = os.path.join(home, "out", "ask.json"); os.makedirs(os.path.dirname(file), exist_ok=True)
last = json.load(open(file))["ask"] if os.path.exists(file) else 0
open(file + ".new", "w").write(json.dumps({"ask": last + 1, "step": a.step, "steps": STEPS, "text": a.text, "show": a.show, "view": a.view, "state": "done" if a.done else "working" if a.working else "waiting"})); os.replace(file + ".new", file)
print(f"http://127.0.0.1:{os.environ.get('FIGUREWRIGHT_PORT', 8797)}/preview/?character={a.character}")
