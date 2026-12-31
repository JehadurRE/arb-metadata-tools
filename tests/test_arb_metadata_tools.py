"""Tests for arb-metadata / arb-descriptions.

Covers the --check dry run (both commands) and the opt-in
--fill-missing-descriptions behaviour for placeholder-only @key blocks,
plus regressions for the original two-step behaviour.

Run with:  python -m unittest discover -s tests -v
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import add_arb_metadata
import add_descriptions_intelligently

PLACEHOLDERS = {
    "name": {
        "type": "String",
        "example": "Jehadur",
        "description": "The user's name",
    },
    "count": {
        "type": "int",
        "format": "compact",
        "optionalParameters": {"decimalDigits": 0},
    },
}

CLEAN = {
    "@@locale": "en",
    "loginButton": "Login",
    "@loginButton": {"description": "Text: 'Login'"},
    "greeting": "Hello {name}",
    "@greeting": {
        "description": "Greeting shown on the home screen",
        "placeholders": copy.deepcopy(PLACEHOLDERS),
    },
}

DIRTY = {
    "@@locale": "en",
    # No metadata block at all
    "loginButton": "Login",
    # Empty description
    "emailLabel": "Email",
    "@emailLabel": {"description": ""},
    # Placeholder-only block: no description key
    "greeting": "Hello {name}, you have {count} messages",
    "@greeting": {"placeholders": copy.deepcopy(PLACEHOLDERS)},
    # Whitespace-only description
    "logoutButton": "Logout",
    "@logoutButton": {"description": "   "},
    # Clean key, must not be reported
    "appTitle": "My App",
    "@appTitle": {"description": "Application title"},
}


class ArbTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write_arb(self, name, data):
        path = self.dir / name
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def read_arb(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def run_cli(self, script, *args):
        return subprocess.run(
            [sys.executable, str(REPO_ROOT / script)] + list(args),
            capture_output=True, text=True)


class CheckFunctionTests(ArbTestCase):
    def test_clean_file_has_no_issues(self):
        path = self.write_arb("app_en.arb", CLEAN)
        self.assertEqual(add_arb_metadata.check_arb_file(str(path)), [])
        self.assertEqual(
            add_descriptions_intelligently.check_arb_file(str(path)), [])

    def test_dirty_file_reports_each_problem(self):
        path = self.write_arb("app_en.arb", DIRTY)
        for module in (add_arb_metadata, add_descriptions_intelligently):
            issues = dict(module.check_arb_file(str(path)))
            self.assertEqual(
                set(issues),
                {"loginButton", "emailLabel", "greeting", "logoutButton"})
            self.assertIn("missing metadata", issues["loginButton"])
            self.assertIn("missing description", issues["emailLabel"])
            self.assertIn("missing description", issues["greeting"])
            self.assertIn("missing description", issues["logoutButton"])

    def test_locale_entry_is_ignored(self):
        path = self.write_arb("app_en.arb", {"@@locale": "en"})
        self.assertEqual(add_arb_metadata.check_arb_file(str(path)), [])

    def test_non_dict_metadata_counts_as_missing_description(self):
        path = self.write_arb(
            "app_en.arb", {"title": "Hi", "@title": "not an object"})
        issues = add_arb_metadata.check_arb_file(str(path))
        self.assertEqual([key for key, _ in issues], ["title"])


class CheckCliTests(ArbTestCase):
    SCRIPTS = ("add_arb_metadata.py", "add_descriptions_intelligently.py")

    def test_check_clean_exits_zero_and_writes_nothing(self):
        for script in self.SCRIPTS:
            with self.subTest(script=script):
                path = self.write_arb("app_en.arb", CLEAN)
                before = path.read_bytes()
                result = self.run_cli(script, "--check", str(path))
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(path.read_bytes(), before)

    def test_check_dirty_exits_nonzero_and_writes_nothing(self):
        for script in self.SCRIPTS:
            with self.subTest(script=script):
                path = self.write_arb("app_en.arb", DIRTY)
                before = path.read_bytes()
                result = self.run_cli(script, "--check", str(path))
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertEqual(path.read_bytes(), before)
                # Report names the file, the keys, and what is missing
                self.assertIn(str(path), result.stdout)
                self.assertIn("loginButton", result.stdout)
                self.assertIn("missing metadata", result.stdout)
                self.assertIn("greeting", result.stdout)
                self.assertIn("missing description", result.stdout)
                self.assertNotIn("appTitle:", result.stdout)

    def test_check_rejects_non_object_roots_and_continues(self):
        array = self.write_arb("array.arb", [])
        string = self.write_arb("string.arb", "")
        clean = self.write_arb("valid.arb", CLEAN)
        paths = (array, string, clean)
        before = [path.read_bytes() for path in paths]
        for script in self.SCRIPTS:
            with self.subTest(script=script):
                result = self.run_cli(script, "--check", *map(str, paths))
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(f"Invalid ARB in {array}", result.stdout)
                self.assertIn(f"Invalid ARB in {string}", result.stdout)
                self.assertIn(str(clean), result.stdout)
                self.assertEqual([path.read_bytes() for path in paths], before)

    def test_check_reports_all_files(self):
        dirty = self.write_arb("app_en.arb", DIRTY)
        clean = self.write_arb("app_bn.arb", CLEAN)
        before = (dirty.read_bytes(), clean.read_bytes())
        result = self.run_cli(
            "add_descriptions_intelligently.py",
            "--check", str(dirty), str(clean))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(str(dirty), result.stdout)
        self.assertIn(str(clean), result.stdout)
        self.assertEqual((dirty.read_bytes(), clean.read_bytes()), before)

    def test_check_missing_file_exits_nonzero(self):
        result = self.run_cli(
            "add_arb_metadata.py", "--check", str(self.dir / "nope.arb"))
        self.assertNotEqual(result.returncode, 0)

    def test_check_takes_precedence_over_fill_flag(self):
        path = self.write_arb("app_en.arb", DIRTY)
        before = path.read_bytes()
        result = self.run_cli(
            "add_descriptions_intelligently.py",
            "--check", "--fill-missing-descriptions", str(path))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(path.read_bytes(), before)


class FillMissingDescriptionsTests(ArbTestCase):
    def test_placeholder_only_block_filled_with_flag(self):
        path = self.write_arb("app_en.arb", DIRTY)
        result = self.run_cli(
            "add_descriptions_intelligently.py",
            "--fill-missing-descriptions", str(path))
        self.assertEqual(result.returncode, 0, result.stdout)

        data = self.read_arb(path)
        greeting = data["@greeting"]
        self.assertTrue(greeting["description"].strip())
        # Placeholders preserved exactly
        self.assertEqual(greeting["placeholders"], PLACEHOLDERS)
        # Empty and whitespace-only descriptions filled too
        self.assertTrue(data["@emailLabel"]["description"].strip())
        self.assertTrue(data["@logoutButton"]["description"].strip())
        # Existing description and the key without a block are untouched
        self.assertEqual(
            data["@appTitle"]["description"], "Application title")
        self.assertNotIn("@loginButton", data)

    def test_placeholder_only_block_untouched_by_default(self):
        path = self.write_arb("app_en.arb", DIRTY)
        result = self.run_cli("add_descriptions_intelligently.py", str(path))
        self.assertEqual(result.returncode, 0, result.stdout)

        data = self.read_arb(path)
        # Default behaviour unchanged: no description key is created and
        # the placeholders are exactly as they were
        self.assertEqual(data["@greeting"], {"placeholders": PLACEHOLDERS})
        # ...while an empty description is still filled, as before
        self.assertTrue(data["@emailLabel"]["description"].strip())
        # ...and a whitespace-only one is left alone, as before
        self.assertEqual(data["@logoutButton"]["description"], "   ")

    def test_existing_description_never_overwritten(self):
        for args in ((), ("--fill-missing-descriptions",)):
            with self.subTest(args=args):
                path = self.write_arb("app_en.arb", CLEAN)
                result = self.run_cli(
                    "add_descriptions_intelligently.py",
                    *(args + (str(path),)))
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(self.read_arb(path), CLEAN)

    def test_other_metadata_fields_preserved(self):
        data = {
            "greeting": "Hello {name}",
            "@greeting": {
                "placeholders": copy.deepcopy(PLACEHOLDERS),
                "x-custom-field": {"keep": ["me", 1, True]},
            },
        }
        path = self.write_arb("app_en.arb", data)
        count = add_descriptions_intelligently.add_descriptions(
            str(path), verbose=False, fill_missing_descriptions=True)
        self.assertEqual(count, 1)

        greeting = self.read_arb(path)["@greeting"]
        self.assertTrue(greeting["description"].strip())
        self.assertEqual(greeting["placeholders"], PLACEHOLDERS)
        self.assertEqual(greeting["x-custom-field"], {"keep": ["me", 1, True]})

    def test_malformed_metadata_block_not_overwritten(self):
        path = self.write_arb(
            "app_en.arb", {"title": "Hi", "@title": "not an object"})
        count = add_descriptions_intelligently.add_descriptions(
            str(path), verbose=False, fill_missing_descriptions=True)
        self.assertEqual(count, 0)
        self.assertEqual(self.read_arb(path)["@title"], "not an object")


class ExistingBehaviourTests(ArbTestCase):
    def test_arb_metadata_adds_empty_blocks(self):
        path = self.write_arb(
            "app_en.arb", {"@@locale": "en", "loginButton": "Login"})
        result = self.run_cli("add_arb_metadata.py", str(path))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(
            self.read_arb(path)["@loginButton"], {"description": ""})

    def test_arb_metadata_leaves_placeholder_block_alone(self):
        path = self.write_arb("app_en.arb", DIRTY)
        result = self.run_cli("add_arb_metadata.py", str(path))
        self.assertEqual(result.returncode, 0, result.stdout)
        data = self.read_arb(path)
        self.assertEqual(data["@greeting"], {"placeholders": PLACEHOLDERS})
        self.assertEqual(data["@loginButton"], {"description": ""})

    def test_two_step_workflow_then_check_passes(self):
        # The documented fix-up flow for a dirty file
        path = self.write_arb("app_en.arb", DIRTY)
        for script, args in (
            ("add_arb_metadata.py", ()),
            ("add_descriptions_intelligently.py",
             ("--fill-missing-descriptions",)),
        ):
            result = self.run_cli(script, *(args + (str(path),)))
            self.assertEqual(result.returncode, 0, result.stdout)

        result = self.run_cli(
            "add_descriptions_intelligently.py", "--check", str(path))
        self.assertEqual(result.returncode, 0, result.stdout)
        # And the placeholders survived the whole flow
        self.assertEqual(
            self.read_arb(path)["@greeting"]["placeholders"], PLACEHOLDERS)

    def test_missing_file_exits_nonzero(self):
        for script in CheckCliTests.SCRIPTS:
            with self.subTest(script=script):
                result = self.run_cli(script, str(self.dir / "nope.arb"))
                self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
