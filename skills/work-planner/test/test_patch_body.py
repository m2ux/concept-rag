"""Bodies patched by patch-body.py only while the issue holds the body the change was read from.

Each run goes against a stand-in `gh` that holds one issue's body, answers its fetch, and applies a patch
from the body file named. A failure the stand-in is told to raise replaces the answer to the one call it
names.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import SCRIPTS

TRACKER = r'''import json, sys
state_file = sys.argv[0] + '.json'
state = json.load(open(state_file))
args = sys.argv[1:]
ISSUE = 'repos/o/r/issues/943'
if args == ['api', ISSUE]:
    call = 'fetch'
elif (len(args) == 8 and args[:4] == ['api', '--method', 'PATCH', ISSUE] and args[4] == '-F'
        and args[5].startswith('body=@') and args[6:] == ['--jq', '.number']):
    call = 'patch'
else:
    sys.stderr.write('unexpected gh call: ' + ' '.join(args))
    sys.exit(2)
if state['fail'] == call:
    sys.stderr.write('HTTP 502: Bad Gateway')
    sys.exit(1)
if call == 'patch':
    state['body'] = open(args[5].split('@', 1)[1]).read()
    state['patches'] += 1
    json.dump(state, open(state_file, 'w'))
    print(943)
else:
    print(state['reply'] if 'reply' in state else json.dumps({'number': state['number'], 'body': state['body']}))
'''


class PatchBody(unittest.TestCase):
    def run_patch(self, held: str, read: str | None, fail: str = '', number: int = 943,
                  reply: str | None = None, body_file: bool = True,
                  raw: bytes | None = None) -> tuple[subprocess.CompletedProcess, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gh = root / 'bin' / 'gh'
            gh.parent.mkdir()
            gh.write_text(f'#!{sys.executable}\n' + TRACKER)
            gh.chmod(0o755)
            state = Path(f'{gh}.json')
            held_state = {'body': held, 'number': 943, 'fail': fail, 'patches': 0}
            if reply is not None:
                held_state['reply'] = reply
            state.write_text(json.dumps(held_state))
            record, body = root / 'issue-943.json', root / 'body.md'
            if raw is not None:
                record.write_bytes(raw)
            elif read is not None:
                record.write_text(json.dumps({'number': number, 'body': read}))
            if body_file:
                body.write_text('The new body.\n')
            env = {**os.environ, 'PATH': f'{gh.parent}{os.pathsep}{os.environ["PATH"]}',
                   'PYTHONDONTWRITEBYTECODE': '1'}
            done = subprocess.run([sys.executable, str(SCRIPTS / 'patch-body.py'), '--issue', 'o/r#943',
                                   '--read', str(record), '--body', str(body)],
                                  capture_output=True, text=True, env=env)
            return done, json.loads(state.read_text())

    def test_an_unchanged_issue_takes_the_new_body(self):
        done, state = self.run_patch('The read body.\n', 'The read body.\n')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), '943')
        self.assertEqual(state['body'], 'The new body.\n')

    def test_line_endings_alone_do_not_change_an_issue(self):
        done, state = self.run_patch('One.\r\nTwo.\r\n', 'One.\nTwo.\n')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(state['patches'], 1)

    def test_an_issue_changed_since_its_read_is_refused_and_kept(self):
        done, state = self.run_patch('Another session saved this.\n', 'The read body.\n')
        self.assertEqual(done.returncode, 1)
        self.assertIn('changed: o/r#943 has changed since', done.stdout)
        self.assertEqual(state['body'], 'Another session saved this.\n')
        self.assertEqual(state['patches'], 0)

    def test_a_failed_fetch_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', 'The read body.\n', fail='fetch')
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: fetch: HTTP 502', done.stderr)
        self.assertEqual(state['patches'], 0)

    def test_a_failed_patch_is_reported(self):
        done, _ = self.run_patch('The read body.\n', 'The read body.\n', fail='patch')
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: patch: HTTP 502', done.stderr)

    def test_a_missing_read_record_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', None)
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: read:', done.stderr)
        self.assertEqual(state['patches'], 0)

    def test_a_record_that_is_no_text_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', None, raw=b'\xff\xfe{')
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: read:', done.stderr)
        self.assertEqual(state['patches'], 0)

    def test_a_record_of_another_issue_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', 'The read body.\n', number=944)
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: read: not the record of issue #943', done.stderr)
        self.assertEqual(state['patches'], 0)

    def test_a_fetch_reply_that_is_no_record_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', 'The read body.\n', reply='<html>Unicorn</html>')
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: fetch: not an issue record', done.stderr)
        self.assertEqual(state['patches'], 0)

    def test_a_missing_body_file_writes_nothing(self):
        done, state = self.run_patch('The read body.\n', 'The read body.\n', body_file=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn('failed: body: no file at', done.stderr)
        self.assertEqual(state['patches'], 0)


if __name__ == '__main__':
    unittest.main()
