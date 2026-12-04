"""Verify that deployment is gated on successful CI for the exact main commit."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("server_sync", Path("deploy/server_sync.py"))
deployer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deployer)
SHA = "a" * 40


class DeploymentGateTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        patcher = patch.object(deployer, "ROOT", Path(self.temporary.name) / "bookcatalog")
        patcher.start()
        self.addCleanup(patcher.stop)

    def check_rejected(self, runs):
        responses = [{"object": {"sha": SHA}}, {"workflow_runs": runs}]
        with patch.object(deployer, "api_json", side_effect=responses), patch.object(deployer, "execute") as execute:
            deployer.main()
            execute.assert_not_called()
        self.assertFalse((deployer.ROOT / "current").exists())

    def test_no_successful_run(self):
        self.check_rejected([])

    def test_wrong_commit_cannot_authorize_deployment(self):
        self.check_rejected([{"head_sha": "b" * 40, "status": "completed", "conclusion": "success",
                              "event": "push", "head_branch": "main"}])

    def test_pull_request_run_cannot_authorize_deployment(self):
        self.check_rejected([{"head_sha": SHA, "status": "completed", "conclusion": "success",
                              "event": "pull_request", "head_branch": "main"}])

    def test_failed_run_cannot_authorize_deployment(self):
        self.check_rejected([{"head_sha": SHA, "status": "completed", "conclusion": "failure",
                              "event": "push", "head_branch": "main"}])


if __name__ == "__main__":
    unittest.main()
