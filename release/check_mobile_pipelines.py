"""Read-only mobile pipeline inventory. It cannot grant release or launch approval."""

import argparse
import base64
import json
from pathlib import Path
import plistlib
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from xml.parsers.expat import ExpatError


PROJECTS = {
    "onesa-mobile": ("onesa-mobile-frontend/mobile", "expo", "onesa.mobile"),
    "pasofi": ("pasofi-frontend/mobile", "capacitor", "onesa.pasofi"),
    "onesa-drone": ("frontend/drone/mobile", "expo", "onesa.drone"),
    "onesa-robot": ("onesa-ai-robot-frontend/mobile", "expo", "onesa.robot"),
    "smart-farmer": ("smart-farmer-frontend/mobile", "expo", "onesa.smartfarmer"),
    "smart-logistics": ("smart-logistics-frontend/mobile", "expo", "onesa.logistics"),
    "smart-factory": ("smart-factory-frontend/mobile", "expo", "onesa.factory"),
    "onesa-ai-platform": ("onesa-ai-platform-frontend/apps/mobile", "expo", "onesa.ai"),
}
SECRETS = {
    "android": {"ANDROID_PLAY_UPLOAD_KEYSTORE_BASE64", "ANDROID_PLAY_UPLOAD_STORE_PASSWORD",
                "ANDROID_PLAY_UPLOAD_KEY_PASSWORD", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON"},
    "ios": {"APPLE_DISTRIBUTION_P12_BASE64", "APPLE_DISTRIBUTION_P12_PASSWORD",
            "APPLE_PROVISIONING_PROFILE_BASE64", "APP_STORE_CONNECT_PRIVATE_KEY"},
}
VARIABLES = {
    "android": {"ANDROID_PLAY_UPLOAD_ALIAS", "ANDROID_PLAY_UPLOAD_CERT_SHA256"},
    "ios": {"APPLE_TEAM_ID", "APPLE_DISTRIBUTION_CERT_SHA256", "APP_STORE_CONNECT_KEY_ID",
            "APP_STORE_CONNECT_ISSUER_ID", "APP_STORE_CONNECT_APP_ID",
            "APP_STORE_CONNECT_INTERNAL_GROUP_ID"},
}
PLATFORMS = {"android", "ios"}
SELF_CHECKS = {"Native source and release contract", "Sign and publish Google Play internal bundle",
               "Sign and publish internal TestFlight build"}


def string_list(value, nonempty=False):
    return (isinstance(value, list) and (bool(value) or not nonempty)
            and all(isinstance(item, str) and item.strip() for item in value)
            and len(value) == len(set(value)))


def validate(document):
    errors = []
    if not isinstance(document, dict) or document.get("schema") != 1:
        return ["Registry schema must be 1"]
    if set(document) != {"schema", "observedAt", "purpose", "products"}:
        errors.append("Registry contains an unsupported field")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", str(document.get("observedAt", ""))):
        errors.append("Registry needs an explicit UTC observation time")
    rows = document.get("products")
    if not isinstance(rows, list):
        return errors + ["Product inventory must be a list"]
    names = [row.get("product") for row in rows if isinstance(row, dict) and isinstance(row.get("product"), str)]
    if len(rows) != len(PROJECTS) or len(set(names)) != len(PROJECTS) or set(names) != set(PROJECTS):
        errors.append("Inventory must contain exactly the eight canonical mobile products")
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("product"), str) or row.get("product") not in PROJECTS:
            errors.append("Unrecognized mobile product")
            continue
        name = row["product"]
        label = name + ": "
        allowed = {"product", "repository", "mobilePath", "framework", "appId", "generatedNative",
                   "workflow", "config", "source", "integratedPipeline", "reviewedSourceBaseline", "requiredChecks", "environment", "storeBindings",
                   "platforms", "qualificationNotes"}
        if set(row) != allowed:
            errors.append(label + "unsupported or missing product field")
        if row.get("repository") != "DruHustle/" + name:
            errors.append(label + "canonical source repository differs")
        path, framework, app_id = PROJECTS[name]
        if (row.get("mobilePath"), row.get("framework"), row.get("appId")) != (path, framework, app_id):
            errors.append(label + "native path, framework or preserved app identity differs")
        if type(row.get("generatedNative")) is not bool:
            errors.append(label + "native generation policy is missing")
        if row.get("workflow") != ".github/workflows/mobile-internal-release.yml" or row.get("config") != ".github/mobile-release.json":
            errors.append(label + "unreviewed distribution entry point")
        source = row.get("source", {})
        expected_base = "dev" if name in {"onesa-drone", "onesa-robot", "onesa-ai-platform"} else "main"
        allowed_bases = [expected_base]
        baseline = row.get("reviewedSourceBaseline")
        if baseline is not None:
            if (not isinstance(baseline, dict) or set(baseline) != {"commit", "reviewUrl", "branch", "scope"}
                    or not re.fullmatch(r"[0-9a-f]{40}", str(baseline.get("commit", "")))
                    or not re.fullmatch(r"https://github\.com/DruHustle/" + re.escape(name) + r"/pull/[1-9][0-9]*", str(baseline.get("reviewUrl", "")))
                    or not isinstance(baseline.get("branch"), str)
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,254}", baseline["branch"])
                    or ".." in baseline["branch"] or "//" in baseline["branch"]
                    or baseline["branch"].endswith(("/", ".", ".lock"))
                    or not string_list(baseline.get("scope"), nonempty=True)):
                errors.append(label + "reviewed source baseline requires a bounded source, branch and explicit scope")
            else:
                allowed_bases.append(baseline["branch"])
        if not isinstance(source, dict) or set(source) != {"commit", "reviewUrl", "baseBranch"}:
            errors.append(label + "source binding fields differ")
        elif (not re.fullmatch(r"[0-9a-f]{40}", str(source.get("commit", "")))
              or not re.fullmatch(r"https://github\.com/DruHustle/" + re.escape(name) + r"/pull/[1-9][0-9]*", str(source.get("reviewUrl", "")))
              or source.get("baseBranch") not in allowed_bases):
            errors.append(label + "review must bind the exact canonical source and promotion branch")
        integrated = row.get("integratedPipeline")
        if integrated is not None:
            integration_branches = {"dev", "staging", "main"} if expected_base == "dev" else {"main"}
            if (not isinstance(integrated, dict) or set(integrated) != {"commit", "reviewUrl", "branch"}
                    or not re.fullmatch(r"[0-9a-f]{40}", str(integrated.get("commit", "")))
                    or not re.fullmatch(r"https://github\.com/DruHustle/" + re.escape(name) + r"/pull/[1-9][0-9]*", str(integrated.get("reviewUrl", "")))
                    or not isinstance(integrated.get("branch"), str) or integrated["branch"] not in integration_branches):
                errors.append(label + "integrated pipeline must retain its exact source, canonical review and permanent branch")
        checks = row.get("requiredChecks")
        if not string_list(checks, nonempty=True) or any(check in SELF_CHECKS for check in checks):
            errors.append(label + "independent required product checks are missing or ambiguous")
        if not string_list(row.get("qualificationNotes"), nonempty=True):
            errors.append(label + "qualification notes must record concrete evidence and limits")
        environment = row.get("environment", {})
        expected_fields = {"name", "allowedBranches", "allowedTags", "configuredSecretNames", "configuredVariableNames"}
        if not isinstance(environment, dict) or set(environment) != expected_fields:
            errors.append(label + "protected environment fields differ")
            environment = {}
        if (environment.get("name") != "mobile-internal" or environment.get("allowedBranches") != ["main"]
                or environment.get("allowedTags") != []):
            errors.append(label + "distribution environment must remain main-only with no tags")
        configured = environment.get("configuredSecretNames", [])
        variables = environment.get("configuredVariableNames", [])
        if (not string_list(configured) or not set(configured) <= set.union(*SECRETS.values())
                or not string_list(variables) or not set(variables) <= set.union(*VARIABLES.values())):
            errors.append(label + "only reviewed input names may appear; values never belong here")
            configured, variables = [], []
        bindings = row.get("storeBindings")
        if not isinstance(bindings, dict) or set(bindings) != {"appleTeamId", "appStoreConnectAppId", "internalGroupId"}:
            errors.append(label + "unsupported store binding fields")
        elif (bindings.get("appleTeamId") != "YSD6XK5CLU"
              or bindings.get("appStoreConnectAppId") is not None and not re.fullmatch(r"[1-9][0-9]+", str(bindings["appStoreConnectAppId"]))
              or bindings.get("internalGroupId") is not None and not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", str(bindings["internalGroupId"]))):
            errors.append(label + "observed nonsecret store bindings are malformed")
        platforms = row.get("platforms", {})
        if not isinstance(platforms, dict) or set(platforms) != PLATFORMS:
            errors.append(label + "both native platforms require an explicit decision")
            continue
        for platform, decision in platforms.items():
            prefix = label + platform + ": "
            if not isinstance(decision, dict) or set(decision) != {"destination", "decision", "missingInputNames", "blockers"}:
                errors.append(prefix + "readiness fields differ")
                continue
            expected_destination = "google-play-internal" if platform == "android" else "testflight-internal"
            if decision.get("destination") != expected_destination:
                errors.append(prefix + "only the reviewed internal destination is permitted")
            if decision.get("decision") != "BLOCKED":
                errors.append(prefix + "this inventory cannot grant release approval")
            expected_missing = (SECRETS[platform] - set(configured)) | (VARIABLES[platform] - set(variables))
            missing = decision.get("missingInputNames")
            if not string_list(missing) or set(missing) != expected_missing:
                errors.append(prefix + "missing inputs must be computed from observed names")
            blockers = decision.get("blockers")
            if not string_list(blockers, nonempty=True):
                errors.append(prefix + "blocked distribution requires concrete remaining work")
    return errors


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_source(repository, path, commit):
    url = "https://api.github.com/repos/" + repository + "/contents/" + urllib.parse.quote(path, safe="/") + "?ref=" + commit
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("Source response exceeds bounds")
        result = json.loads(raw)
        if result.get("type") != "file" or result.get("path") != path or result.get("encoding") != "base64":
            raise ValueError("Exact source file is unavailable")
        text = base64.b64decode(result["content"]).decode("utf-8")
        return json.loads(text) if path.endswith(".json") else text
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        raise ValueError("Exact source could not be verified") from None


def verify_pasofi(row, fetch):
    """Check the installed identities without executing project code."""
    def read(path):
        return fetch(row["repository"], row["mobilePath"] + "/" + path, row["source"]["commit"])

    app_id = row["appId"]
    config = read("capacitor.config.ts")
    gradle = read("android/app/build.gradle")
    project = read("ios/App/App.xcodeproj/project.pbxproj")
    info = plistlib.loads(read("ios/App/App/Info.plist").encode())
    strings = ET.fromstring(read("android/app/src/main/res/values/strings.xml"))
    bundles = re.findall(r"(?m)^\s*PRODUCT_BUNDLE_IDENTIFIER\s*=\s*([^;]+);", project)
    if (re.findall(r"(?m)^\s*appId:\s*'([^']+)'", config) != [app_id]
            or re.findall(r"(?m)^\s*appName:\s*'([^']+)'", config) != ["PasoFi"]
            or re.findall(r'(?m)^\s*applicationId\s+"([^"]+)"', gradle) != [app_id]
            or strings.findtext("string[@name='package_name']") != app_id
            or any(strings.findtext(f"string[@name='{key}']") != "PasoFi"
                   for key in ("app_name", "title_activity_main"))
            or set(bundles) != {app_id}
            or info["CFBundleIdentifier"] != "$(PRODUCT_BUNDLE_IDENTIFIER)"
            or info["CFBundleDisplayName"] != "PasoFi"):
        raise ValueError("PasoFi native project identity differs")


def verify_sources(document, fetch=read_source):
    errors = validate(document)
    if errors:
        return errors
    for row in document["products"]:
        name, repository, sha = row["product"], row["repository"], row["source"]["commit"]
        try:
            config = fetch(repository, row["config"], sha)
            package = fetch(repository, row["mobilePath"] + "/package.json", sha)
            for field in ("repository", "mobilePath", "framework", "appId", "generatedNative", "requiredChecks"):
                if config.get(field) != row[field]:
                    raise ValueError("Source release contract differs")
            dependencies = package.get("dependencies", {})
            required = {"expo", "react-native"} if row["framework"] == "expo" else {"@capacitor/android", "@capacitor/ios"}
            if not isinstance(dependencies, dict) or not required <= set(dependencies):
                raise ValueError("Native dependency source is missing")
            if name == "pasofi":
                verify_pasofi(row, fetch)
            elif row["framework"] == "expo":
                app = fetch(repository, row["mobilePath"] + "/app.json", sha).get("expo", {})
                if name == "onesa-ai-platform" and app.get("name") != "Onesa AI":
                    raise ValueError("Onesa AI display name differs")
                if app.get("ios", {}).get("bundleIdentifier") != row["appId"] or app.get("android", {}).get("package") != row["appId"]:
                    raise ValueError("Native platform identity differs")
        except (ValueError, KeyError, TypeError, AttributeError, ET.ParseError, ExpatError, plistlib.InvalidFileException):
            errors.append(name + ": exact-source native project or release contract is missing or differs")
    return errors


def readiness_errors(document, product=None):
    errors = validate(document)
    if product is not None and product not in PROJECTS:
        return errors + ["Unknown mobile product"]
    if errors:
        return errors
    for row in document["products"]:
        if product is not None and row["product"] != product:
            continue
        for platform, decision in row["platforms"].items():
            errors.append(row["product"] + "/" + platform + " BLOCKED: " + "; ".join(decision["blockers"]))
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", nargs="?", default=str(Path(__file__).with_name("mobile-pipelines-current.json")))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validate-contract", action="store_true", help="Validate inventory structure only; never certifies distribution")
    mode.add_argument("--verify-sources", action="store_true", help="Read exact native source without credentials; never certifies distribution")
    parser.add_argument("--product", choices=tuple(PROJECTS))
    args = parser.parse_args(argv)
    try:
        document = json.loads(Path(args.registry).read_text())
    except (OSError, ValueError):
        print("Mobile pipeline registry is unavailable")
        return 1
    errors = (validate(document) if args.validate_contract else verify_sources(document) if args.verify_sources
              else readiness_errors(document, args.product))
    for error in errors:
        print(error)
    if errors:
        return 1
    print("Mobile inventory contract verified; distribution readiness and portfolio NO-GO decisions are unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
