import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.efx.executors import verifiable_review
from validators.validate_registers import pilot_relationship_diagnostics


class ReviewEvidenceTests(unittest.TestCase):
    def test_a_quoted_chat_message_is_not_a_review(self):
        record = {'by': 'maintainer', 'source': 'chat: "aprovado"'}
        self.assertFalse(verifiable_review({'human_review': record}, Path('.')))
        self.assertFalse(verifiable_review({'approved_by': 'maintainer'}, Path('.')))

    def test_a_versioned_document_with_matching_hash_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / 'review.md').write_text('reviewed', encoding='utf-8')
            digest = hashlib.sha256(b'reviewed').hexdigest()
            good = {'by': 'maintainer', 'evidence': 'file:review.md#sha256:' + digest}
            self.assertTrue(verifiable_review({'human_review': good}, root))
            bad = dict(good, evidence='file:review.md#sha256:' + '0' * 64)
            self.assertFalse(verifiable_review({'human_review': bad}, root))

    def test_the_unassigned_marker_is_not_counted_as_a_pilot(self):
        status = {'artifacts': [{'pilot_ref': 'PIL-UNASSIGNED'}]}
        pilots = {'pilots': [{'id': 'PIL-UNASSIGNED', 'type': 'UNASSIGNED'}, {'id': 'PIL-A', 'type': 'X'}]}
        found = pilot_relationship_diagnostics(status, pilots)
        self.assertEqual((found['pilot_count'], found['unlinked_pilots'], found['unknown_pilot_refs']),
                         (1, ['PIL-A'], []))


if __name__ == '__main__':
    unittest.main()
