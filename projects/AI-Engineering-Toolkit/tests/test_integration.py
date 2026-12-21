"""S01 to S10. An isolated local workflow and synthetic case regressions."""

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree

from modules.audit import EventLog, register_evidence, summarize, verify_evidence
from modules.budget import Budget
from modules.call_guard import CallGuard, Policy
from modules.environment import check_path, classify_error
from modules.lifecycle import Lifecycle
from modules.preflight import REQUIRED, preflight
from test_preflight import check, task


REPO = Path(__file__).resolve().parents[1]
PRODUCT = REPO / "Taskbook-Templates"
STANDARD = REPO / "Taskbook-Standard"
STEM = "AI Agent 工程任务书编写规范 V1.0"
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.log = EventLog(self.root / "events.jsonl")

    def test_s01_normal_local_workflow_and_audit(self):
        payload = self.root / "样本.txt"
        payload.write_text("input", encoding="utf-8")
        self.assertTrue(check(self.root, task("T", inputs=[{"path": payload.name}]), emit=self.log.emit)["ok"])
        manager = Budget("T", limits={"tokens": 6}, emit=self.log.emit)
        guard = CallGuard("T", emit=self.log.emit)
        lifecycle = Lifecycle.create(self.root / "state.json", "T", "1", {"read": True}, emit=self.log.emit)
        lifecycle.transition("RUNNING")
        with manager.lease("main", {"tokens": 1}) as lease:
            self.assertTrue(lease.ok)
            result = guard.run("read", {"name": payload.name}, lambda: payload.read_text(encoding="utf-8"))
            self.assertEqual(result["value"], "input")
            manager.settle(lease.lease_id, {"tokens": 1})
        evidence = register_evidence("E1", payload, source_grade="synthetic", source="S01 fixture")
        self.assertEqual(verify_evidence(evidence)["status"], "PASS")
        lifecycle.record("read", "PASS", evidence=[evidence["evidence_id"]])
        lifecycle.checkpoint(budget=manager.snapshot(), phase="local_test")
        self.assertTrue(lifecycle.transition("COMPLETED")["ok"])
        self.assertEqual(summarize(self.log.events)["counts"]["FAIL"], 0)
        self.assertEqual(lifecycle.handoff()["budget"]["totals"]["tokens"], "1")

    def test_s02_missing_required_file_does_not_block_independent_task(self):
        result = check(self.root, task("missing", inputs=[{"path": "absent.txt"}]),
                       task("depends", dependencies=["missing"]), task("independent"))
        self.assertEqual(result["ready"], ["independent"])
        self.assertIn("input_unavailable:absent.txt", result["tasks"]["missing"]["reasons"])
        self.assertEqual(result["tasks"]["depends"]["status"], "BLOCKED")
        life = Lifecycle.create(self.root / "task.json", "S02", "1", {"blocked": True, "independent": True})
        life.transition("RUNNING")
        life.record("blocked", "BLOCKED", reason="missing fixture")
        self.assertTrue(life.record("independent", "PASS", evidence=["e1"])["ok"])
        self.assertFalse(life.transition("COMPLETED")["ok"])

    def test_s03_case_a_276_attempts_are_intercepted(self):
        invocations = []
        guard = CallGuard("S03", Policy(consecutive=4, window_limit=8), clock=lambda: 10.0,
                          emit=self.log.emit)
        result = [guard.run("listdir", {"path": "synthetic"}, lambda: invocations.append("called"))
                  for _ in range(276)]
        self.assertEqual(len(invocations), 4)
        self.assertEqual(sum(not item["executed"] for item in result), 272)
        self.assertEqual(result[4]["reason"], "repetition_limit")
        self.assertEqual(result[-1]["reason"], "circuit_open")
        self.assertTrue(any(event["action"] == "repetition_warning" for event in self.log.events))

    def test_s04_real_unicode_path_and_synthetic_damaged_input(self):
        sample = self.root / "中文 文件.txt"
        sample.write_text("合成数据", encoding="utf-8")
        self.assertTrue(check_path(next(self.root.glob("中文*")))["ok"])
        broken = self.root / "中� 文.txt"
        self.assertFalse(check_path(broken)["ok"])
        guard = CallGuard("S04")

        def bad_path():
            broken.read_bytes()

        self.assertTrue(guard.run("read", {"path": str(broken)}, bad_path)["executed"])
        self.assertFalse(guard.run("read", {"path": str(broken)}, self.fail)["executed"])

    def test_s05_synthetic_gateway_parameter_refusal(self):
        calls = []

        def reject():
            calls.append("called")
            raise RuntimeError("max_tokens must be at most 65536")

        result = classify_error(RuntimeError("max_tokens must be at most 65536"))
        self.assertEqual(result["category"], "deterministic")
        guard = CallGuard("S05")
        first = guard.run("invoke_model", {"max_tokens": 65537}, reject)
        second = guard.run("invoke_model", {"max_tokens": 65537}, reject)
        self.assertEqual(first["reason"], "deterministic")
        self.assertEqual(second["reason"], "deterministic_error")
        self.assertEqual(calls, ["called"])

    def test_s06_budget_slot_recovery_with_unknown_actual_cost(self):
        budget = Budget("S06", limits={"tokens": 2, "cost_usd": "0.05"}, emit=self.log.emit)
        with self.assertRaises(RuntimeError):
            with budget.lease("sub", {"tokens": 1, "cost_usd": "0.03"}) as active:
                self.assertTrue(active.ok)
                self.assertEqual(budget.acquire("other", {"tokens": 2, "cost_usd": "0.01"}).reason, "no_slot")
                raise RuntimeError("fixture only")
        self.assertEqual(budget.snapshot()["active_slots"], 0)
        self.assertEqual(budget.snapshot()["totals"]["cost_usd"], "UNKNOWN")
        limited = Budget("S06", limits={"tokens": 1})
        first = limited.acquire("main", {"tokens": 1})
        limited.settle(first.lease_id, {"tokens": 1})
        self.assertFalse(limited.acquire("main", {"tokens": 1}).ok)

    def test_s07_interruption_and_idempotent_resume(self):
        path = self.root / "task.json"
        life = Lifecycle.create(path, "S07", "1", {"first": True, "pending": True})
        life.transition("RUNNING")
        life.record("first", "PASS", evidence=["E1"])
        life.checkpoint(next_steps=["run pending test"], phase="first-step")
        life.transition("INTERRUPTED", reason="synthesized service busy")
        restored = Lifecycle.load(path, "S07", "1")
        restored.resume()
        self.assertEqual(restored.resume()["reason"], "already_in_state")
        self.assertEqual(restored.handoff()["pending"], ["pending"])
        self.assertEqual(restored.handoff()["completed"], ["first"])
        self.assertEqual(restored.transition("COMPLETED")["reason"], "acceptance_incomplete")

    def test_s08_injected_low_ram_stops_new_work_and_saves(self):
        budget = Budget("S08", limits={}, resource_minimums={"available_mib": 900}, emit=self.log.emit)
        path = self.root / "task.json"
        life = Lifecycle.create(path, "S08", "1", {"new": True})
        life.transition("RUNNING")
        self.assertTrue(budget.update_resources({"available_mib": 1600})["ok"])
        self.assertFalse(budget.update_resources({"available_mib": 461})["ok"])
        denied = budget.acquire("main", {})
        self.assertEqual(denied.reason, "resource_below_threshold:available_mib")
        life.transition("CLOSING", reason=denied.reason)
        life.record("new", "BLOCKED", reason=denied.reason)
        life.checkpoint(budget=budget.snapshot(), risks=[denied.reason])
        reread = Lifecycle.load(path, "S08", "1")
        self.assertEqual(reread.handoff()["blocked"], ["new"])
        self.assertEqual(reread.handoff()["budget"]["resource_block"], denied.reason)

    def test_s09_persist_only_redacted_event(self):
        raw = "Authorization: Bearer ExampleDemo-Fake\naccess_token=example-token-123"
        self.log.emit("S09", "fixture", "PASS", text=raw, user_id="example-person",
                      path=r"C:\Users\Example Folder\run.log")
        saved = self.log.path.read_text(encoding="utf-8")
        for sensitive in ("ExampleDemo-Fake", "example-token-123", "example-person", "Example Folder"):
            self.assertNotIn(sensitive, saved)
        self.assertIn("[REDACTED]", saved)


