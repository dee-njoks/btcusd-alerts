import contextlib
import io
import os
import unittest
from unittest.mock import Mock,patch
import telegram_setup


def response(result,status=200):
    r=Mock(status_code=status)
    r.json.return_value={'ok':status==200,'result':result}
    return r


class SetupTests(unittest.TestCase):
    def test_wait_then_private_reply_without_logging_id(self):
        private={'message':{'chat':{'id':123456789,'type':'private'}}}
        out=io.StringIO()
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'FAKE_TEST_TOKEN'}),patch('telegram_setup.requests.get',side_effect=[response({'username':'Brucefx_bot'}),response([]),response([private])]) as get,patch('telegram_setup.requests.post',return_value=response({})) as post,contextlib.redirect_stdout(out):
            telegram_setup.main(deliver=True)
        self.assertEqual(get.call_count,3)
        self.assertIn('@Brucefx_bot',out.getvalue())
        self.assertNotIn('123456789',out.getvalue())
        self.assertNotIn('FAKE_TEST_TOKEN',out.getvalue())
        self.assertEqual(post.call_args.kwargs['json']['chat_id'],123456789)

    def test_ambiguous_recipient_not_messaged(self):
        updates=[{'message':{'chat':{'id':i,'type':'private'}}} for i in [1,2]]
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'FAKE_TEST_TOKEN'}),patch('telegram_setup.requests.get',side_effect=[response({'username':'Brucefx_bot'}),response(updates)]),patch('telegram_setup.requests.post') as post,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'Multiple private chats'):
                telegram_setup.main(deliver=True)
            post.assert_not_called()

    def test_token_error_redacted(self):
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'FAKE_TEST_TOKEN'}),patch('telegram_setup.requests.get',side_effect=Exception('FAKE_TEST_TOKEN')):
            with self.assertRaises(RuntimeError) as error:
                telegram_setup.main(deliver=True)
        self.assertNotIn('FAKE_TEST_TOKEN',str(error.exception))


if __name__=='__main__': unittest.main()
