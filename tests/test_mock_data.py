#!/usr/bin/env python3
"""Integrity checks for the independent, user-supplied scenario paper.

Run only this file with: python3 tests/test_mock_data.py
The transcription fingerprint is pinned to the supplied paper's parsed content,
so these tests do not need the original attachment or any upload directory.
Original attachment SHA-256:
8b98f51041c065984144797eadf6db432e8240dba6f87359f964639b0d9497a6
Primary answer-sheet SHA-256:
d6bc898d5a45c1a7ad7f1d7ce494d85ed5021c3b21272571353ab89931d5add0
The expected zero-based indices below were derived by matching each explicit
answer-sheet answer to its original option text, not from old attempt status.
"""
import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent
BANK_PATH = ROOT / 'data' / 'mock-exam.json'
EXPECTED_ANSWERS_FROM_SUPPLIED_SHEET = [
    2, 1, 2, 1, 3, 3, 1, 2, 0, 1,
    0, 3, 2, 0, 3, 0, 2, 0, 1, 3,
    0, 2, 0, 0, 3, 2, 3, 3, 2, 2,
    1, 1, 1, 1, 3, 3, 1, 1, 3, 3,
]
TRANSCRIPTION_SHA256 = '1ee2eb559b70efcaeebbc8a084937c75f6a3776b11048f0dcc3e4b66723a9b1b'


class MockDataIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = BANK_PATH.read_bytes()
        cls.bank = json.loads(cls.raw.decode('utf-8'))
        cls.questions = cls.bank['questions']

    def assert_nonempty_string(self, value):
        self.assertIsInstance(value, str)
        self.assertTrue(value.strip())

    def test_exact_bank_schema_and_exam_configuration(self):
        self.assertEqual(set(self.bank), {
            'id', 'title', 'revision', 'durationMinutes', 'passPercent',
            'source', 'questions',
        })
        self.assertEqual(self.bank['id'], 'attached-mock-01')
        self.assertEqual(self.bank['title'], 'Mock test 1 · Scenario paper')
        for field, expected in [('revision', 1), ('durationMinutes', 60), ('passPercent', 80)]:
            with self.subTest(field=field):
                self.assertIs(type(self.bank[field]), int)
                self.assertEqual(self.bank[field], expected)

    def test_independent_user_source_and_validation_caveats(self):
        source = self.bank['source']
        self.assertEqual(set(source), {'kind', 'label', 'notes'})
        self.assertEqual(source['kind'], 'user-provided')
        self.assertEqual(source['label'], 'User-supplied 40-question paper')
        self.assertIsInstance(source['notes'], list)
        self.assertTrue(source['notes'])
        for note in source['notes']:
            self.assert_nonempty_string(note)
        notes = ' '.join(source['notes']).lower()
        for phrase in ('independent', 'not an official', 'no official endorsement', 'syllabus', 'weighting'):
            self.assertIn(phrase, notes)

    def test_answer_sheet_reconciliation_is_documented(self):
        notes = ' '.join(self.bank['source']['notes'])
        self.assertIn('answer sheet is the primary answer-key source', notes)
        self.assertIn('All 40 explicit answers match', notes)
        self.assertIn('no answer-key changes or unresolved key ambiguities', notes)
        self.assertIn('2, 10, 11, 12, 18, 27, 28, 32, 34, 38', notes)
        self.assertIn('Mock Exam 3', notes)
        self.assertIn('old attempt totals, statuses, and selections are not new-attempt responses', notes)

    def test_forty_sequential_unique_ids_and_numbers(self):
        self.assertIsInstance(self.questions, list)
        self.assertEqual(len(self.questions), 40)
        self.assertEqual([q['id'] for q in self.questions], [f'mock1-q{n:02d}' for n in range(1, 41)])
        self.assertEqual([q['number'] for q in self.questions], list(range(1, 41)))
        self.assertEqual(len({q['id'] for q in self.questions}), 40)
        for q in self.questions:
            self.assertIs(type(q['number']), int)

    def test_exact_question_fields_exclude_attempt_state(self):
        required = {'id', 'number', 'q', 'options', 'answer', 'explanations'}
        for q in self.questions:
            expected = required.copy()
            if q['number'] == 18:
                expected.add('statements')
            if q['number'] == 28:
                expected.add('sourceNote')
            with self.subTest(question=q['number']):
                self.assertEqual(set(q), expected, 'Question bank must not contain historical responses or statuses')

    def test_four_nonempty_options_and_per_option_explanations(self):
        for q in self.questions:
            with self.subTest(question=q['number']):
                self.assert_nonempty_string(q['id'])
                self.assert_nonempty_string(q['q'])
                for field in ('options', 'explanations'):
                    self.assertIsInstance(q[field], list)
                    self.assertEqual(len(q[field]), 4)
                    for text in q[field]:
                        self.assert_nonempty_string(text)
                if 'sourceNote' in q:
                    self.assert_nonempty_string(q['sourceNote'])
        self.assertEqual(sum(len(q['options']) for q in self.questions), 160)
        self.assertEqual(sum(len(q['explanations']) for q in self.questions), 160)

    def test_answer_indices_are_integers_and_match_supplied_answer_sheet(self):
        for q in self.questions:
            with self.subTest(question=q['number']):
                self.assertIs(type(q['answer']), int, 'Boolean values are not answer indices')
                self.assertIn(q['answer'], range(4))
        self.assertEqual([q['answer'] for q in self.questions], EXPECTED_ANSWERS_FROM_SUPPLIED_SHEET)
        # These questions had old wrong selections; use their correct-answer marker instead.
        self.assertEqual([self.questions[n - 1]['answer'] for n in (2, 4, 9, 10, 11)], [1, 1, 0, 1, 0])

    def test_old_status_and_selection_markers_are_not_question_content(self):
        markers = {'Correct', 'Incorrect', 'Skipped', 'Correct answer', 'Your answer is correct', 'Your answer is incorrect'}
        for q in self.questions:
            texts = [q['q'], *q.get('statements', []), *q['options'], *q['explanations']]
            for text in texts:
                with self.subTest(question=q['number'], text=text[:50]):
                    self.assertTrue(markers.isdisjoint(text.splitlines()))

    def test_question_18_keeps_statements_separate_and_answers_one_and_three(self):
        q = self.questions[17]
        self.assertEqual(q['q'], 'Which TWO of the following statements correctly explain how the use of services enables value co-creation?')
        self.assertEqual(q['statements'], [
            'A service enables value co-creation by removing costs and risks the consumer would otherwise face when trying to achieve outcomes.',
            'A service co-creates value only when the consumer accepts full ownership of the risks associated with service delivery.',
            'A service enables value co-creation by facilitating outcomes that consumers want to achieve without them managing specific costs and risks.',
            'Value co-creation is achieved when the service provider delivers a service and the consumer makes no contribution to the process.',
        ])
        self.assertEqual(q['options'], ['1 and 3', '3 and 4', '2 and 4', '1 and 2'])
        self.assertEqual(q['answer'], 0)
        self.assertEqual(q['options'][q['answer']], '1 and 3')

    def test_question_28_retains_duplicate_distractors_and_flags_rationale(self):
        q = self.questions[27]
        self.assertEqual(q['options'][1], q['options'][2])
        self.assertEqual(len(set(q['options'])), 3)
        self.assertEqual(q['answer'], 3)
        self.assertNotEqual(q['explanations'][1], q['explanations'][2])
        note = q['sourceNote'].lower()
        for phrase in ('supplied source', 'duplicated distractors', 'rationale inconsistency', 'retained unchanged', 'no official validation'):
            self.assertIn(phrase, note)
        # No other question should silently acquire duplicate options.
        for other in self.questions:
            if other['number'] != 28:
                self.assertEqual(len(set(other['options'])), 4, other['id'])

    def test_final_unterminated_attachment_line_was_preserved(self):
        self.assertEqual(self.questions[-1]['explanations'][3], (
            'Data residency requirements from government are Legal factors. '
            'Rising contractor costs from market competition are Economic factors. '
            'New automation technologies are Technological factors.'
        ))

    def test_verbatim_transcription_fingerprint(self):
        fields = ('number', 'q', 'statements', 'options', 'answer', 'explanations')
        projection = [{key: q[key] for key in fields if key in q} for q in self.questions]
        canonical = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), TRANSCRIPTION_SHA256,
                         'Question wording, option order, answer key, or rationales changed from the supplied paper')

    def test_utf8_and_final_newline(self):
        self.assertTrue(self.raw.endswith(b'\n'))
        self.assertFalse(self.raw.startswith(b'\xef\xbb\xbf'))
        self.assertIn('·'.encode('utf-8'), self.raw)


if __name__ == '__main__':
    unittest.main()
