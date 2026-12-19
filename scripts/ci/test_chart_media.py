"""Render the media opt-in and prove its read-only, site-bound storage contract.

This suite runs in the chart job, where Helm is installed. It uses the existing
stdlib YAML reader and whole-render policy census: no cluster, storage, network
access, or third-party Python package is needed. The app may reference its
platform-owned claim; it may not provision storage or make media writable.

The claim and mount path are a reviewed application/platform boundary. Changing
either requires updating the chart and these focused expectations alongside
the platform storage/admission contract, not an operator-supplied path override.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
CHART = HERE.parents[1] / "chart"
RELEASE = "media-pin"
NAMESPACE = "media-pin-namespace"
SPEC = importlib.util.spec_from_file_location("chart_render_census", HERE / "chart_render_census.py")
assert SPEC and SPEC.loader
CRC = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CRC
SPEC.loader.exec_module(CRC)


class MediaChartTests(unittest.TestCase):
    def render(self, overrides: dict | None = None) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="chart-media-") as directory:
            values = Path(directory) / "values.json"
            values.write_text(json.dumps(overrides or {}), encoding="utf-8")
            return subprocess.run(
                ["helm", "template", RELEASE, str(CHART), "--namespace", NAMESPACE,
                 "--kube-version", "v1.36.0", "--include-crds", "--values", str(values)],
                capture_output=True, text=True, check=False, timeout=30,
            )

    def accepted(self, overrides: dict | None = None) -> tuple[list[dict], dict, dict]:
        result = self.render(overrides)
        self.assertEqual(result.returncode, 0, result.stderr)
        # The default-off and enabled branches both pass the existing complete
        # render census, including the binding from deny policy to workload.
        CRC.census(result.stdout, CRC.ChartFacts(CHART, RELEASE, NAMESPACE))
        objects = CRC.flatten(CRC.parse_documents(result.stdout, "<media render>"))
        deployments = [obj for obj in objects if obj.get("kind") == "Deployment"]
        self.assertEqual(len(deployments), 1)
        pod = deployments[0]["spec"]["template"]["spec"]
        containers = [item for item in pod["containers"] if item["name"] == "lidersea-com"]
        self.assertEqual(len(containers), 1)
        return objects, pod, containers[0]

    def assert_disabled(self, pod: dict, container: dict) -> None:
        self.assertFalse([item for item in container.get("env", [])
                          if item["name"].startswith("MEDIA_")])
        self.assertFalse([item for item in pod.get("volumes", [])
                          if "persistentVolumeClaim" in item or item["name"] == "media"])
        self.assertFalse([item for item in container.get("volumeMounts", [])
                          if item["name"] == "media"
                          or item["mountPath"] == "/var/lib/lidersea/media"])

    def assert_enabled(self, objects: list[dict], pod: dict, container: dict,
                       concurrency: int) -> None:
        media_env = [item for item in container["env"] if item["name"].startswith("MEDIA_")]
        self.assertEqual(len(media_env), 3, "media configuration must be all-or-nothing")
        self.assertEqual({item["name"]: item.get("value") for item in media_env}, {
            "MEDIA_ENABLED": "true",
            "MEDIA_ROOT": "/var/lib/lidersea/media",
            "MEDIA_MAX_CONCURRENT": str(concurrency),
        })
        self.assertTrue(all(set(item) == {"name", "value"} for item in media_env))
        self.assertEqual([item for item in container["volumeMounts"] if item["name"] == "media"], [{
            "name": "media", "mountPath": "/var/lib/lidersea/media", "readOnly": True,
        }])
        self.assertEqual([item for item in pod["volumes"] if item["name"] == "media"], [{
            "name": "media",
            "persistentVolumeClaim": {"claimName": "lidersea-com-media", "readOnly": True},
        }])
        self.assertFalse([obj for obj in objects if obj.get("kind") in
                          ("PersistentVolume", "PersistentVolumeClaim", "StorageClass")],
                         "storage provisioning belongs to the platform")
        self.assertFalse(pod.get("initContainers"), "the app must not populate or chmod media")
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(pod["securityContext"]["runAsUser"], 65532)
        self.assertEqual(pod["securityContext"]["runAsGroup"], 65532)
        self.assertEqual(pod["securityContext"]["seccompProfile"]["type"], "RuntimeDefault")
        self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])
        self.assertTrue(container["securityContext"]["readOnlyRootFilesystem"])
        self.assertIn("ALL", container["securityContext"]["capabilities"]["drop"])
        self.assertFalse(container["securityContext"]["capabilities"].get("add"))

    def test_default_and_explicit_disabled_do_not_attach_storage(self) -> None:
        for overrides in (None, {"media": {"enabled": False,
                                           "existingClaim": "lidersea-com-media",
                                           "maxConcurrent": 32}}):
            with self.subTest(overrides=overrides):
                _, pod, container = self.accepted(overrides)
                self.assert_disabled(pod, container)

    def test_opt_in_wires_existing_claim_and_preserves_runtime_boundaries(self) -> None:
        _, baseline_pod, baseline_container = self.accepted()
        objects, pod, container = self.accepted({
            "media": {"enabled": True, "existingClaim": "lidersea-com-media"},
        })
        self.assert_enabled(objects, pod, container, 16)
        # Media leaves the existing scratch mount, identity, probes, serving
        # port, resource envelope and rollout-independent pod context intact.
        self.assertEqual([item for item in pod["volumes"] if item["name"] != "media"],
                         baseline_pod["volumes"])
        self.assertEqual([item for item in container["volumeMounts"] if item["name"] != "media"],
                         baseline_container["volumeMounts"])
        self.assertEqual([item for item in container["env"] if not item["name"].startswith("MEDIA_")],
                         baseline_container["env"])
        self.assertEqual(pod["securityContext"], baseline_pod["securityContext"])
        for key in ("securityContext", "startupProbe", "readinessProbe", "livenessProbe",
                    "ports", "resources", "image", "imagePullPolicy"):
            with self.subTest(preserved=key):
                self.assertEqual(container[key], baseline_container[key])

    def test_concurrency_bounds_are_rendered_as_runtime_strings(self) -> None:
        for concurrency in (1, 32, 256):
            with self.subTest(concurrency=concurrency):
                objects, pod, container = self.accepted({"media": {
                    "enabled": True, "existingClaim": "lidersea-com-media",
                    "maxConcurrent": concurrency,
                }})
                self.assert_enabled(objects, pod, container, concurrency)

    def test_invalid_media_configuration_fails_schema_validation(self) -> None:
        cases = [
            ({"media": None}, "media"),
            ({"media": []}, "media"),
            ({"media": {"enabled": None}}, "enabled"),
            ({"media": {"enabled": "true"}}, "enabled"),
            ({"media": {"enabled": 1}}, "enabled"),
            ({"media": {"existingClaim": None}}, "existingClaim"),
            ({"media": {"enabled": True}}, "existingClaim"),
            ({"media": {"enabled": True, "existingClaim": ""}}, "existingClaim"),
        ]
        # A syntactically valid foreign PVC is refused too: name syntax alone
        # does not establish that the claim belongs to this site.
        for claim in ("other-site-media", "LIDERSEA", "../media", "a/b", " ",
                      "lidersea-com-media\n", "x" * 254, True, 42):
            cases.append(({"media": {"enabled": True, "existingClaim": claim}}, "existingClaim"))
        for concurrency in (None, 0, -1, 257, 1.5, "16", True):
            cases.append(({"media": {"maxConcurrent": concurrency}}, "maxConcurrent"))
        # Fixed path/read-only/provisioning constraints cannot become knobs.
        for key, value in (("mountPath", "/tmp"), ("readOnly", False),
                           ("create", True), ("storageClass", "fixture-class")):
            cases.append(({"media": {key: value}}, key))
        for overrides, field in cases:
            with self.subTest(overrides=overrides):
                result = self.render(overrides)
                self.assertNotEqual(result.returncode, 0, "invalid media values rendered")
                self.assertIn("schema", result.stderr.lower(), result.stderr)
                self.assertIn(field, result.stderr, result.stderr)


if __name__ == "__main__":
    unittest.main()
