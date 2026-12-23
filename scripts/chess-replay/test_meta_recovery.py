import unittest
from unittest.mock import Mock, patch

from meta import Meta, MetaError
from orchestrate import recovery_queue, reconcile_meta


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.key = 'live:190508878556'
        self.record = {'destinations': {'instagram': 'uncertain', 'youtube': 'published'},
                       'containers': {'instagram': '123'}}
        self.state = {'games': {self.key: self.record}}
        self.client = Meta.__new__(Meta)
        self.client.platform = 'instagram'
        self.client.id = '5'
        self.client.preflight = Mock()
        self.client.api = Mock()

    def test_published_not_reposted(self):
        self.client.api.return_value = {'status_code': 'PUBLISHED'}
        with patch('orchestrate.Meta', return_value=self.client):
            self.assertEqual(reconcile_meta(self.state, recovery_queue(self.state), Mock()), [])
        self.assertEqual(recovery_queue(self.state), [])
        self.assertEqual(self.record['destinations']['instagram'], 'published')
        self.client.api.assert_called_once()

    def test_history_match(self):
        self.client.api.side_effect = [{'status_code': 'EXPIRED'},
            {'data': [{'caption': 'Rf3 | Game ID: 190508878556 | Full analysis', 'id': '8'}]}]
        self.assertEqual(self.client.recover(self.key, '123'), ('PUBLISHED', '8'))

    def test_threads_reuses_container(self):
        self.client.platform = 'threads'
        self.client.api.side_effect = [{'status': 'FINISHED'}, {'data': []}, {'id': '8'}]
        self.assertEqual(self.client.recover(self.key, '123'), ('PUBLISHED', '8'))
        self.client.api.assert_called_with('5/threads_publish', {'creation_id': '123'}, True)

    def test_facebook_processing_is_not_publication(self):
        self.client.platform = 'facebook'
        self.client.api.return_value = {'status': {'video_status': 'ready'}}
        self.assertEqual(self.client.recover(self.key, '123'), ('UNCONFIRMED', None))

    def test_stop_after_three_checks(self):
        self.client.api.return_value = {'status_code': 'IN_PROGRESS'}
        with patch('orchestrate.Meta', return_value=self.client):
            for i in range(3):
                errors = reconcile_meta(self.state, recovery_queue(self.state), Mock())
                self.assertEqual(bool(errors), i == 2)
        self.assertEqual(recovery_queue(self.state), [])
        self.assertEqual(self.record['destinations']['instagram'], 'uncertain')

    @patch('meta.time.sleep')
    def test_retry_only_reads(self, sleep):
        client = Meta.__new__(Meta)
        client.token, client.base = 'fake', 'test/'
        client.transport = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            client.api('123')
        self.assertEqual(client.transport.call_count, 4)
        with self.assertRaises(TimeoutError):
            client.api('publish', post=True)
        self.assertEqual(client.transport.call_count, 5)
        self.assertNotIn('secret', str(MetaError(400, {'message': 'secret'})))

    def test_expired_without_history_never_reuploads(self):
        self.client.api.side_effect = [{'status_code': 'EXPIRED'}, {'data': []}]
        self.assertEqual(self.client.recover(self.key, '123'), ('EXPIRED', None))
        self.assertEqual(self.client.api.call_count, 2)

    def test_recovery_only_day(self):
        import orchestrate
        with patch('orchestrate.STATE') as path, patch('orchestrate.retrieve', return_value=[]), \
                patch('orchestrate.discover', return_value=self.state), \
                patch('orchestrate.pending', return_value=[]), patch('builtins.print') as output:
            path.read_text.return_value = '{}'
            orchestrate.run()
            self.assertEqual(orchestrate.json.loads(output.call_args.args[0])['pending'], [self.key])
