import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('client',Path(__file__).parents[1]/'files/client.py')
client=importlib.util.module_from_spec(spec);spec.loader.exec_module(client)

@unittest.skipUnless(shutil.which('ssh-keygen'),'OpenSSH required')
class ClientTests(unittest.TestCase):
    config={'address':'192.168.1.9','user':'server','host_key':'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITest public-host-fixture'}
    def test_key_stability_strict_pinning_and_other_config_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);ssh=home/'.ssh';ssh.mkdir();(ssh/'config').write_text('Host gitea-homelab\n  User git\n')
            first=client.prepare(home,self.config)
            private=(ssh/'id_ed25519_red').read_bytes()
            self.assertTrue(first['changed'])
            self.assertIn('hermes-red@lab-agents-01',first['public_key'])
            self.assertIn('Host gitea-homelab',(ssh/'config').read_text())
            self.assertIn('StrictHostKeyChecking yes',(ssh/'config.d/red-server.conf').read_text())
            self.assertFalse(client.prepare(home,self.config)['changed'])
            self.assertEqual(private,(ssh/'id_ed25519_red').read_bytes())
            self.assertEqual((ssh/'id_ed25519_red').stat().st_mode&0o777,0o600)
    def test_linked_ssh_state_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);target=home/'target';target.mkdir();(home/'.ssh').symlink_to(target,target_is_directory=True)
            with self.assertRaises(ValueError):client.prepare(home,self.config)
    def test_invalid_target_is_refused_before_key_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            with self.assertRaises(AssertionError):client.prepare(home,{**self.config,'user':'root'})
            self.assertFalse((home/'.ssh').exists())