class ProductTests(unittest.TestCase):
    def test_s10_template_fields_examples_and_actual_cli_entry(self):
        metadata = [json.loads(file.read_text(encoding="utf-8")) for file in sorted(PRODUCT.glob("0*.json"))]
        self.assertEqual(len(metadata), 8)
        self.assertEqual({model["template_id"] for model in metadata}, {f"TB-{i:02}" for i in range(1, 9)})
        self.assertEqual(len({model["category"] for model in metadata}), 8)
        for model in metadata:
            with self.subTest(template=model["template_id"]):
                self.assertEqual(model["schema_version"], "2.0")
                self.assertEqual(model["template_version"], "2.0")
                required = {item["name"]: item for item in model["required_variables"]}
                optional = {item["name"]: item for item in model["optional_variables"]}
                self.assertTrue(REQUIRED.keys() <= required.keys())
                self.assertFalse(required.keys() & optional.keys())
                levels = model["task_level"]
                self.assertEqual(model["deadline_required_for"], [x for x in levels if x in ("T3","T4")])
                if "T1" in levels:
                    self.assertEqual(optional["stop_conditions"]["required_for"], ["T2","T3","T4"])
                    self.assertEqual(set(model["short_form_fields"]), {"objective","permissions","outputs","acceptance"})
                else:
                    self.assertNotIn("short_form_fields",model)
                    self.assertIn("stop_conditions", required)
                self.assertTrue(model["acceptance_requirements"])
                self.assertTrue(set(model["task_level"]) <= {"T1", "T2", "T3", "T4"})
                body = (PRODUCT / model["body_path"]).read_text(encoding="utf-8")
                fields = re.findall(r"\{\{([a-z_]+)\}\}", body)
                self.assertIn(model["usage"], body)
                self.assertNotIn("全部字段均须填写", body)
                self.assertNotIn("停止条件（可选）", body)
                self.assertEqual(sorted(fields), sorted(required.keys() | optional.keys()))
                for variable in list(required.values()) + list(optional.values()):
                    self.assertTrue(variable["description"])
                    self.assertIn(variable["type"], {"string", "list", "object"})
        examples = list((PRODUCT / "examples").glob("*.json"))
        self.assertEqual({file.name[:2] for file in examples}, {"t1", "t2", "t3", "t4"})
        for example in examples:
            with self.subTest(example=example.name):
                data = example.read_text(encoding="utf-8")
                body = example.with_suffix(".md").read_text(encoding="utf-8")
                self.assertNotIn("{{", body)
                fence = chr(96) * 3
                embedded = body.split(fence + "json\n", 1)[1].split(fence, 1)[0]
                self.assertEqual(json.loads(data), json.loads(embedded))
                label = re.search(r"TB-\d{2}", body).group()
                model = next(item for item in metadata if item["template_id"] == label)
                self.assertIn(example.name[:2].upper(), model["task_level"])
                for entry in json.loads(data)["tasks"]:
                    self.assertTrue(all(variable["name"] in entry for variable in model["required_variables"]))
                run = subprocess.run([sys.executable, "-B", "-m", "modules", "preflight",
                                      str(example), "--root", str(REPO)], cwd=REPO, capture_output=True,
                                     encoding="utf-8", timeout=15)
                self.assertEqual(run.returncode, 1, run.stderr)
                report = json.loads(run.stdout)
                self.assertFalse(report["execution_allowed"])
                for item in report["tasks"].values():
                    self.assertEqual(item["structure"]["status"], "PASS")
                    self.assertEqual(item["authorization"]["status"], "BLOCKED")
                self.assertTrue(json.loads(run.stdout)["ok"])

    def test_standard_word_text_matches_markdown_and_has_navigation(self):
        markdown = (STANDARD / (STEM + ".md")).read_text(encoding="utf-8-sig")
        lines = markdown.splitlines()
        self.assertEqual([int(value) for value in re.findall(r"(?m)^## (\d+)\.", markdown)], list(range(1, 18)))
        contract = next(line[1:-1] for line in lines if line.startswith(chr(96) + '{"schema_version":'))
        self.assertTrue(preflight(json.loads(contract), root=REPO)["ok"])
        expected = []
        for line in (line.replace(chr(96), "") for line in lines if line.strip()):
            if line.startswith("|"):
                cells = [item.strip() for item in line.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    expected.extend(cells)
            else:
                expected.append(re.sub(r"^(?:#{1,2} |- )", "", line))
        with ZipFile(STANDARD / (STEM + ".docx")) as package:
            document = ElementTree.fromstring(package.read("word/document.xml"))
            actual = ["".join(item.text or "" for item in para.findall("./w:r/w:t", NS))
                      for para in document.findall(".//w:p", NS)]
            self.assertEqual([item for item in actual if item and item != "目录"], expected)
            self.assertEqual(len(document.findall(".//w:hyperlink", NS)), 17)
            self.assertIn(b'PAGE', package.read("word/footer1.xml"))
            self.assertFalse(any("vbaProject" in name for name in package.namelist()))
            self.assertFalse(any(b'TargetMode="External"' in package.read(name) for name in package.namelist()
                                 if name.endswith(".rels")))

class CandidateV2Tests(unittest.TestCase):
    """Read-only V2 tests. No temporary-directory cleanup or production grants."""
    def examples(self):
        for path in sorted((PRODUCT / "examples").glob("*.json")):
            yield path, json.loads(path.read_text("utf8"))

    def test_AT13_controls(self):
        from modules import execution_entry, lifecycle, budget, audit, authorization, environment
        standard = next(STANDARD.glob("*规范 V2.0.md")).read_text("utf8")
        for i, fn in enumerate([execution_entry.admit, authorization.bind_action,
                                budget.Window, lifecycle.require_step, audit.OperationJournal,
                                execution_entry.execute], 1):
            self.assertIn("AC%02d" % i, standard)
            self.assertIn(fn.__name__, standard)
            self.assertTrue(callable(fn))

    def test_AT14_levels(self):
        from modules.preflight import validate_v2
        samples = list(self.examples())
        self.assertEqual(len(samples), 4)
        for i, (path, doc) in enumerate(samples):
            self.assertEqual(json.loads(path.with_suffix(".md").read_text("utf8").split("```json")[1].split("```")[0]), doc)
            task = validate_v2(doc, root=REPO)
            self.assertEqual(task["task_level"], "T%d" % (i+1))
            if i:
                del task[["stop_conditions","evidence","independence"][i-1]]
                with self.assertRaises(ValueError):
                    validate_v2(doc, root=REPO)

    def test_AT15_pairs(self):
        paths = sorted(PRODUCT.glob("0*.json"))
        self.assertEqual(len(paths), 8)
        for path in paths:
            template = json.loads(path.read_text("utf8"))
            body = path.with_suffix(".md").read_text("utf8")
            self.assertEqual(path.with_suffix(".md").name, template["body_path"])
            self.assertEqual(set(template["contract_rules"]), {"objective","permissions","budget","acceptance"})
            for key, rule in template["contract_rules"].items():
                self.assertIn(rule + "\n\n{{" + key + "}}", body)
            for field in template["required_variables"] + template["optional_variables"]:
                self.assertIn("{{" + field["name"] + "}}", body)
                self.assertIn(field["description"], body)
            for check in template["acceptance_requirements"]:
                self.assertIn(check, body)

    def test_AT16_instances(self):
        from modules.preflight import validate_v2
        samples = dict((d["tasks"][0]["task_level"], d) for _, d in self.examples())
        for path in sorted(PRODUCT.glob("0*.json")):
            template = json.loads(path.read_text("utf8"))
            doc = json.loads(json.dumps(samples[template["task_level"][0]]))
            task = doc["tasks"][0]
            task["objective"] = template["description"]
            task["acceptance"] = template["acceptance_requirements"]
            for field in template["required_variables"]:
                task.setdefault(field["name"], field["description"])
            validate_v2(doc, root=REPO)
            del task["permissions"]
            with self.assertRaises((ValueError, KeyError)):
                validate_v2(doc, root=REPO)

    @unittest.skipUnless((REPO / "历史版本/AET_V0.321.zip").is_file(),
                         "historical archive AET_V0.321.zip not included in public edition")
    def test_AT17_legacy(self):
        from modules.preflight import validate_v2
        with ZipFile(REPO / "历史版本/AET_V0.321.zip") as z:
            for path, doc in self.examples():
                old = json.loads(z.read(REPO.name + "/" + path.relative_to(REPO).as_posix()))
                with self.assertRaises(ValueError):
                    validate_v2(old, root=REPO)
                self.assertTrue(doc["simulation_only"])
                self.assertEqual(doc["authorization"], {"status":"EXTERNAL_REQUIRED"})
                tasks = doc["tasks"] + doc.get("reference_plan", [])
                self.assertEqual(len(old["tasks"]), len(tasks))
                for a,b in zip(old["tasks"], tasks):
                    for key in ("task_id","permissions","budget","constraints","acceptance","recovery","outputs"):
                        self.assertEqual(a[key], b[key])
                validate_v2(doc, root=REPO)

    def test_AT18_invalid(self):
        from modules.preflight import validate_v2
        for name,value in [("authorization",{"status":"ACTIVE"}), ("budget",{"duration_minutes":1,"closing_minutes":5}),
                           ("constraints",[{"key":"x","operator":"?","scope":"a","value":1}])]:
            _, doc = next(self.examples())
            (doc if name == "authorization" else doc["tasks"][0])[name] = value
            with self.assertRaises(ValueError):
                validate_v2(doc, root=REPO)

    def test_AT06_07_settlement(self):
        from modules.budget import Window
        window = Window(dict(effective_at=10, deadline=70, budget_limit=60),
                        dict(duration_minutes=1, closing_minutes=0.1), 11)
        lease = window.reserve([],0,11)
        self.assertEqual(window.settle(lease,13)["elapsed"],3)
        with self.assertRaises(ValueError):
            window.settle(lease,15)
        for tick in [9,64,70,90]:
            with self.assertRaises(ValueError):
                window.check(tick)


class Fix01ContractTests(unittest.TestCase):
    def example(self, level=1):
        path = next((PRODUCT / "examples").glob("t%d-*.json" % level))
        return json.loads(path.read_bytes())

    def test_FT01_02_simulation_required_and_boolean(self):
        from modules.preflight import validate_v2, bound_preflight
        for value in (None, "false", 0, 1, [], {}):
            doc = self.example()
            if value is None:
                del doc["simulation_only"]
            else:
                doc["simulation_only"] = value
            with self.assertRaises(ValueError):
                validate_v2(doc, root=REPO)
            with self.assertRaises(ValueError):
                bound_preflight(doc, root=REPO, binding={}, now=100)
            self.assertFalse(preflight(doc,root=REPO)["ok"])

    def test_FT20_21_risk(self):
        from modules.preflight import validate_v2
        doc = self.example()
        doc["tasks"][0]["original_level"] = "T4"
        with self.assertRaisesRegex(ValueError, "downgrade"):
            validate_v2(doc,root=REPO)
        for key in ("ownership","conflict_policy","evidence"):
            for level in (3,4):
                doc = self.example(level)
                del doc["tasks"][0][key]
                with self.assertRaisesRegex(ValueError, key):
                    validate_v2(doc, root=REPO)

    def test_FT22_23_all_templates(self):
        from modules.preflight import instantiate_v2
        import copy
        paths = sorted(PRODUCT.glob("0*.json"))
        self.assertEqual(len(paths),8)
        for path in paths:
            model = json.loads(path.read_bytes())
            body = path.with_suffix(".md").read_text("utf8")
            for level in model["task_level"]:
                doc = self.example(int(level[-1]))
                task = doc["tasks"][0]
                task["extension"] = {"trace":["kept"]}
                for item in model["required_variables"]:
                    task.setdefault(item["name"], item["description"])
                task["objective"] = model["description"]
                task["acceptance"] = model["acceptance_requirements"]
                original = copy.deepcopy(doc)
                result = instantiate_v2(model,doc,root=REPO)
                self.assertEqual(result,original)
                self.assertIsNot(result["tasks"][0], task)
                for risk,keys in model["risk_requirements"].items():
                    for key in keys:
                        self.assertIn("{{"+key+"}}", body)
                        if level >= risk:
                            bad = copy.deepcopy(doc)
                            del bad["tasks"][0][key]
                            with self.assertRaises(ValueError):
                                instantiate_v2(model,bad,root=REPO)
                specialist = model["required_variables"][11]["name"]
                del task[specialist]
                with self.assertRaises((ValueError,KeyError)):
                    instantiate_v2(model,doc,root=REPO)

    def test_FT24_examples(self):
        from modules.preflight import instantiate_v2, bound_preflight
        for level,num in enumerate([1,4,5,6],1):
            doc = self.example(level)
            model = json.loads(next(PRODUCT.glob("%02d-*.json"%num)).read_bytes())
            self.assertEqual(instantiate_v2(model,doc,root=REPO),doc)
            with self.assertRaisesRegex(ValueError, "simulation_or_unknown"):
                bound_preflight(doc,root=REPO,binding={},now=10)

    def test_FT07_readonly_identity(self):
        from modules.environment import exact_path, verify_open_file
        target = exact_path(REPO, "STATE.md")
        with target.open("rb") as f:
            self.assertEqual(verify_open_file(f,target)[1],target.stat().st_ino)
            with self.assertRaises(ValueError):
                verify_open_file(f,REPO/"README.md")
        for path in ("../STATE.md","./STATE.md","STATE.md:stream","CON","STATE.md.","sub//file"):
            with self.assertRaises(ValueError):
                exact_path(REPO,path)


class Fix01MemoryTests(unittest.TestCase):
    """Virtual files, clock and host attestations. No Windows enforcement claim."""
    def setUp(self):
        import os
        from contextlib import ExitStack
        from types import SimpleNamespace
        from unittest.mock import patch
        from modules import execution_entry as entry
        from modules.audit import OperationJournal
        from modules.authorization import record_digest
        self.entry = entry
        self.clock = 110
        self.fault = None
        self.root = root = entry.SANDBOX / "case-memory-only"
        self.assertFalse(os.path.lexists(root))
        ledger = root / "ledger"
        files = self.files = {root/"source":b"input"}
        dirs = {root,ledger}
        stack = ExitStack()
        self.addCleanup(stack.close)
        stat, resolve, iterdir, read_bytes, original_open = Path.stat, Path.resolve, Path.iterdir, Path.read_bytes, Path.open
        def meta(p,*args,**kwargs):
            if p in dirs:
                return stat(REPO)
            if p in files:
                return stat(REPO/"STATE.md")
            if p.is_relative_to(root):
                raise FileNotFoundError(2, "virtual ENOENT", str(p))
            return stat(p,*args,**kwargs)
        def protected_open(p, mode="r", *args, **kwargs):
            if p.is_relative_to(root) and mode=="rb":
                import io
                if p not in files:
                    raise FileNotFoundError(2, "virtual ENOENT", str(p))
                return io.BytesIO(files[p])
            if p.is_relative_to(root) or any(c in mode for c in "wax+"):
                raise AssertionError("real write or unmodelled virtual file")
            return original_open(p,mode,*args,**kwargs)
        def read(p):
            if p in files:
                return files[p]
            return read_bytes(p)
        def entries(p):
            return iter([x for x in files if x.parent==p]) if p in dirs else iterdir(p)
        def store(journal,path,payload):
            if path in files or path.parent != ledger or self.fault==path.suffix:
                raise OSError("injected audit failure")
            files[path] = journal._encode(payload)
        def write(task_id,action,path,data,before,guard,**kwargs):
            guard()
            kwargs["check_clock"]()
            self.assertTrue(path.parent==root and action=="create" and path not in files)
            files[path] = data
            if self.fault=="deadline":
                self.clock = 160
            return entry.digest(data)
        for target, name, method in [
                (Path,"stat",meta), (Path,"resolve",lambda p,*aa,**kw:p if p.is_relative_to(root) else resolve(p,*aa,**kw)),
                (Path,"open",protected_open),(Path,"iterdir",entries),(Path,"read_bytes",read),
                (OperationJournal,"_store",store),(entry,"guarded_file_call",write),
                (entry,"time",SimpleNamespace(time=lambda:self.clock))]:
            stack.enter_context(patch.object(target,name,method))
        stack.enter_context(patch.dict(os.environ,{}))
        names = ["first","second"]
        self.doc = dict(schema_version="2.0",kind="instance",simulation_only=False,
                        authorization=dict(status="EXTERNAL_REQUIRED"),environment=dict(python_min="3.10"),
                        tasks=[dict(task_id="MEMORY-ONLY",task_level="T1",objective="test",baseline="virtual",
                            inputs=[dict(path="source",required=True)],outputs=names,dependencies=[],
                            permissions=dict(owner="fixture",allow=["create"],deny=["delete","publish","activate"]),
                            constraints=[],budget=dict(duration_minutes=1,closing_minutes=0.1),
                            acceptance=["readback"],recovery=["freeze"],required_resources=["slots"],
                            boundary="virtual only")])
        self.raw = json.dumps(self.doc).encode()
        phases = ["prepare","build"]
        def grant(ref,targets,stages):
            record = dict(task_id="MEMORY-ONLY",taskbook_digest=entry.digest(self.raw),
                authorization_ref="SYNTHETIC-"+ref, effective_at=100,deadline=160,
                allowed_stages=stages,allowed_operations=["create"],allowed_roots=[p.as_posix() for p in targets],
                protected_objects=[(root/"source").as_posix()],budget_limit=60,authorization_state="ACTIVE")
            record["authorization_digest"] = record_digest(record)
            anchor = {k:record[k] for k in ("task_id","authorization_ref","authorization_digest")}
            anchor.update(approval_sha256="1"*64,approval_text_sha256="1"*64)
            return record, anchor
        audit, anchor = grant("audit",[ledger/("%06d.%s"%(i,s)) for i in range(2)
                                      for s in ("intent","result")],phases)
        inputs = {"source":entry.digest(b"input")}
        self.policy = dict(mode="candidate-test",root=str(root),approved_level="T1",original_level="T1",
                           resources_verified=True,resources={"slots":1},owner="fixture",inputs=inputs,
                           steps=[],audit_record=audit,audit_anchor=anchor,revoked=[])
        self.requests = []
        evidence = inputs.copy()
        for i,name in enumerate(names):
            record,anchor = grant(name,[root/name],[phases[i]])
            self.requests.append(dict(operation="create",target=name,text=name,step=i))
            self.policy["steps"].append(dict(operation="create",target=name,record=record,anchor=anchor,
                sha256=entry.digest(name.encode()),stage=phases[i],before=None,evidence=evidence.copy()))
            evidence[name] = entry.digest(name.encode())
        self.pin()

    def pin(self):
        import os
        self.blob = json.dumps(self.policy).encode()
        pin = self.entry.digest(self.blob)
        os.environ["AET_HOST_POLICY_SHA256"] = pin
        os.environ["AET_HOST_TAIL"] = json.dumps(dict(pin=pin,count=0,task="MEMORY-ONLY",head="0"*64))

    def call(self, index=0):
        return self.entry.execute(self.raw,self.blob,self.requests[index])

    def blocked(self, reason, index=0):
        before = self.files.copy()
        outcome = self.call(index)
        self.assertEqual(outcome["status"],"BLOCKED",outcome)
        self.assertIn(reason,outcome["reason"])
        self.assertEqual(before,self.files)

    def first(self):
        import os
        output = self.call()
        self.assertEqual(output["status"],"COMMITTED",output)
        os.environ["AET_HOST_TAIL"] = json.dumps(output["proposed_tail"])
        self.assertFalse(output["external_anchor_updated"])
        self.clock += 5
        return output

    def test_FT03_AT19_end_to_end_memory(self):
        from modules.preflight import instantiate_v2
        template = json.loads((PRODUCT/"01-general.json").read_bytes())
        self.assertEqual(instantiate_v2(template,self.doc,root=self.root),self.doc)
        self.assertEqual(self.first()["result"]["after"],self.entry.digest(self.files[self.root/"first"]))

    def test_FT04_unknown(self):
        self.policy["resources"]["slots"]="UNKNOWN"
        self.pin()
        self.blocked("unknown_resource")

    def test_FT05_06_policy_and_target(self):
        import os
        os.environ["AET_HOST_POLICY_SHA256"]="0"*64
        self.blocked("host_pin")
        self.pin()
        self.requests[0]["target"]="second"
        self.blocked("action_mismatch")
        self.requests[0]["target"]="first"
        self.policy["steps"][0]["record"]["allowed_roots"]=[self.root.as_posix()]
        self.pin()
        self.blocked("nonexact_grant")

    def test_AT02_05_09(self):
        self.policy["steps"][0]["evidence"]={}
        self.pin()
        self.blocked("evidence_missing")
        self.policy["steps"][0]["anchor"]=None
        self.pin()
        self.blocked("anchor_unverified")
        del self.files[self.root/"source"]
        self.blocked("source")

    def test_FT08_replay(self):
        one = self.first()["result"]
        two = self.call(1)
        self.assertEqual(two["status"],"COMMITTED",two)
        self.assertEqual(two["result"]["deadline"],one["deadline"])
        self.assertEqual(two["result"]["elapsed"],one["elapsed"]+5)
        self.blocked("existence_mismatch",1)

    def test_FT09_missing_settlement(self):
        self.first()
        del self.files[self.root/"ledger/000000.result"]
        self.blocked("unsettled_operation",1)

    def test_FT10_stop_and_inflight(self):
        for self.clock in (154,160):
            self.blocked("outside_work_window")
        self.clock=110
        self.fault="deadline"
        result=self.call()
        self.assertEqual(result["status"],"STOPPED_UNKNOWN")
        self.assertEqual(result["effect"],"READ_BACK")
        self.assertNotIn(self.root/"ledger/000000.result",self.files)

    def test_FT11_12_13_no_automatic_replay(self):
        from modules.lifecycle import recovery_disposition
        intent=dict(before=None,expected="a"*64)
        for observed,action in [(None,"REQUIRE_NEW_ADMISSION"),("a"*64,"AWAIT_AUTHORIZED_SETTLEMENT"),
                                ("b"*64,"STOP_UNKNOWN")]:
            state=recovery_disposition(intent,observed,independently_confirmed=True)
            self.assertFalse(state["automatic_retry"])
            self.assertEqual(state["action"],action)
        self.assertEqual(recovery_disposition(intent,None)["action"],"STOP_UNKNOWN")

    def test_FT14_tail_loss(self):
        import os
        self.first()
        for suffix in ("intent","result"):
            del self.files[self.root/("ledger/000000."+suffix)]
        self.blocked("tail_missing",1)
        del os.environ["AET_HOST_TAIL"]
        self.blocked("external_tail_required",1)

    def test_FT15_tamper(self):
        self.first()
        record=self.root/"ledger/000000.result"
        original=self.files[record]
        self.files[record]=original.replace(b'"WORK"',b'"OTHER"')
        self.assertNotEqual(self.files[record],original)
        self.blocked("head_mismatch",1)
        self.files[record]=original
        self.files[self.root/"ledger/extra"]=b"unexpected"
        self.blocked("unsettled_operation",1)

    def test_FT16_intent_vs_receipt(self):
        self.fault=".intent"
        before=self.files.copy()
        result=self.call()
        self.assertEqual(result["effect"],"NOT_STARTED")
        self.assertEqual(result["audit"],"INTENT_UNCONFIRMED")
        self.assertEqual(before,self.files)
        self.fault=".result"
        result=self.call()
        self.assertEqual(result["effect"],"READ_BACK")
        self.assertEqual(result["status"],"STOPPED_UNKNOWN")
        self.assertEqual(self.files[self.root/"first"],b"first")
        self.blocked("unsettled_operation",1)

    def test_FT15_reordered_pairs(self):
        import os
        from modules.audit import OperationJournal
        self.first()
        result = self.call(1)
        self.assertEqual(result["status"], "COMMITTED", result)
        checkpoint = result["proposed_tail"]
        journal = OperationJournal(self.root/"ledger", os.environ["AET_HOST_POLICY_SHA256"], "MEMORY-ONLY")
        pairs = [(self.files[self.root/("ledger/%06d.intent"%i)],
                  self.files[self.root/("ledger/%06d.result"%i)]) for i in range(2)]
        self.assertEqual(len(journal.verify_pairs(pairs, checkpoint)),2)
        for changed in [pairs[::-1], [pairs[0],pairs[0]], pairs + [pairs[1]]]:
            with self.assertRaises(ValueError):
                journal.verify_pairs(changed, checkpoint)

    def test_AT03_08_12(self):
        from modules.lifecycle import require_step
        plan = self.policy["steps"][0]
        for stage in ("verify", "activate", "effective"):
            with self.assertRaisesRegex(ValueError,"illegal_transition"):
                require_step([], dict(plan,stage=stage), self.root)
        plan["record"]["allowed_operations"] = ["read"]
        self.pin()
        self.blocked("operation_scope")

    def test_FT20_runtime_declared_downgrade(self):
        task = self.doc["tasks"][0]
        task.update(original_level="T4", risk_change={"from":"T4","to":"T1","reason":"sample",
                    "approval_ref":"SELF","evidence":"test-only"})
        self.raw = json.dumps(self.doc).encode()
        self.policy["original_level"] = "T4"
        self.pin()
        self.blocked("downgrade_not_bound")

    def test_AT06_07_continuity(self):
        from modules.budget import Window
        rec = self.policy["steps"][0]["record"]
        budget = self.doc["tasks"][0]["budget"]
        result = self.first()["result"]
        for field in ("elapsed","deadline","start","remaining","reserved","index"):
            changed = dict(result)
            changed[field] += 200
            with self.assertRaises(ValueError):
                Window(rec,budget,self.clock).reserve([changed],1,self.clock)
        window = Window(rec,budget,153)
        lease = window.reserve([result],1,153)
        self.assertEqual(window.settle(lease,155)["settlement"], "CLOSING")
        with self.assertRaises(ValueError):
            window.settle(lease,156)

    def test_AT19_FT01_02_entry_rejection(self):
        for flag in (None, "true", 1):
            doc = self.doc.copy()
            if flag is None:
                del doc["simulation_only"]
            else:
                doc["simulation_only"] = flag
            self.raw = json.dumps(doc).encode()
            self.blocked("simulation_only")
