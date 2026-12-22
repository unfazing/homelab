import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('guest_network', Path(__file__).parents[1] / 'files/configure.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class NetworkIntentTests(unittest.TestCase):
    def test_preserves_other_routes_search_addresses_and_interfaces(self):
        original = {'network': {'version': 2, 'ethernets': {
            'eth0': {'addresses': ['192.168.1.100/24'], 'gateway4': '192.168.1.254',
                     'routes': [{'to': '10.0.0.0/8', 'via': '192.168.1.2'}, {'to': '0.0.0.0/0', 'via': '192.168.1.254'}],
                     'nameservers': {'addresses': ['192.168.1.254'], 'search': ['server']}},
            'eth1': {'addresses': ['10.1.1.1/24']}}}}
        new, interface = module.desired_config(original, '192.168.1.100/24', '192.168.1.1', ['192.168.1.1'])
        self.assertEqual(interface, 'eth0')
        adapter = new['network']['ethernets']['eth0']
        self.assertEqual(adapter['routes'], [{'to': '10.0.0.0/8', 'via': '192.168.1.2'}, {'to': 'default', 'via': '192.168.1.1'}])
        self.assertEqual(adapter['nameservers'], {'addresses': ['192.168.1.1'], 'search': ['server']})
        self.assertEqual(adapter['addresses'], ['192.168.1.100/24'])
        self.assertEqual(new['network']['ethernets']['eth1'], original['network']['ethernets']['eth1'])
        self.assertNotIn('gateway4', adapter)
        self.assertIn('gateway4', original['network']['ethernets']['eth0'])
        self.assertEqual(module.desired_config(new, '192.168.1.100/24', '192.168.1.1', ['192.168.1.1'])[0], new)

    def test_refuses_absent_or_ambiguous_static_address(self):
        for adapters in [{}, {'eth0': {'addresses': ['192.168.1.100/24']}, 'eth1': {'addresses': ['192.168.1.100/24']}}]:
            with self.assertRaises(ValueError):
                module.desired_config({'network': {'ethernets': adapters}}, '192.168.1.100/24', '192.168.1.1', ['192.168.1.1'])
