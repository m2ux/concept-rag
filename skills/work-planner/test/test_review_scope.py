"""An agent review record's scope notes waive no finding: each in-scope one leaves the head unpassed."""
import sys
import unittest

from fixtures import SCRIPTS
sys.path.insert(0, str(SCRIPTS))
from published_reviews import hotfix_pr, reviewed_pr
from review_cycle import Reviews


class ReviewScope(unittest.TestCase):
    def test_a_finding_of_either_severity_leaves_the_head_unpassed_whatever_it_carries(self):
        for reviewed in (reviewed_pr, hotfix_pr):
            for severity in ('blocking', 'nonblocking'):
                for carried in ({}, {'ticket': 'https://example.test/issues/84'},
                                {'disposition': 'fixed', 'evidence': 'https://example.test/commit/84'}):
                    with self.subTest(rule=reviewed.__name__, severity=severity, carried=carried):
                        pull, record = reviewed()
                        record['scope'] += ' Exclusion requested; source comparison is recorded separately.'
                        record['findings'] = [dict(description='In-scope defect', severity=severity, **carried)]
                        self.assertIn('unresolved', Reviews([record]).cycle(pull).problem)

    def test_exclusion_evidence_uses_the_existing_scope_and_findings_shape(self):
        pull, record = hotfix_pr()
        before_keys = set(record)
        record['scope'] += ' Observation C: source revisions and call paths at https://example.test/review/C; arising issue https://example.test/issues/80.'
        self.assertIsNone(Reviews([record]).cycle(pull).problem)
        self.assertEqual(set(record), before_keys)
        self.assertEqual(record['findings'], [])

    def test_scope_notes_do_not_establish_current_review_identity(self):
        pull, record = hotfix_pr()
        record['scope'] += ' Exclusions have tickets and source evidence.'
        pull['head']['sha'] = '4' * 40
        self.assertIn('stale', Reviews([record]).cycle(pull).problem)
