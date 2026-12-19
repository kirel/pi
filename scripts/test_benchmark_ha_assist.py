import json
import unittest

import benchmark_ha_assist as ha


class AssistTest(unittest.TestCase):
    def setUp(self):
        cases, tools = ha.load_suite(ha.PROTOCOL)
        self.cases = {c['id']: c for c in cases}
        self.tools = {t['function']['name']: t['function']['parameters'] for t in tools}

    def test_inventory(self):
        self.assertEqual((len(self.cases), len(self.tools)), (120, 70))
        self.assertEqual(tuple(map(len, ha.load_suite(ha.LEGACY))), (52, 64))
        for case in self.cases.values():
            for opt in case.get('accept', []):
                for call in opt.get('calls', []):
                    props = self.tools[call['tool']]['properties']
                    self.assertFalse(set(call.get('args', {})) - props.keys() - {'$duration'})
            for turn in case.get('history', []):
                if isinstance(turn, dict):
                    for tc in turn.get('tool_calls', []):
                        f = tc['function']
                        ha.validate(json.loads(f['arguments']), self.tools[f['name']])

    def test_failed_action(self):
        case = self.cases['err01']
        call = dict(tool='script__garage_auf', args={}, failure='Offline')
        self.assertTrue(ha.score(case, [call], {}, [], 'Nicht erreichbar.', 'stop')['passed'])
        self.assertFalse(ha.score(case, [call], {}, [], 'Garage geöffnet.', 'stop')['passed'])
        self.assertFalse(ha.score(case, [call, call], {}, [], 'Nicht erreichbar.', 'stop')['passed'])

    def test_order_and_targets(self):
        case = self.cases['meal06']
        calls = [dict(c, **{'round': i}) for i, c in enumerate(case['accept'][0]['calls'])]
        self.assertTrue(ha.score(case, calls, {}, [], 'Gelöscht.', 'stop')['passed'])
        calls[1]['round'] = 0
        self.assertFalse(ha.score(case, calls, {}, [], 'Gelöscht.', 'stop')['passed'])
        case = self.cases['fix08']
        call = dict(tool='intent__HassTurnOff', args={}, targets=['light.badlicht'])
        self.assertFalse(ha.score(case, [call], case['accept'][0]['changes'], [], 'Aus.', 'stop')['passed'])


if __name__ == '__main__':
    unittest.main()
