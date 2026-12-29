"""Offline: uv run --with jsonschema python -B tests/test_panels.py"""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

PUBLIC = Path(__file__).resolve().parents[1] / "public"


def read(name):
    return json.loads((PUBLIC / name).read_text(encoding="utf-8"))


def validator(name):
    schema = read(f"schemas/{name}-v2.schema.json")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


PLUGIN, OPTIONS = validator("plugin"), validator("options")
LABEL = ["计数", "Count"]
COLUMN = {"key": "name", "label": LABEL}
COMMAND = {"kind": "command", "label": LABEL, "action": "refresh", "confirm": LABEL}


def example():
    return dict(
        read("schemas/plugin-v2.example.json"),
        id="count-demo",
        name="Counter",
        adapter="panel",
        capabilities=["panel.read", "panel.action"],
        settings={"schema": 2, "control": "panel"},
        ui={
            "schema": 2,
            "icon": "puzzle",
            "surfaces": {"settings": "panel"},
            "panel": {"api": 1, "blocks": [COMMAND]},
        },
    )


class PanelSchemas(unittest.TestCase):
    def test_documented_example(self):
        doc = (PUBLIC.parent / "PANEL-V2.md").read_text(encoding="utf-8")
        PLUGIN.validate(json.loads(doc.split("```json\n", 1)[1].split("\n```", 1)[0]))

    def test_published_and_panel_forms_of_the_six_adapters(self):
        blocks = {
            "tailnet": [
                {"kind": "copy", "value": "dns", "label": LABEL},
                {"kind": "peers", "actions": ["ping", "bridge"]},
                {"kind": "login", "label": LABEL},
                {"kind": "actions", "actions": ["connect", "disconnect", "logout"]},
                {"kind": "secret", "label": LABEL},
                {"kind": "port", "label": LABEL},
            ],
            "magic-packet": [],
            "proxy": [{"kind": "sections"}],
            "terminal-handoff": [{"kind": "association", "label": LABEL}],
            "remote-desktop": [{"kind": "open", "label": LABEL}],
            "transfer": [{"kind": "service", "hint": LABEL}],
        }
        for data in read("plugins-v2.json")["plugins"]:
            with self.subTest(plugin=data["id"]):
                PLUGIN.validate(data)
                adapter = data["adapter"]
                if adapter not in blocks:
                    continue
                data["ui"].pop("panel", None)
                PLUGIN.validate(data)
                panel = data["ui"]["panel"] = {
                    "api": 1,
                    "blocks": blocks[adapter].copy(),
                }
                panel["blocks"].append(
                    {"kind": "metric", "label": LABEL, "source": "count", "copy": True}
                )
                if adapter == "tailnet":
                    panel["managed"] = [
                        {"kind": "peers"},
                        {"kind": "login", "label": LABEL},
                    ]
                if adapter == "magic-packet":
                    panel["managed"] = [{"kind": "delivery"}]
                PLUGIN.validate(data)
                wrong_icon = "layers" if adapter != "tailnet" else "network"
                self.assertFalse(
                    PLUGIN.is_valid(dict(data, ui=dict(data["ui"], icon=wrong_icon)))
                )
                panel["blocks"].append(COMMAND)
                self.assertFalse(PLUGIN.is_valid(data))
                panel["blocks"].pop()
                panel["managed"] = [{"kind": "peers", "actions": ["ping"]}]
                self.assertFalse(PLUGIN.is_valid(data))

    def test_adapter_contract_and_command_permission(self):
        data = example()
        PLUGIN.validate(data)
        ui = data["ui"]
        no_panel = {k: v for k, v in ui.items() if k != "panel"}
        for change in [
            {"id": "localsend"},
            {"id": "managed"},
            {"id": "com9"},
            {"id": "lpt1"},
            {"license": "community"},
            {"target": "server"},
            {"management": ["local", "managed"]},
            {"execution": "ming-agent"},
            {"ui": no_panel},
            {"ui": dict(ui, icon="terminal")},
            {"ui": dict(ui, surfaces={})},
            {"capabilities": ["panel.read"]},
            {"capabilities": ["panel.action"]},
            {"capabilities": ["panel.read", "panel.action", "tcp.forward"]},
        ]:
            with self.subTest(change=change):
                self.assertFalse(PLUGIN.is_valid(dict(data, **change)))
        data["capabilities"] = ["panel.read"]
        ui["panel"]["blocks"] = []
        PLUGIN.validate(data)

    def test_blocks(self):
        data = example()
        panel = data["ui"]["panel"]
        panel.update(intro=LABEL, disableNote=LABEL, removeNote=LABEL, tabs=[COLUMN])
        panel["managed"] = [{"kind": "note", "label": LABEL, "tone": "warning"}]
        panel["fields"] = [
            {
                "type": "switch",
                "key": "show",
                "label": LABEL,
                "default": True,
                "restartRequired": True,
            }
        ]
        panel["blocks"] = [
            {"kind": "heading", "label": LABEL, "tab": "name"},
            {"kind": "form", "keys": ["show"]},
            {
                "kind": "metric",
                "label": LABEL,
                "source": "count",
                "copy": True,
                "when": {"key": "show", "equals": True},
            },
            {"kind": "progress", "label": LABEL, "source": "percent"},
            {"kind": "table", "label": LABEL, "source": "rows", "columns": [COLUMN]},
            {"kind": "list", "label": LABEL, "source": "rows", "columns": [COLUMN]},
            COMMAND,
        ]
        PLUGIN.validate(data)
        for block in [
            {"kind": "unknown"},
            {"kind": "note", "label": LABEL, "tone": "red"},
            {"kind": "progress", "source": "count"},
            {"kind": "metric", "label": LABEL},
            {"kind": "table", "label": LABEL, "source": "rows", "columns": []},
            {"kind": "list", "label": LABEL, "source": "rows", "columns": [COLUMN] * 7},
            {"kind": "form", "keys": ["show"] * 2},
            {"kind": "service"},
            {"kind": "command", "label": LABEL, "action": "refresh"},
            dict(COMMAND, action="x.y"),
            dict(COMMAND, when={"key": "show"}),
            dict(COMMAND, confirm=["bad"]),
            dict(COMMAND, label=["a\n", "bad"]),
            dict(COMMAND, script="bad"),
        ]:
            with self.subTest(block=block):
                panel["blocks"].append(block)
                self.assertFalse(PLUGIN.is_valid(data))
                panel["blocks"].pop()
        for change in [
            {"api": 2},
            {"managed": [COMMAND]},
            {"managed": [{"kind": "form"}]},
            {"managed": [{"kind": "note", "label": LABEL, "tab": "main"}]},
            {
                "managed": [
                    {
                        "kind": "note",
                        "label": LABEL,
                        "when": {"key": "enabled", "equals": True},
                    }
                ]
            },
            {"tabs": [COLUMN] * 7},
            {"blocks": [COMMAND] * 33},
            {"intro": ["", "bad"]},
            {"url": "bad"},
        ]:
            with self.subTest(change=list(change)):
                invalid = deepcopy(data)
                invalid["ui"]["panel"].update(change)
                self.assertFalse(PLUGIN.is_valid(invalid))

    def test_fields(self):
        data = example()
        panel = data["ui"]["panel"]
        panel["blocks"] = [{"kind": "form"}]
        common = {"label": LABEL, "restartRequired": True}
        fields = panel["fields"] = [
            dict(
                common,
                key="title",
                type="text",
                maxLength=256,
                default="",
                placeholder=LABEL,
            ),
            dict(
                common,
                key="lines",
                type="textarea",
                maxLength=2048,
                default="one\ntwo",
                hint=LABEL,
                required=True,
            ),
            dict(
                common,
                key="count",
                type="number",
                min=-10,
                max=10,
                default=0,
            ),
            dict(
                common,
                key="mode",
                type="select",
                options=[{"value": x, "label": LABEL} for x in "ab"],
                default="a",
            ),
            dict(common, key="enabled", type="switch", default=False),
        ]
        PLUGIN.validate(data)
        for i, change in [
            (0, {"key": "Bad"}),
            (0, {"maxLength": 257}),
            (1, {"default": ""}),
            (1, {"maxLength": 2049}),
            (2, {"default": True}),
            (2, {"min": -(2**31) - 1}),
            (2, {"max": None}),
            (3, {"options": [{"value": "a", "label": LABEL}]}),
            (3, {"default": 1}),
            (4, {"default": 1}),
            (4, {"maxLength": 8}),
            (4, {"restartRequired": "no"}),
            (4, {"restartRequired": False}),
            (4, {"required": True}),
        ]:
            with self.subTest(i=i, change=change):
                old = fields[i]
                fields[i] = dict(old, **change)
                self.assertFalse(PLUGIN.is_valid(data))
                fields[i] = old
        panel["fields"] = [dict(fields[4], key=f"k{i}") for i in range(25)]
        self.assertFalse(PLUGIN.is_valid(data))

    def test_options(self):
        old = {
            "schema": 2,
            "enabled": True,
            "revision": "ae58b814-9870-485a-b0bf-54fb82c6736a",
            "port": 0,
            "agent": "",
            "assigned": {},
        }
        OPTIONS.validate(old)
        new = dict(
            old,
            version="2.1.0",
            previous="2.0.0",
            values={"limit": -4, "lines": "a\nb", "active": True},
        )
        OPTIONS.validate(new)
        transfer = dict(new, auto_accept=False, transfer_alias="工作室 Mac")
        OPTIONS.validate(transfer)
        for change in [
            {"version": "latest"},
            {"previous": "1.0"},
            {"transfer_alias": " name"},
            {"transfer_alias": "a" * 65},
            {"transfer_alias": "bad\u202e"},
            {"values": {"a.b": 0}},
            {"values": {"option": []}},
            {"values": {"size": 2**31}},
            {"values": {"x": "a" * 2049}},
            {"values": {"authKey": "bad"}},
            {"values": {f"k{i}": i for i in range(25)}},
        ]:
            with self.subTest(change=list(change)):
                self.assertFalse(OPTIONS.is_valid(dict(transfer, **change)))
        self.assertFalse(OPTIONS.is_valid(dict(new, transfer_alias="Desk")))


if __name__ == "__main__":
    unittest.main()
