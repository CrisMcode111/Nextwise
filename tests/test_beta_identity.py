"""Offline identity validation against simulated Supabase responses."""
import importlib.util
from pathlib import Path
import unittest
import uuid

import httpx

path = Path(__file__).resolve().parents[1] / 'deploy/vercel_demo/beta_identity.py'
spec = importlib.util.spec_from_file_location('beta_identity', path)
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.user_id = str(uuid.uuid4())
        self.user = {'id': self.user_id, 'email_confirmed_at': '2026-01-01T00:00:00Z',
                     'identities': [{'provider': 'google', 'identity_data': {'email_verified': True}}]}

    def verify(self, user=None, status=200, url='https://project.supabase.co'):
        transport = httpx.MockTransport(lambda request: httpx.Response(status, json=self.user if user is None else user))
        return identity.verified_google_user(url, 'public-key', 'fixture-token', transport=transport)

    def test_verified_identity_and_rejections(self):
        self.assertEqual(self.verify(), self.user_id)
        for bad in ({**self.user, 'email_confirmed_at': None},
                    {**self.user, 'is_anonymous': True},
                    {**self.user, 'identities': [{'provider': 'google', 'identity_data': {'email_verified': False}}]},
                    {**self.user, 'identities': [{'provider': 'github', 'identity_data': {'email_verified': True}}]}):
            with self.subTest(bad=bad), self.assertRaises(identity.IdentityError): self.verify(bad)
        with self.assertRaises(identity.IdentityError): self.verify(status=401)
        with self.assertRaises(identity.IdentityError): self.verify(url='http://project.supabase.co')
