"""Runs the older checks again with everything switched on, to be sure a new ability never takes over an old phrase. python3 test_together.py"""

import ast
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ON = """
import sys
sys.path.insert(0, {here!r})
import commands
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {{n.lower(): n for n in ("Spotify", "Safari", "Notes", "Claude", "Google Chrome", "Messages")}}
sys.argv = [{name!r}]
exec(compile(open({path!r}, encoding="utf-8").read(), {name!r}, "exec"), {{"__name__": "__main__", "__file__": {path!r}}})
"""
ON_PURPOSE = {  # these used to go to Claude, or did nothing, and Shannon does them itself now
    "What time does Costco close?",  # the map, and then the answer read off it
    "Shannon, pull up the Masters leaderboard",
    "Open a new tab", "Take me back to my notes", "Close all my tabs", "Close all tabs", "Click on this profile picture", "Now open the first one", "Remind me to go to Publix tomorrow", "Look at this", "How much is two plus two", "How much is a million divided by seven", "Light mode please",
    "Pull up a chart of Nvidia and tell me what you think", "Text my girlfriend that I'm on the way", "Set a timer for ten minutes", "Set an alarm for six", "Remind me to buy it tomorrow", "What song is this", "Remind me to call the dentist",
    "What's the price of Bitcoin", "What's the price of Nvidia", "What's the price of gold", "When does the market open", "When does the market close", "What time does the market close", "Is the market open today", "Is the stock market open on Christmas Eve", "How late is the market open", "Is Target's stock up today", "How is Marriott stock doing",
    "Add milk to my shopping list", "Call my mom", "What is Nike's revenue", "Pull up my last email from Keith", "Pull up my email from Keith", "Open Gmail and find my email from Keith", "What's going on with Nvidia", "Shannon, pull up my last email from Keith", "Did Lowe's beat earnings", "Search my email for the flight confirmation", "Find the event in my notes", "Look for the restaurant in my notes",
}


def named_twice():
    """Names that mean one thing at the top of a file and another further down, which quietly breaks whatever used the first one."""
    twice = []
    for path in sorted(HERE.glob("*.py")):
        if path.name.startswith(("test_", "my_", "commands_old", "shannon_update")):
            continue
        lines = {}
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            names = [node.name] if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else [one.id for target in node.targets for one in ast.walk(target) if isinstance(one, ast.Name) and isinstance(one.ctx, ast.Store)] if isinstance(node, ast.Assign) else []
            for name in names:
                lines.setdefault(name, []).append(node.lineno)
        twice += [f"{path.name}: {name} on lines {' and '.join(map(str, where))}" for name, where in lines.items() if len(where) > 1]
    return twice


def main():
    twice = named_twice()
    for one in twice:
        print(f"a name used for two things: {one}")
    surprises, total = len(twice), 0
    for name in ("test_commands.py", "test_shopping.py", "test_outings.py"):
        path = str(HERE / name)
        done = subprocess.run([sys.executable, "-c", ON.format(here=str(HERE), name=name, path=path)], capture_output=True, text=True)
        counted = re.search(r"^(\d+) (?:passed|phrases checked)", done.stdout, re.M)
        if not counted:
            print(f"{name} stopped early: {done.stderr.strip()[-300:]}")
            surprises += 1
            continue
        total += int(counted[1])
        for line in done.stdout.splitlines():
            phrase = re.match(r"^FAILED (?P<q>['\"])(?P<p>.*?)(?P=q)(?: ->| should)", line)
            trade = "Trades are yours to place" in line and re.search(r"\b(?:buy|sell|short|long|order|orders|position|trade)\b", line.split("->")[0], re.I)  # said right away now, instead of after Claude says it
            if line.startswith("FAILED") and not (phrase and phrase["p"] in ON_PURPOSE) and not trade:
                surprises += 1
                print(line[:200])
    print(f"{total} older phrases checked with everything on, {surprises} surprises")
    return surprises


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
