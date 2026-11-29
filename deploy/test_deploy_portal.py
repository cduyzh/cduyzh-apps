import importlib.util
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location(
    "deploy_portal", Path(__file__).resolve().parents[1] / "scripts" / "deploy-portal.py"
)
portal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portal)
COMMIT = "a" * 40


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "site"
        self.root.mkdir()
        for name in portal.FILES:
            (self.root / name).write_bytes(b"original")
        (self.root / "assets").mkdir()
        (self.root / "assets/favicon.svg").write_bytes(b"asset")
        self.archive = self.base / "portal.zip"

    def package(self):
        portal.package(self.root, self.archive, COMMIT)
        return self.archive.read_bytes()

    def initialize(self):
        state = self.root / ".portal"
        (state / "releases").mkdir(parents=True)
        portal.bootstrap(self.root, state)
        (state / "releases" / COMMIT).mkdir()
        return state

    def test_bundle_is_reproducible_and_carries_the_exact_revision(self):
        bundle = self.package()
        self.assertEqual(bundle, self.package())
        release = self.base / "release"
        portal.unpack(bundle, release, COMMIT)
        self.assertEqual((release / portal.MARKER).read_bytes(), portal.marker(COMMIT))
        self.assertEqual((release / "assets/favicon.svg").read_bytes(), b"asset")
        with self.assertRaisesRegex(ValueError, "revision"):
            portal.unpack(bundle, self.base / "wrong", "b" * 40)

    def test_bundle_remains_reproducible_across_zip_timestamp_boundaries(self):
        first = self.package()
        time.sleep(2.1)
        second = self.package()
        self.assertEqual(hashlib.sha256(first).digest(), hashlib.sha256(second).digest())

    def test_bundle_excludes_product_subsites_and_unsafe_filenames(self):
        (self.root / "iScreenshot").mkdir()
        (self.root / "iScreenshot/index.html").write_bytes(b"unrelated")
        with self.assertRaisesRegex(ValueError, "Unexpected build asset"):
            self.package()
        malicious = io.BytesIO()
        with zipfile.ZipFile(malicious, "w") as bundle:
            for name in portal.REQUIRED:
                bundle.writestr(name, b"content")
            bundle.writestr("assets/../../escape", b"foreign file")
        with self.assertRaisesRegex(ValueError, "Unexpected or missing files"):
            portal.unpack(malicious.getvalue(), self.base / "release", COMMIT)
        self.assertFalse((self.base / "escape").exists())

    def test_successful_activation_preserves_product_symlinks(self):
        (self.root / "_releases/itrans").mkdir(parents=True)
        (self.root / "iTrans").symlink_to("_releases/itrans")
        state = self.initialize()
        with patch.object(portal, "smoke") as smoke:
            portal.activate(state, COMMIT, portal.SITE)
        smoke.assert_called_once_with(state / "releases" / COMMIT, portal.SITE)
        self.assertEqual(portal.pointer(state, "current"), COMMIT)
        self.assertEqual(portal.pointer(state, "previous"), "legacy")
        self.assertEqual((state / portal.MARKER).read_bytes(), portal.marker(COMMIT))
        self.assertEqual((self.root / "iTrans").readlink(), Path("_releases/itrans"))

    def test_smoke_failure_restores_previous_release_and_holds_failed_revision(self):
        state = self.initialize()
        with patch.object(portal, "smoke", side_effect=ValueError("broken")), patch.object(portal.time, "sleep"):
            with self.assertRaisesRegex(ValueError, "broken"):
                portal.activate(state, COMMIT, portal.SITE)
        self.assertEqual(portal.pointer(state, "current"), "legacy")
        self.assertEqual((state / "hold").read_text().strip(), COMMIT)
        self.assertEqual((state / portal.MARKER).read_bytes(), portal.marker("legacy"))
        self.assertFalse((state / "pending").exists())

    def test_interrupted_activation_is_recovered_after_restart(self):
        state = self.initialize()
        portal.write_state(state, "pending", json.dumps({"before": "legacy", "commit": COMMIT}))
        portal.swap(state, "current", COMMIT)
        (state / portal.MARKER).write_bytes(portal.marker(COMMIT))
        portal.recover_pending(state)
        self.assertEqual(portal.pointer(state, "current"), "legacy")
        self.assertEqual((state / "hold").read_text().strip(), COMMIT)
        self.assertEqual((state / portal.MARKER).read_bytes(), portal.marker("legacy"))
        self.assertFalse((state / "pending").exists())


if __name__ == "__main__":
    unittest.main()
