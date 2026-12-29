"""The gate must never accidentally invoke an incompatible bundled runtime."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests import source_gate


class NodeSelectionTests(unittest.TestCase):
    def test_selects_supported_node_after_incompatible_candidate(self):
        with TemporaryDirectory() as directory:
            first, second = (Path(directory) / name for name in ('bundled', 'installed'))
            first.touch()
            second.touch()
            responses = [subprocess.CompletedProcess([], 0, stdout='v24.22.1'),
                         subprocess.CompletedProcess([], 0, stdout='v22.19.0'),
                         subprocess.CompletedProcess([], 0)]
            with patch.object(source_gate, 'node_candidates', return_value=[first, second]), \
                    patch.object(source_gate.subprocess, 'run', side_effect=responses) as probe:
                self.assertEqual(source_gate.select_node(), str(second.resolve()))
            self.assertEqual(probe.call_args_list[-1].args[0][1:], [
                '--experimental-default-type=module', '-e', 'export {};'])

    def test_rejects_version_that_cannot_run_module_flag(self):
        with TemporaryDirectory() as directory:
            node = Path(directory) / 'node'
            node.touch()
            responses = [subprocess.CompletedProcess([], 0, stdout='v22.19.0'),
                         subprocess.CalledProcessError(9, ['node'])]
            with patch.object(source_gate, 'node_candidates', return_value=[node]), \
                    patch.object(source_gate.subprocess, 'run', side_effect=responses):
                with self.assertRaisesRegex(RuntimeError, 'Node.js 22'):
                    source_gate.select_node()

    def test_override_never_silently_falls_back(self):
        with patch.dict(source_gate.os.environ, {'FMS_NODE': 'not-an-absolute-node'}):
            self.assertEqual(list(source_gate.node_candidates()), [Path('not-an-absolute-node')])
            with self.assertRaisesRegex(RuntimeError, 'FMS_NODE'):
                source_gate.select_node()
