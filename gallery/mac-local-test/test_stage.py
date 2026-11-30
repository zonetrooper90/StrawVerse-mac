#!/usr/bin/env python3
"""Build-only checks of the isolated Mac test bundle source (not a Mac launch)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gallery_a2_test_package_stage", HERE / "stage-package.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class GalleryLocalTestStage(unittest.TestCase):
    def test_self_contained_staging_from_authoritative_source(self):
        with tempfile.TemporaryDirectory(prefix="gallery-a2-package-unit-") as directory:
            output = Path(directory) / "stage"
            proof = module.stage(output)
            app = output / "app"
            self.assertEqual(proof["kind"], "GALLERY_A2_LOCAL_TEST_NOT_RELEASE")
            self.assertEqual(proof["target"], "darwin-arm64")
            self.assertEqual(proof["bundle_id"], "dev.gallery.a2-local-test")
            self.assertFalse(proof["macos_verified"])
            self.assertFalse(proof["signed_or_notarized"])
            self.assertEqual(
                json.loads((app / "package.json").read_text())["main"],
                "standalone-mac/main.cjs",
            )
            self.assertTrue((app / "integration/gallery-store.cjs").is_file())
            self.assertTrue((app / "integration/snapshot.cjs").is_file())
            self.assertTrue((app / "standalone-mac/host.cjs").is_file())
            self.assertTrue((app / "standalone-mac/preload.cjs").is_file())
            self.assertTrue((app / "standalone-mac/main.cjs").is_file())
            html = app / "standalone-mac/Gallery-A2-Test.html"
            self.assertEqual(proof["renderer_html_sha256"], module.sha256(html))
            self.assertIn(b"const demo=[];", html.read_bytes())
            self.assertNotIn(b"const whSeed=[{", html.read_bytes())
            main = (app / "standalone-mac/main.cjs").read_text()
            self.assertIn("app.isPackaged", main)
            self.assertIn("Gallery-A2-Local-Test", main)
            self.assertNotIn("StrawVerse-mac", main)
            self.assertNotIn("database.db", main)
            with self.assertRaisesRegex(ValueError, "empty directory"):
                module.stage(output)

    def test_refuse_source_checkout_output(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            module.stage(HERE / "unsafe-package-stage")


if __name__ == "__main__":
    unittest.main()
