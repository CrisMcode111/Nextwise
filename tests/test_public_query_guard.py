"""Offline checks for the limited search-query safeguard."""
import sys
import base64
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
        online.validate_public_queries(['recent AI scheduling research','2026 AI planning methods for clinics','Node.js machine learning research'])

    def test_encoded_and_obfuscated_patterns(self):
        encoded=base64.b64encode(b'fixture@example.test').decode()
        fixtures=['AI fixture%2540example.test research','AI fixture&#64;example.test research',
                  'AI fixture [at] example [dot] test research','AI hxxps://example.test/secret research',
                  'AI example.test/private?id=42 research','AI research '+encoded,
                  'AI patient name: Synthetic Person scheduling', 'AI mot de passe: fixture-phrase',
                  'AI bearer abcdefghijklmnop research']
        for value in fixtures:
            with self.subTest(value=value), self.assertRaises(online.ProviderFailure) as caught:
                online.validate_public_queries([value])
            self.assertEqual(caught.exception.kind,'search_query_blocked')
            self.assertEqual(caught.exception.details,{})

    def test_explicit_private_context_from_each_planning_input(self):
        cases=[('Project scheduling.\nClient: Synthetic Lighthouse',[],None,'Synthetic Lighthouse'),
               ('Project needs scheduling.',[{'innovation':'Confidential: Synthetic Harbor','source_url':'','decision':'seen'}],None,'Synthetic Harbor'),
               ('Project needs scheduling.',[],'Patient name: Synthetic Meadow','Synthetic Meadow')]
        for project,history,clarification,private in cases:
            calls=[]
            def model(prompt,schema,timeout):
                self.assertIn(private,prompt) # Planning has already received this context.
                calls.append('planning')
                return {'understanding':'Synthetic project','clarifications':[],
                        'queries':['recent scheduling research','AI methods for '+private]}
            with self.subTest(private=private), self.assertRaises(online.ProviderFailure) as caught:
                online.discover(project,history=history,clarification=clarification,model=model,
                                search=lambda *args: calls.append('search'))
            self.assertEqual(caught.exception.kind,'search_query_blocked')
            self.assertNotIn(private,str(caught.exception))
            self.assertEqual(calls,['planning'])

    def test_clarification_does_not_start_search(self):
        calls=[]
        def model(prompt,schema,timeout):
            calls.append('planning')
            return {'understanding':'Synthetic project','clarifications':['Which workflow?'],'queries':[]}
        result=online.discover('A synthetic clinic requires scheduling support.',model=model,
                               search=lambda *args: calls.append('search'))
        self.assertEqual(result['clarifications'],['Which workflow?'])
        self.assertEqual(calls,['planning'])

    def test_explicit_context_matches_normalized_and_encoded_query(self):
        context=('Client: Synthetic Harbor',)
        encoded=base64.b64encode(b'Synthetic Harbor').decode()
        for query in ('AI methods for Synthetic%20Harbor',
                      'AI methods for SYNTHETIC\u200b Harbor',
                      'AI methods for '+encoded):
            with self.subTest(query=query), self.assertRaises(online.ProviderFailure):
                online.validate_public_queries(['recent scheduling research',query],context=context)


if __name__=='__main__': unittest.main()
