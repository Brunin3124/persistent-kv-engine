import json
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "run.sh"


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class EngineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "banco de teste"
        self.output = self.root / "respostas"

    def workload(self, path):
        subprocess.run([RUN, "--input", path, "--data-dir", self.db,
                        "--output", self.output], check=True, cwd=self.root)
        return read_jsonl(self.output)

    def requests(self, *ops):
        path = self.root / "entrada"
        path.write_text("".join(json.dumps(dict(id=i, **op)) + "\n"
                                for i, op in enumerate(ops)), encoding="utf-8")
        return self.workload(path)

    def test_workloads_em_processos_distintos(self):
        for name in ("01", "02"):
            base = HERE / "workloads"
            self.assertEqual(self.workload(base / (name + ".jsonl")),
                             read_jsonl(base / (name + ".esperado.jsonl")))

    def test_valor_multibloco(self):
        value = "x" * 65535 + "😀" * 32000
        rows = self.requests(dict(op="put", key=42, value=value),
                             dict(op="VERIFY"), dict(op="get", key=42))
        self.assertEqual(rows, [dict(id=0, status="ok"), dict(id=1, status="ok"),
                                dict(id=2, status="ok", value=value)])

    def test_entradas_invalidas(self):
        invalid = [dict(op="put", key=k, value="x") for k in
                   (-1, 2**64, True, "3", 3.5)]
        rows = self.requests(*invalid, dict(op="put", key=0), dict(op="invalida"))
        for i, row in enumerate(rows):
            self.assertEqual((row["id"], row["status"]), (i, "error"))
            self.assertTrue(row["message"])
        path = self.root / "invalida"
        path.write_bytes(b'{\xff}\n{\n{"id":10,"op":"verify"}\n')
        rows = self.workload(path)
        self.assertEqual([r["status"] for r in rows], ["error", "error", "ok"])

    def test_integridade(self):
        self.requests(dict(op="put", key=15, value="abc"))
        path = next((self.db / "records").iterdir())
        original = path.read_bytes()
        for broken in (original[:3], original[:-1], original + b"x",
                       original[:-1] + b"d", b"XXXX" + original[4:]):
            path.write_bytes(broken)
            rows = self.requests(dict(op="verify"), dict(op="get", key=15))
            self.assertEqual([r["status"] for r in rows], ["error", "error"])
        path.write_bytes(original)
        path.rename(path.with_name("0000000000000000.kv"))
        self.assertEqual(self.requests(dict(op="verify"))[0]["status"], "error")


if __name__ == "__main__":
    unittest.main()
