import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("checker", ROOT / "check_unix.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


@unittest.skipUnless(sys.platform in ("linux", "darwin"), "Unix only")
class Check(unittest.TestCase):
    def test_folder_states(self):
        with tempfile.TemporaryDirectory(prefix="agent setup ") as t:
            p = Path(t)
            (p / "file").touch()
            for path, status in [(None,"NotSpecified"), ("relative","NonlocalPath"),
                                  (str(p),"Exists"), (str(p/"file"),"NotAFolder"),
                                  (str(p/"missing"),"Missing")]:
                with self.subTest(path=path):
                    self.assertEqual(c.folder(path), status)

    def test_permission_handling(self):
        with patch.object(Path,"stat",side_effect=PermissionError):
            self.assertEqual(c.folder("/restricted"), "Unverified")

    def test_empty_path(self):
        with patch.dict(os.environ, {"PATH":""}):
            out = c.report("linux","Lab",None,None)
        self.assertTrue(all(x["status"]=="NotOnPath" for x in out["tools"] if x["command"]))
        self.assertEqual(out["tools"][-1]["status"], "NotApplicable")

    def test_real_entrypoint_safe_repeatable_and_redacted(self):
        platform = "macos" if sys.platform=="darwin" else "linux"
        with tempfile.TemporaryDirectory(prefix="agent setup ") as t:
            root = Path(t)
            # Copy under a path containing spaces to test launcher resolution.
            for name in ("check_unix.py","tools.json","check-"+platform+".sh"):
                shutil.copyfile(ROOT/name,root/name)
            alarm = root/"should-not-exist"
            fake = root/"git"
            fake.write_text("#!/bin/sh\ntouch -- "+repr(str(alarm))+"\n")
            fake.chmod(0o700)
            before = {p.name:p.read_bytes() for p in root.iterdir()}
            env = dict(os.environ, PATH=t+os.pathsep+os.environ["PATH"])
            cmd = ["sh",str(root/("check-"+platform+".sh")),"--json","--workspace-root",t]
            a = subprocess.check_output(cmd,env=env,text=True)
            self.assertEqual(a,subprocess.check_output(cmd,env=env,text=True))
            self.assertNotIn(t,a)
            out = json.loads(a)
            self.assertEqual((out["schema"],out["platform"],out["profile"],out["mode"],out["workspace"]),(2,platform,"Lab","check-only","Exists"))
            self.assertEqual(out["tools"][0]["status"],"Unverified")
            self.assertFalse(alarm.exists())
            self.assertEqual(before,{p.name:p.read_bytes() for p in root.iterdir()})

    def test_wrong_platform_rejected(self):
        wrong = "linux" if sys.platform=="darwin" else "macos"
        r = subprocess.run([sys.executable,"-I","-B",str(ROOT/"check_unix.py"),wrong],capture_output=True)
        self.assertEqual(r.returncode,2)


if __name__ == "__main__":
    unittest.main()
