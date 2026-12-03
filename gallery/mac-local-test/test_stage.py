#!/usr/bin/env python3
"""Build-only checks of the isolated Mac test bundle source (not a Mac launch)."""
import importlib.util
import json
import re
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
            package = json.loads((app / "package.json").read_text())
            self.assertEqual(package["main"], "standalone-mac/main.cjs")
            self.assertEqual(package["build"]["appId"], "dev.gallery.a2-local-test")
            self.assertEqual(package["build"]["productName"], "Gallery A2 Local Test")
            self.assertEqual(package["build"]["electronVersion"], "42.5.0")
            self.assertEqual(package["devDependencies"]["electron-builder"], "26.15.3")
            self.assertEqual(package["build"]["mac"]["identity"], "-")
            self.assertEqual(package["build"]["mac"]["target"], ["dmg"])
            self.assertTrue(package["build"]["asar"])
            self.assertFalse(package["build"]["npmRebuild"])
            self.assertEqual(package["scripts"]["package:mac"],
                             "electron-builder --mac dmg --arm64 --publish never")
            self.assertEqual(set(package["build"]["files"]), {
                "standalone-mac/main.cjs", "standalone-mac/host.cjs",
                "standalone-mac/preload.cjs", "standalone-mac/Gallery-A2-Test.html",
                "integration/gallery-store.cjs", "integration/snapshot.cjs",
                "package.json",
            })
            self.assertTrue((app / "integration/gallery-store.cjs").is_file())
            self.assertTrue((app / "integration/snapshot.cjs").is_file())
            self.assertTrue((app / "standalone-mac/host.cjs").is_file())
            host = (app / "standalone-mac/host.cjs").read_text()
            self.assertIn("nativeSmokeWindow", host)
            self.assertIn("width: 820, height: 550", host)
            self.assertIn("width: 1260, height: 830", host)
            self.assertIn("trafficLightPosition: { ...TRAFFIC_LIGHT_POSITION }", host)
            self.assertIn("backgroundColor: NATIVE_DESKTOP_BACKGROUND", host)
            self.assertIn("NATIVE_DESKTOP_BACKGROUND = '#0a1014'", host)
            self.assertIn("win.invalidateShadow()", host)
            self.assertIn("win.on('resize'", host)
            self.assertIn("win.on('resized'", host)
            self.assertIn("const TRAFFIC_LIGHT_POSITION = Object.freeze({ x:14, y:28 })", host)
            self.assertTrue((app / "standalone-mac/preload.cjs").is_file())
            self.assertTrue((app / "standalone-mac/main.cjs").is_file())
            html = app / "standalone-mac/Gallery-A2-Test.html"
            self.assertEqual(proof["renderer_html_sha256"], module.sha256(html))
            self.assertIn(b"const demo=[];", html.read_bytes())
            self.assertIn(b'body class="gallery-a2-integrated-window" data-theme="ocean"', html.read_bytes())
            self.assertIn(b"clip-path:inset(0 0 0 100%)", html.read_bytes())
            self.assertIn(b"transition:clip-path .36s", html.read_bytes())
            # The canonical G1 theme has a stronger ID selector than the
            # old A2 class-only search override. Prove BOTH state rules now
            # defeat it, preserving constant box and padding dimensions.
            css = (HERE.parent / "standalone-mac/live-status.css").read_text()
            self.assertIn("grid-template-columns:minmax(0,1fr) max-content minmax(0,1fr)", css)
            self.assertIn("height:70px;min-height:70px;padding:0 14px!important", css)
            self.assertIn("@media(max-width:1100px)", css)
            self.assertIn("--g1-capsule-width:min(310px,calc(50vw - 215px))", css)
            for selector in (
                r"body\.gallery-a2-integrated-window\[data-theme\] #header-search \.header-search-field",
                r"body\.gallery-a2-integrated-window\[data-theme\] #header-search\.is-open \.header-search-field",
            ):
                match = re.search(selector + r"\s*\{([^}]*)\}", css)
                self.assertIsNotNone(match, f"Missing high-specificity native search rule: {selector}")
                block = match.group(1)
                self.assertIn("width:max(0px,calc(var(--g1-capsule-width) - 40px))", block)
                self.assertIn("padding:0 4px 0 12px", block)
                self.assertNotIn("transition:width", block)
            self.assertIn(b"state.view='discover';", html.read_bytes())
            self.assertIn(b"-webkit-app-region:drag", html.read_bytes())
            self.assertIn(b"border-radius:0!important", html.read_bytes())
            self.assertNotIn(b"const whSeed=[{", html.read_bytes())
            main = (app / "standalone-mac/main.cjs").read_text()
            self.assertIn("app.isPackaged", main)
            self.assertIn("nativeSmokeWindow: Boolean(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT)", main)
            self.assertNotIn("host.win.setBounds({ x:60, y:70, width:820, height:550 })", main)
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
