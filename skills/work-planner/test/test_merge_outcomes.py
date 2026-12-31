"""Merge instructions bind verified heads and select terminal or bounded recovery routes, and no route
merges an epic review pull request.

The fixture executor supports the changed instruction forms, records selected
capabilities and runs each documented mutation against a local gh double. It
does not claim to execute unrestricted prose or establish live agent behavior.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_kind_operations import CALL

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker

PULL = ROOT / 'artifacts' / 'pull-request.md'
TASK_MERGE = ROOT / 'protocols' / 'task-pull-request-merge.md'
EPIC = ROOT / 'protocols' / 'epic-integration.md'
HEAD = '1' * 40
NEW_HEAD = '2' * 40
MERGE = '3' * 40
TARGET = 'workspace'


def section(source, title):
    match = re.search(r'^(#{1,6}) ' + re.escape(title) + r'\n', source, re.M)
    if not match:
        raise ValueError(f'missing section: {title}')
    rest = source[match.end():]
    end = re.search(r'^#{1,' + str(len(match[1])) + r'} ', rest, re.M)
    return rest[:end.start()] if end else rest


def calls(source, path=PULL):
    return [name for name, target in CALL.findall(source) if checker.operation_target(path, target)]


class Instructions:
    """Bounded interpreter for the documented outcome/continuation clauses."""

    def __init__(self, pull=None, epic=None):
        self.pull = PULL.read_text() if pull is None else pull
        self.epic = EPIC.read_text() if epic is None else epic
        self.events = []

    def mutation(self, head, actual_head=None):
        command = section(self.pull, '2. Merge Approved Delivery')
        raw = next(iter(checker.scan_blocks(command.splitlines()).spans.values()))
        rendered = checker.SPAN_ARGUMENT.sub(lambda match: match[1], raw)
        values = {'owner': 'fixture', 'repo': 'repo', 'pull-request-number': '9', 'head-sha': head}
        rendered = re.sub(r'<([^>]+)>', lambda m: values[m[1]], rendered)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            gh = root / 'gh'
            gh.write_text(f'#!{sys.executable}\n' + '''import json, os, sys
from pathlib import Path
args = sys.argv[1:]
Path(os.environ['CAPTURE']).write_text(json.dumps(args))
head = next((a[4:] for a in args if a.startswith('sha=')), None)
if head != os.environ['ACTUAL_HEAD']:
    print(json.dumps({'merged': False, 'message': 'Head branch was modified', 'sha': None}))
    sys.exit(1)
print(json.dumps({'merged': True, 'message': 'merged', 'sha': os.environ['MERGE_SHA']}))
''')
            gh.chmod(0o700)
            env = dict(os.environ, PATH=folder + os.pathsep + os.environ['PATH'],
                       CAPTURE=str(root/'capture.json'), ACTUAL_HEAD=actual_head or head,
                       MERGE_SHA=MERGE)
            run = subprocess.run(rendered, shell=True, env=env, capture_output=True, text=True)
            captured = json.loads((root/'capture.json').read_text())
        self.events.append(('mutation', captured))
        return run.returncode, json.loads(run.stdout)

    def delivery(self, outcome, *, head=HEAD, target=TARGET, default=False,
                 person_review=False, epic_review=False, actual_head=None, readback=None):
        operation = section(self.pull, 'Merge Delivery Pull Request')
        requirements = section(operation, '1. Read Target Review Requirements')
        if epic_review:
            clause = next((line for line in requirements.splitlines()
                           if 'epic review' in line and '`human-handoff`' in line), None)
            if not clause or 'return without a merge attempt' not in clause:
                raise ValueError('an epic review reaches a merge attempt')
            return 'human-handoff'
        if default or person_review:
            clause = next(line for line in requirements.splitlines()
                          if 'When the target' in line and '`human-handoff`' in line)
            if default and 'default branch' not in clause:
                raise ValueError('default branch has no human handoff')
            if 'return without a merge attempt' not in clause:
                raise ValueError('human handoff is not terminal')
            return 'human-handoff'
        branches = section(operation, 'Mutation Outcome')
        if outcome == 'harness-denial':
            self.events.append(('harness-denial', head, target))
            clause = next(line for line in branches.splitlines() if '`harness-denial`' in line)
            if 'GitHub supplies no response' not in clause or 'and return' not in clause:
                raise ValueError('harness denial lacks a terminal no-response clause')
            return outcome
        code, response = self.mutation(head, actual_head)
        if code or not response['merged']:
            clause = next(line for line in branches.splitlines() if '`github-refusal`' in line)
            if 'and return' not in clause:
                raise ValueError('GitHub refusal reaches confirmation')
            return 'github-refusal'
        confirmation = section(operation, '3. Confirm Delivery Merge')
        self.events.extend(('capability', name) for name in calls(confirmation))
        current = readback or dict(merged=True, head=head, base=target, merge_commit_sha=MERGE)
        if current != dict(merged=True, head=head, base=target, merge_commit_sha=MERGE):
            if 'provide [Failure]' not in confirmation or 'and return' not in confirmation:
                raise ValueError('readback discrepancy has no terminal failure')
            return 'failure'
        return 'confirmed-merge'

    def integration(self):
        merging = [name for name in calls(self.epic, EPIC)
                   if 'Merge' in name and name != 'Fetch Merge Readiness']
        if merging:
            raise ValueError(f'epic integration merges: {merging}')
        hand_off = section(self.epic, '3. Hand Off')
        if 'to the user' not in hand_off or 'and return' not in hand_off:
            raise ValueError('the handoff is not terminal')
        self.events.extend(('capability', name) for name in calls(hand_off, EPIC))
        return 'human-handoff'


class MergeOutcomes(unittest.TestCase):
    def test_task_caller_verifies_before_its_first_mutation(self):
        operation = TASK_MERGE.read_text()
        first_attempt = section(operation, '2. Merge Verified Task Pull').split('- Stop on', 1)[0]
        selected = []
        for line in first_attempt.splitlines():
            if line.startswith('- Merge '):
                selected.append('unverified mutation')
            selected.extend(calls(line))
        self.assertEqual(selected, ['Update Epic Base', 'Fetch Merge Readiness', 'Validate Agent Review',
                                    'Merge Delivery Pull Request'])

    def test_task_mutation_submits_verified_sha(self):
        route = Instructions()
        code, response = route.mutation(HEAD)
        self.assertEqual((code, response['merged']), (0, True))
        self.assertIn('sha=' + HEAD, route.events[0][1])
        self.assertIn('merge_method=merge', route.events[0][1])

    def test_no_command_merges_an_epic_review(self):
        source = PULL.read_text()
        self.assertNotIn('Submit Epic Merge', source)
        merges = checker.scan_blocks(source.splitlines()).spans.values()
        self.assertEqual(len([command for command in merges if '/merge' in command]), 1)
        self.assertIn('/merge', section(section(source, 'Merge Delivery Pull Request'), '2. Merge Approved Delivery'))

    def test_moving_head_refuses_exact_documented_mutation(self):
        route = Instructions()
        self.assertEqual(route.delivery('attempt', actual_head=NEW_HEAD), 'github-refusal')
        self.assertEqual([event[0] for event in route.events], ['mutation'])

    def test_person_review_hands_off_without_mutation(self):
        route = Instructions()
        self.assertEqual(route.delivery('attempt', person_review=True), 'human-handoff')
        self.assertEqual(route.events, [])

    def test_default_branch_keeps_human_merge_boundary(self):
        route = Instructions()
        self.assertEqual(route.delivery('attempt', default=True), 'human-handoff')
        self.assertEqual(route.events, [])

    def test_harness_denial_has_no_github_response(self):
        route = Instructions()
        self.assertEqual(route.delivery('harness-denial'), 'harness-denial')
        self.assertEqual(route.events, [('harness-denial', HEAD, TARGET)])

    def test_confirmed_merge_reads_state_after_mutation(self):
        route = Instructions()
        self.assertEqual(route.delivery('attempt'), 'confirmed-merge')
        self.assertEqual([event[0] for event in route.events], ['mutation'])
        confirmation = section(section(PULL.read_text(), 'Merge Delivery Pull Request'), '3. Confirm Delivery Merge')
        self.assertTrue(checker.scan_blocks(confirmation.splitlines()).spans)
        self.assertIn('merge_commit_sha', confirmation)

    def test_readback_disagreements_cannot_confirm_merge(self):
        for update in (dict(merged=False), dict(head=NEW_HEAD), dict(base='main'),
                       dict(merge_commit_sha=None), dict(merge_commit_sha=NEW_HEAD)):
            with self.subTest(update=update):
                state = dict(merged=True, head=HEAD, base=TARGET, merge_commit_sha=MERGE)
                state.update(update)
                self.assertEqual(Instructions().delivery('attempt', readback=state), 'failure')

    def test_removed_sha_binding_is_observed_by_moving_head_fixture(self):
        source = PULL.read_text().replace(' -f sha=[<head-sha>](#verified-head)', '', 1)
        route = Instructions(pull=source)
        code, _ = route.mutation(HEAD)
        self.assertNotEqual(code, 0)
        self.assertNotIn('sha=' + HEAD, route.events[0][1])

    def test_an_epic_review_hands_off_before_any_mutation(self):
        route = Instructions()
        self.assertEqual(route.delivery('attempt', epic_review=True), 'human-handoff')
        self.assertEqual(route.events, [])

    def test_epic_integration_hands_off_without_a_merge(self):
        route = Instructions()
        self.assertEqual(route.integration(), 'human-handoff')
        self.assertEqual(route.events, [('capability', 'Validate Agent Review')])

    def test_a_current_handed_off_review_returns_before_any_hold(self):
        prepare = section(EPIC.read_text(), '1. Prepare the Evidence')
        order = calls(prepare, EPIC)
        self.assertLess(order.index('Validate Agent Review'), order.index('Return to Draft'))
        handed = next(line for line in prepare.splitlines() if 'Where this one has passed' in line)
        self.assertIn('and return, leaving it as it stands', handed)
        self.assertLess(prepare.index(handed), prepare.index('[Withdraw the Review](#withdraw-the-review) before any'))

    def test_a_draft_with_awaited_reviews_returns_before_any_hold_and_is_never_marked_ready(self):
        text, awaited = EPIC.read_text(), '../artifacts/pull-request.md#awaited-reviews'
        prepare = section(text, '1. Prepare the Evidence')
        waiting = next(line for line in prepare.splitlines() if awaited in line)
        self.assertIn('[Validate Agent Review]', waiting)
        self.assertLess(prepare.index(waiting), prepare.index('[Return to Draft]'))
        self.assertIn('is ready for review or waits for one of them, provide it', prepare)
        ready = next(line for line in text.splitlines() if '[Mark Review Ready]' in line)
        self.assertTrue(ready.startswith(f'- For a draft with no [Awaited Reviews]({awaited}) and '))
        handed = next(line for line in section(text, '3. Hand Off').splitlines() if awaited in line)
        self.assertIn('and each of them, and stop', handed)
        state = section(PULL.read_text(), 'State')
        self.assertIn('none of its [Awaited Reviews](#awaited-reviews) is open, and its base holds its '
                      'current [merge target](delivery-branches.md#merge-target)', state)

    def test_an_awaited_review_without_a_passing_agent_review_blocks_the_handoff(self):
        text, awaited = EPIC.read_text(), '../artifacts/pull-request.md#awaited-reviews'
        prepare = section(text, '1. Prepare the Evidence')
        gate = next(line for line in prepare.splitlines() if 'for each of the review' in line)
        self.assertIn('[Validate Agent Review]', gate)
        self.assertIn(awaited, gate)
        blocked = next(line for line in prepare.splitlines() if 'Where an awaited one has not passed' in line)
        self.assertIn('is not handed off', blocked)
        self.assertLess(prepare.index(gate), prepare.index(blocked))
        self.assertLess(prepare.index(blocked), prepare.index('Where this one has passed'))

    def test_the_evidence_of_every_awaited_review_is_read_before_the_review_is_validated(self):
        prepare = section(EPIC.read_text(), '1. Prepare the Evidence')
        first = next(line for line in prepare.splitlines() if line.startswith('- '))
        for part in ('#prerequisite-records', '[Read Tracker Issue]', '[Read Initiative Pull Requests]',
                     "that epic's initiative"):
            self.assertIn(part, first)
        again = next(line for line in section(EPIC.read_text(), '2. Refresh and Validate').splitlines()
                     if line.startswith('- [Read Initiative Pull Requests]'))
        self.assertIn('each other initiative in its [Prerequisite Records]', again)

    def test_delivery_and_sync_refresh_a_chain_from_its_first_epic(self):
        order = 'an epic after every one it is built on'
        survey = section((ROOT / 'modes' / 'deliver-mode.md').read_text(), '3. Survey')
        self.assertIn(order, survey)
        self.assertIn('- For each authorized epic [handed off](../artifacts/board-queue.md#epic-handoff) ', survey)
        self.assertLess(survey.index('[Epic Integration]'), survey.index('[Check Epic Prerequisites]'))
        self.assertIn(order, section((ROOT / 'modes' / 'sync-mode.md').read_text(), '10. Close'))

    def test_each_mode_reading_a_prerequisites_handoff_fetches_its_review(self):
        """A prerequisite may sit in a repository no board item lives in. Its issue brings its own linked pull
        requests alone, since another repository can use the same tags."""
        for mode in ('advance', 'deliver', 'sync'):
            with self.subTest(mode=mode):
                fetch = next(line for line in (ROOT / 'modes' / f'{mode}-mode.md').read_text().splitlines()
                             if '#fetch-all-delivery-pull-requests)' in line)
                self.assertIn("and the issue of each epic its initiatives' rows or its epics' task rows name that is "
                              'no item', fetch)
        collection = section(PULL.read_text(), '4. Fetch Plan-Linked Pull Requests')
        self.assertIn('every issue the caller supplied', collection)

    def test_removed_epic_guard_is_rejected_by_route_fixture(self):
        source = '\n'.join(line for line in PULL.read_text().splitlines()
                           if not line.startswith('- When the pull request is an epic review'))
        with self.assertRaisesRegex(ValueError, 'epic review reaches a merge'):
            Instructions(pull=source).delivery('attempt', epic_review=True)

    def test_a_merge_call_in_epic_integration_is_rejected_by_route_fixture(self):
        call = '- [Merge Delivery Pull Request](../artifacts/pull-request.md#merge-delivery-pull-request).\n'
        source = EPIC.read_text().replace('### 3. Hand Off\n\n', '### 3. Hand Off\n\n' + call)
        with self.assertRaisesRegex(ValueError, 'epic integration merges'):
            Instructions(epic=source).integration()

    def test_removed_handoff_return_is_rejected_by_route_fixture(self):
        source = EPIC.read_text().replace('#review-eligibility), and return.', '#review-eligibility).')
        with self.assertRaisesRegex(ValueError, 'not terminal'):
            Instructions(epic=source).integration()


if __name__ == '__main__':
    unittest.main()
