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


WORKER = {"runtime": "process", "protocol": "ming.plugin.v2", "version": "2.10.0"}
NSH = {"runtime": "nsh", "api": "1.0"}


def component_example(**parts):
    data = dict(example(), id="counter", version="2.10.0")
    data["ui"]["panel"].update(api=2, components={"schema": 1, **parts})
    if "worker" not in parts:
        data.update(runtime="nsh", capabilities=["panel.read"])
        data["ui"]["panel"]["blocks"] = []
    return data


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

    def test_component_modes_and_legacy_runtime(self):
        PLUGIN.validate(component_example(worker=WORKER))
        PLUGIN.validate(component_example(worker=WORKER, ui=NSH))
        PLUGIN.validate(component_example(worker=dict(WORKER, version="2.9.0"), ui=NSH))
        PLUGIN.validate(component_example(ui=NSH))
        legacy = read("schemas/plugin-v2.example.json")
        legacy["ui"].pop("panel", None)
        PLUGIN.validate(legacy)
        self.assertFalse(PLUGIN.is_valid(dict(legacy, runtime="nsh")))
        data = example()
        self.assertFalse(PLUGIN.is_valid(dict(data, runtime="nsh")))
        data["ui"]["panel"]["components"] = {"schema": 1, "worker": WORKER}
        self.assertFalse(PLUGIN.is_valid(data))

    def test_strict_components(self):
        data = component_example(worker=WORKER, ui=NSH)
        panel = data["ui"]["panel"]
        parts = panel.pop("components")
        self.assertFalse(PLUGIN.is_valid(data))
        for bad in [
            None,
            {},
            {"schema": 1},
            {"worker": WORKER},
            dict(parts, schema=True),
            dict(parts, schema=2),
            dict(parts, web=[]),
            dict(parts, worker=None),
            dict(parts, worker={}),
            dict(parts, worker=dict(WORKER, path="binary")),
            dict(parts, worker=dict(WORKER, runtime="rutis")),
            dict(parts, worker=dict(WORKER, protocol="ming.plugin.v1")),
            dict(parts, worker=dict(WORKER, version="2.09.0")),
            dict(parts, worker=dict(WORKER, version="2.10.0-beta")),
            dict(parts, ui=None),
            dict(parts, ui={}),
            dict(parts, ui=dict(NSH, extra=True)),
            dict(parts, ui=dict(NSH, api=1.0)),
            dict(parts, ui=dict(NSH, runtime="process")),
        ]:
            with self.subTest(components=bad):
                panel["components"] = bad
                self.assertFalse(PLUGIN.is_valid(data))
        panel["components"] = parts
        self.assertFalse(PLUGIN.is_valid(dict(data, runtime="nsh")))
        panel["api"] = 3
        self.assertFalse(PLUGIN.is_valid(data))

    def test_ui_only_is_read_only_and_requires_platforms(self):
        data = component_example(ui=NSH)
        for change in [
            {"runtime": "rutis"},
            {"execution": "ming-agent"},
            {"target": "server"},
            {"capabilities": ["panel.read", "panel.action"]},
            {"platforms": []},
        ]:
            with self.subTest(change=change):
                self.assertFalse(PLUGIN.is_valid(dict(data, **change)))
        data["ui"]["panel"]["blocks"].append(COMMAND)
        self.assertFalse(PLUGIN.is_valid(data))
        transfer = read("schemas/plugin-v2.example.json")
        transfer["runtime"] = "nsh"
        transfer["ui"]["panel"] = component_example(ui=NSH)["ui"]["panel"]
        self.assertFalse(PLUGIN.is_valid(transfer))

    def test_ui_identity_and_build_limits(self):
        for data in [
            component_example(ui=NSH),
            component_example(worker=WORKER, ui=NSH),
        ]:
            for pid in ["nekoterminal", "wol", "count-demo"]:
                with self.subTest(pid=pid):
                    self.assertFalse(PLUGIN.is_valid(dict(data, id=pid)))
            for version in ["0.0.0", "1000000.0.0", "1.1000.0", "1.0.1000", "01.0.0"]:
                with self.subTest(version=version):
                    self.assertFalse(PLUGIN.is_valid(dict(data, version=version)))
        for version in ["0.0.1", "999999.999.999"]:
            PLUGIN.validate(dict(component_example(ui=NSH), version=version))
        worker = dict(WORKER, version="1.1000.0")
        PLUGIN.validate(
            dict(
                component_example(worker=worker),
                id="count-demo",
                version=worker["version"],
            )
        )

    def test_components_with_server_web_and_local_ui(self):
        catalog = {m["id"]: m for m in read("plugins-v2.json")["plugins"]}
        for pid in ("wol", "tailscale", "neko-terminal"):
            data = catalog[pid]
            parts = {"schema": 1, "worker": dict(WORKER, version=data["version"])}
            panel = data["ui"]["panel"] = {"api": 2, "components": parts, "blocks": []}
            if pid != "neko-terminal":
                panel["web"] = [{"kind": "future", "options": {"key": "port"}}]
            PLUGIN.validate(data)
            parts["ui"] = NSH
            if pid == "wol":
                self.assertFalse(PLUGIN.is_valid(data))
                continue
            PLUGIN.validate(data)
            panel["web"] = (
                [{"kind": "future"}] if pid == "neko-terminal" else [{"kind": 1}]
            )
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
