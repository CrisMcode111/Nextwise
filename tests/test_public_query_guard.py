"""Offline checks for the limited search-query safeguard."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deploy/vercel_demo'))
import online


class PublicQueryGuardTests(unittest.TestCase):
    def test_recognizable_sensitive_patterns_are_blocked_without_echo(self):
        fixtures=[
            'AI scheduling for fixture@example.test',
            'AI research https://example.test/private',
            'AI scheduling password=synthetic-secret',
            'AI research sk-proj-abcdefghijklmnopqrst',
            'AI scheduling +33 6 12 34 56 78',
            'AI research -----BEGIN PRIVATE KEY-----',
            'AI scheduling fixture＠example.test',
            'AI scheduling fixture@exa\u200bmple.test',
        ]
        for value in fixtures:
            with self.subTest(value=value), self.assertRaises(online.ProviderFailure) as caught:
                online.validate_public_queries([value])
            self.assertEqual(caught.exception.kind,'search_query_blocked')
            self.assertEqual(caught.exception.details,{})
            self.assertNotIn(value,str(caught.exception))

    def test_batch_is_checked_before_any_search(self):
        calls=[]
        def model(prompt,schema,timeout):
            calls.append('planning')
            return {'understanding':'Synthetic project','clarifications':[],
                    'queries':['recent AI scheduling research','contact fixture@example.test for AI research']}
        def search(query,timeout):
            calls.append('search')
            raise AssertionError('A blocked batch must not reach search')
        with self.assertRaises(online.ProviderFailure) as caught:
            online.discover('A synthetic clinic requires scheduling support.',model=model,search=search)
        self.assertEqual(caught.exception.kind,'search_query_blocked')
        self.assertEqual(calls,['planning'])

    def test_ordinary_queries_remain_accepted(self):
        online.validate_public_queries(['recent AI scheduling research','2026 AI planning methods for clinics'])


if __name__=='__main__': unittest.main()
