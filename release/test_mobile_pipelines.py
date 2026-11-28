"""Synthetic inventory/source checks; no store calls or credential access."""

import copy
import io
import json
from pathlib import Path
import unittest
from contextlib import redirect_stdout

import check_mobile_pipelines as gate


class MobilePipelineRegistry(unittest.TestCase):
    def setUp(self):
        self.document = json.loads(Path(__file__).with_name("mobile-pipelines-current.json").read_text())

    def test_exact_eight_products_and_sixteen_explicit_blocked_platforms(self):
        self.assertEqual(gate.validate(self.document), [])
        self.assertEqual(len(gate.readiness_errors(self.document)), 16)

    def test_web_only_product_or_duplicate_cannot_replace_mobile_source(self):
        for replacement in ("onesa-portal", "du-platform", "portfolio", "pasofi"):
            document = copy.deepcopy(self.document)
            document["products"][0]["product"] = replacement
            self.assertTrue(gate.validate(document))

    def test_source_and_existing_app_identity_are_exact(self):
        for field, value in (("appId", "eu.onesa.new"), ("mobilePath", "../other"), ("repository", "elsewhere/product")):
            document = copy.deepcopy(self.document)
            document["products"][0][field] = value
            self.assertTrue(gate.validate(document))
        for field, value in (("commit", "main"), ("reviewUrl", "https://example.test/pull/1"), ("baseBranch", "unchecked")):
            document = copy.deepcopy(self.document)
            document["products"][0]["source"][field] = value
            self.assertTrue(gate.validate(document))

    def test_internal_destinations_and_main_only_environment_cannot_expand(self):
        for field, value in (("allowedBranches", ["main", "dev"]), ("allowedTags", ["*"]), ("name", "production")):
            document = copy.deepcopy(self.document)
            document["products"][0]["environment"][field] = value
            self.assertTrue(gate.validate(document))
        self.document["products"][0]["platforms"]["android"]["destination"] = "production"
        self.assertTrue(gate.validate(self.document))

    def test_input_names_do_not_accept_secret_values_or_imply_a_signing_key(self):
        row = self.document["products"][0]
        self.assertIn("ANDROID_PLAY_UPLOAD_STORE_PASSWORD", row["environment"]["configuredSecretNames"])
        self.assertIn("ANDROID_PLAY_UPLOAD_KEYSTORE_BASE64", row["platforms"]["android"]["missingInputNames"])
        row["environment"]["ANDROID_PLAY_UPLOAD_STORE_PASSWORD"] = "synthetic-forbidden-value"
        self.assertTrue(gate.validate(self.document))

    def test_missing_platform_or_empty_blockers_never_become_success(self):
        self.document["products"][0]["platforms"].pop("ios")
        self.assertTrue(gate.validate(self.document))
        self.setUp()
        self.document["products"][0]["platforms"]["ios"]["blockers"] = []
        self.assertTrue(gate.validate(self.document))

    def test_inventory_cannot_grant_go_or_self_qualify(self):
        self.document["products"][0]["platforms"]["ios"]["decision"] = "GO"
        self.assertTrue(gate.validate(self.document))
        self.setUp()
        self.document["products"][0]["requiredChecks"] = ["Native source and release contract"]
        self.assertTrue(gate.validate(self.document))

    def test_malformed_list_members_fail_without_exception(self):
        for path in (
            ("product",), ("requiredChecks",), ("qualificationNotes",),
            ("environment", "configuredSecretNames"),
            ("environment", "configuredVariableNames"),
            ("platforms", "android", "missingInputNames"),
            ("platforms", "ios", "blockers"),
        ):
            document = copy.deepcopy(self.document)
            target = document["products"][0]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = [{"unexpected": "object"}]
            with self.subTest(path=path):
                self.assertTrue(gate.validate(document))

    def source(self, repository, path, sha):
        row = next(row for row in self.document["products"] if row["repository"] == repository)
        self.assertEqual(sha, row["source"]["commit"])
        if path == row["config"]:
            return {field:row[field] for field in ("repository", "mobilePath", "framework", "appId", "generatedNative", "requiredChecks")}
        if path.endswith("package.json"):
            return {"dependencies": {key:"synthetic" for key in ("expo", "react-native", "@capacitor/android", "@capacitor/ios")}}
        return {"expo": {"ios": {"bundleIdentifier":row["appId"]}, "android": {"package":row["appId"]}}}

    def test_native_sources_are_verified_at_recorded_sha_without_credentials(self):
        self.assertEqual(gate.verify_sources(self.document, self.source), [])

    def test_missing_robot_or_ai_native_source_is_an_error_not_a_skip(self):
        for missing in ("onesa-robot", "onesa-ai-platform"):
            def fetch(repository, path, sha):
                if repository == "DruHustle/" + missing and path.endswith("package.json"):
                    raise ValueError("Synthetic missing source")
                return self.source(repository, path, sha)
            self.assertTrue(any(missing in message for message in gate.verify_sources(self.document, fetch)))

    def test_default_cli_refuses_distribution_and_contract_mode_is_explicit(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(gate.main(["--product", "onesa-robot"]), 1)
        self.assertIn("onesa-robot/ios BLOCKED", output.getvalue())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(gate.main(["--validate-contract"]), 0)


if __name__ == "__main__":
    unittest.main()
