import json
from pathlib import Path
import tempfile
import unittest
from offline_lab.flight_record import audit, validate_weights


class FlightRecord(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'run.json').write_text('{"stage":"complete","capture_complete":true}')
            self.assertEqual(audit(root)['mission'], 'unknown')
            for done, error, result in [(7,'','incomplete'),(9,'error','incomplete'),(9,'','reported_complete')]:
                (root/'explore_status.json').write_text(json.dumps(dict(
                    stage='complete', last_error=error, legs_done=done, max_legs=9)))
                record = audit(root)
                self.assertEqual(record['mission'], result)
                self.assertIsNone(record['home_verified'])

    def test_weights(self):
        validate_weights(Path(__file__).resolve().parents[1])
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            validate_weights(Path(tmp))


if __name__ == '__main__':
    unittest.main()
