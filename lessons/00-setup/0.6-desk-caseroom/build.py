"""Build lesson 0.6 from its three parts, the shared template and verbatim kit excerpts.

Switch on the Desk and the Case Room on the lane lessons 0.3 to 0.5 built (11 December 2026): acme's case queues from
the kit's file with your address in it, your roles set exactly (payroll among them), two more Google accounts as the
second payroll person and the leaver, the Case Room's worker planned and brought up with CASEWORK=true, its switch
(make casework-switch), and one exit-dues case carried end to end by three people. Ask the Desk is the optional last
switch.

At build time: the targets, the role list, the API's caller loop, the switch and the plan-switch memory are quoted
verbatim (pagebuild.block); the queue kinds, the POSH offices, the count of the Case Room's resources and the role
names are read from the kit's files. What only a live lane prints comes from pagebuild.recorded().

    python pagekit/build.py 0.6
"""
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pagekit import pagebuild as pb  # noqa: E402
from pagekit.pagebuild import KIT, block, filler, finish, part, setup_section  # noqa: E402

LESSON = "0.6"
title = ("<title>Lesson 0.6 Switch on the Desk and the Case Room: case queues, roles, three people and the casework "
         "worker | Netsetos</title>\n")
EXTRA_CSS = """/* the embed never shows its own vertical scrollbar: the host sizes the frame from the height handshake, and if it does not, the content still scrolls by wheel and touch without a bar */
html,body{scrollbar-width:none;-ms-overflow-style:none;}
html::-webkit-scrollbar,body::-webkit-scrollbar{width:0;height:0;display:none;}
.ro{font-family:var(--mono);font-size:var(--chip-size);color:#fcd34d;border:1px dashed #475569;padding:3px 10px;border-radius:5px;white-space:nowrap;}
"""
PARTS = [part(LESSON, name) for name in ("a", "b", "c")]

# ---------------------------------------------------------------- verbatim kit excerpts
EXCERPTS = {
    "mk_desk_queues": ("deploy/mk/agents.mk - desk-queues: a tenant's case queues from a file, checked whole",
                       block("mk/agents.mk", "# TENANT's case queues from FILE", n=7)),
    "mk_roles": ("deploy/mk/agents.mk - roles: a person's roles in a tenant, set exactly",
                 block("mk/agents.mk", "# The case queue (workshop lesson 5.6)", n=7)),
    "roles_list": ("deploy/shared/roles.py - the roles there are, and the desks each base role opens",
                   block("shared/roles.py", 'EMPLOYEE, LEAVER = "employee", "leaver"', n=7)),
    "start_rule": ("deploy/services/frontend/desk.py - who is offered Start the Case Room, and when",
                   block("services/frontend/desk.py", '        if (PAYROLL in held and switch == "on"', n=4)),
    "mk_casework": ("deploy/mk/casework.mk - the worker is off unless asked for, and what it runs",
                    block("mk/casework.mk", "# The casework worker on the lane", n=9)),
    "api_callers": ("deploy/commands/lesson-12.2.sh - the API's callers, the Case Room's worker bound once it exists",
                    block("commands/lesson-12.2.sh", "for who in documind-ui-sa documind-chat-sa", n=7)),
    "lane_switches": ("deploy/commands/infrastructure.py - lane_switches(): what an apply was made with, kept for the next plan",
                      block("commands/infrastructure.py", "def lane_switches(plan):", end="def write_switches(")),
    "mk_switch": ("deploy/mk/casework.mk - casework-switch", block("mk/casework.mk", "casework-switch: guard-project", n=2)),
    "switch_fn": ("deploy/commands/casework_switch.py - switch(): the roster first, then the switch",
                  block("commands/casework_switch.py", "def switch(db, tenant: str", end="def main(")),
}
assert EXCERPTS["api_callers"][1].rstrip().endswith("done"), EXCERPTS["api_callers"][1]
assert "documind-casework-sa" in EXCERPTS["api_callers"][1].split("\n")[0]
assert 'switch == "on"' in EXCERPTS["start_rule"][1] and "!= email" in EXCERPTS["start_rule"][1], EXCERPTS["start_rule"][1]

