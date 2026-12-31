"""Whether the Mac lets Shannon press buttons and type: what that page is called on each macOS, and "Choose Apps", which macOS 27.3 added.

    python test_allowed.py
"""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
MAC = {"version": "27.2.1", "buttons": True, "typing": True}
ASKED, RAN, RESULTS = [], [], []


def pretend(name, **has):
    module = types.ModuleType(name)
    module.__dict__.update(has)
    sys.modules[name] = module


def run(command, **_):
    RAN.append(command)
    if command[0] == "sw_vers" and MAC["version"] is None:
        raise FileNotFoundError(command[0])
    return types.SimpleNamespace(returncode=0, stdout=(MAC["version"] or "") + "\n", stderr="")


pretend("ApplicationServices", AXIsProcessTrusted=lambda: MAC["buttons"], AXIsProcessTrustedWithOptions=ASKED.append, kAXTrustedCheckOptionPrompt="AXTrustedCheckOptionPrompt")
pretend("Quartz", CGPreflightPostEventAccess=lambda: MAC["typing"])
import buttons  # noqa: E402

buttons.scripts = types.SimpleNamespace(command=run)


def on(version, pressing=True, typing=True):
    MAC.update(version=version, buttons=pressing, typing=typing)
    ASKED.clear(), RAN.clear(), buttons.MACOS.clear()


def check(name, saw, wanted):
    RESULTS.append(saw == wanted)
    if saw != wanted:
        print(f"WRONG  {name}\n       {saw}\n       wanted {wanted}")


for version, page in {
    "13.7": "Accessibility", "15.7.4": "Accessibility", "26.5.1": "Accessibility", "27.0": "Device Control and Data Access", "27.2.1": "Device Control and Data Access",
    "27.3": "System & App Protection Override", "27.10": "System & App Protection Override", "28.0": "System & App Protection Override", None: "Accessibility", "": "Accessibility",
}.items():
    on(version)
    check(f"its name on macOS {version}", buttons.its_page(), page)
    check(f"looked up once on macOS {version}", (buttons.its_page(), buttons.version() == buttons.version(), len(RAN)), (page, True, 1))

on("26.5.1")
check("how to switch it on", buttons.how_to_allow("To press buttons"), "To press buttons, turn Terminal on in System Settings > Privacy & Security > Accessibility.")
on("27.3", False, False)
check("how to add it", buttons.how_to_allow("To press buttons"), "To press buttons, open System Settings > Privacy & Security > System & App Protection Override, press +, add Terminal, and choose Override System Protections.")
on("27.3", True, False)
check("how to change it", "more than Choose Apps" in buttons.how_to_allow("To press buttons") and "add it again with +" in buttons.how_to_allow("To press buttons"), True)

for version in ("26.5.1", "27.2.1", "27.3", "28.1"):
    on(version)
    check(f"allowed on {version}", (buttons.allowed(), buttons.only_some_apps()), (True, False))
    on(version, False, False)
    check(f"not allowed on {version}", (buttons.allowed(), buttons.only_some_apps()), (False, False))
on("27.3", True, False)
check("some apps isn't enough on 27.3", (buttons.allowed(), buttons.only_some_apps()), (False, True))
on("27.2.1", True, False)
check("before that, one answer is enough", (buttons.allowed(), buttons.only_some_apps()), (True, False))

on("27.2.1", False)
check("the Mac asks", (buttons.ask_for_it(), ASKED, [command for command in RAN if command[0] == "open"]), (True, [{"AXTrustedCheckOptionPrompt": True}], []))
on("27.3", False)
check("or its page opens", (buttons.ask_for_it(), ASKED, RAN[-1]), (True, [], ["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"]))

print(f"{len(RESULTS)} permission checks, {RESULTS.count(False)} wrong")
sys.exit(0 if all(RESULTS) else 1)
