#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(
    os.environ.get(
        "UPDATE_SCRIPT",
        Path(__file__).parents[1] / "scripts/update_nixos_stable.py",
    )
)
SPEC = importlib.util.spec_from_file_location("update_nixos_stable", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class UpdateNixosStableTests(unittest.TestCase):
    def make_root(self, flake_content: str = 'inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";\n') -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "flake.nix").write_text(flake_content, encoding="utf-8")
        return root

    def test_updates_flake_stable_reference(self) -> None:
        root = self.make_root()
        self.assertEqual(MODULE.update(root, "26.11"), "26.05")
        self.assertIn("nixos-26.11", (root / "flake.nix").read_text(encoding="utf-8"))
        self.assertFalse((root / ".github/workflows/compatibility.yml").exists())

    def test_rejects_missing_or_multiple_references(self) -> None:
        missing_root = self.make_root('inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";\n')
        with self.assertRaisesRegex(ValueError, "expected exactly one stable reference"):
            MODULE.update(missing_root, "26.11")

        duplicate_root = self.make_root(
            'inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";\n'
            'inputs.other.url = "github:NixOS/nixpkgs/nixos-26.05";\n'
        )
        with self.assertRaisesRegex(ValueError, "expected exactly one stable reference"):
            MODULE.update(duplicate_root, "26.11")

    def test_rejects_non_forward_and_non_final_releases(self) -> None:
        root = self.make_root()
        with self.assertRaisesRegex(ValueError, "refusing non-forward transition"):
            MODULE.update(root, "25.11")
        with self.assertRaisesRegex(ValueError, "refusing non-forward transition"):
            MODULE.update(root, "26.05")
        with self.assertRaisesRegex(ValueError, "not a stable NixOS release"):
            MODULE.update(self.make_root(), "26.11-beta")


if __name__ == "__main__":
    unittest.main()