# ---------------------------------------------------------------- read from the kit's files
QUEUES = json.loads((KIT / "evals" / "desk" / "queues.acme.json").read_text(encoding="utf-8"))
KINDS = [k for k in QUEUES if not k.startswith("_")]
UNITS = list(QUEUES["posh"]["units"])
YOU = (KIT / "evals" / "desk" / "queues.acme.json").read_text(encoding="utf-8").count("you@example.com")
assert set(KINDS) == {"posh", "grc", "privacy", "payroll", "people", "clause_prefixes"}, KINDS
assert UNITS == ["hyderabad", "pune"] and YOU >= 1, (UNITS, YOU)
ROLES_SRC = (KIT / "shared" / "roles.py").read_text(encoding="utf-8")
ROLES = re.findall(r'"([a-z_]+)"', re.search(r"^ROLES = \(EMPLOYEE, LEAVER, (.*?)\)$", ROLES_SRC, re.M).group(1))
assert "payroll" in ROLES and "grc_member" in ROLES, ROLES
LEARNER_ROLES = ",".join(["employee", "payroll", "grc_member"] + [f"ic_member:{u}" for u in UNITS])
CASEWORK_TF = (KIT / "terraform" / "casework.tf").read_text(encoding="utf-8")
assert re.search(r"casework_service\s*=\s*var\.casework && ", CASEWORK_TF), "local.casework_service no longer needs the switch"
N_CASEWORK = len(re.findall(r"count\s*=\s*(?:var\.casework|local\.casework_service) \? 1 : 0", CASEWORK_TF))
assert N_CASEWORK >= 12, N_CASEWORK
CASEWORK_MODEL = re.search(r"^CASEWORK_MODEL \?= (\S+)$", (KIT / "mk" / "casework.mk").read_text(encoding="utf-8"), re.M).group(1)

NUMBERS = {
    "N_KINDS": str(len(KINDS)), "KINDS": ", ".join(f"<code>{k}</code>" for k in KINDS),
    "UNITS": " and ".join(UNITS), "N_YOU": str(YOU), "LEARNER_ROLES": LEARNER_ROLES,
    "ROLES": ", ".join(f"<code>{r}</code>" for r in ["employee", "leaver"] + ROLES),
    "N_CASEWORK": str(N_CASEWORK), "CASEWORK_MODEL": CASEWORK_MODEL,
}

# ---------------------------------------------------------------- what only a live lane prints
REC = {name: pb.recorded(LESSON, name + ".txt") for name in (
    "desk_queues", "roles_me", "people", "plan_casework", "up_casework", "case_run")}


def bash(label: str, code: str) -> str:
    out = []
    for line in html.escape(code.strip("\n"), quote=False).split("\n"):
        out.append(re.sub(r"(^|\s)(#[^\n'\"]*)$", r'\1<span class="cm">\2</span>', line))
    return ('<div class="cw"><div class="ch-bar"><span>' + html.escape(label) + '</span>'
            '<button class="cp" type="button">copy</button></div><pre tabindex="0">' + "\n".join(out) + "</pre></div>\n")


def expected(label: str, text: str) -> str:
    return ('<div class="cw"><div class="ch-bar"><span>' + html.escape(label) + '</span><span class="ro">read only</span></div>'
            '<pre tabindex="0">' + html.escape(text.strip("\n"), quote=False) + "</pre></div>\n")


def render(text: str) -> str:
    text = text.replace("%%SETUP%%", setup_section())
    text = re.sub(r"<!--BASH (.*?)-->\n(.*?)\n<!--/BASH-->", lambda m: bash(m.group(1).strip(), m.group(2)), text, flags=re.S)
    text = re.sub(r"<!--EXPECT (.*?)-->\n(.*?)\n<!--/EXPECT-->", lambda m: expected(m.group(1).strip(), m.group(2)), text, flags=re.S)
    text = re.sub(r"%%REC_(\w+)%%", lambda m: expected(f"output - {m.group(1).lower().replace('_', ' ')} (the author's run)",
                                                       REC[m.group(1).lower()]), text)
    text = filler(EXCERPTS)(text)
    for k, v in NUMBERS.items():
        text = text.replace(f"%%{k}%%", v)
    assert "%%" not in text, re.findall(r"%%\w+%%", text)
    return text


finish(LESSON, title, EXTRA_CSS, "".join(render(p) for p in PARTS))
