import io
import json
import unittest
from datetime import date, datetime
from unittest.mock import patch

import update


class SchedulingTests(unittest.TestCase):
    def run_main(self, history, active=False, gap=1):
        with (
            patch.object(update, "datetime") as clock,
            patch.object(update, "load_history", return_value=history),
            patch.object(update, "has_commit_today", return_value=active) as activity,
            patch.object(update, "fetch_quote", return_value={"quote": "Test", "author": "Author"}) as fetch,
            patch.object(update, "save_history") as save,
            patch.object(update.random, "randint", return_value=gap),
        ):
            clock.now.return_value = datetime(2026, 12, 21, 23, 45, tzinfo=update.SRI_LANKA)
            update.main()
        return activity, fetch, save

    def test_old_entries_and_empty_history(self):
        self.assertEqual(update.next_update_date([]), date.min)
        self.assertEqual(update.next_update_date([{"date": "2026-12-20"}]), date(2026, 12, 22))

    def test_saved_wait_is_respected(self):
        for _ in range(2):
            activity, fetch, save = self.run_main([
                {"date": "2026-12-19", "next_update": "2026-12-23"},
            ])
            activity.assert_not_called()
            fetch.assert_not_called()
            save.assert_not_called()

    def test_duplicate_day_skips(self):
        activity, fetch, save = self.run_main([{"date": "2026-12-21"}])
        activity.assert_not_called()
        save.assert_not_called()

    def test_existing_contributions_skip(self):
        activity, fetch, save = self.run_main([], active=True)
        activity.assert_called_once()
        fetch.assert_not_called()
        save.assert_not_called()

    def test_each_gap_leaves_full_empty_days(self):
        for gap in (1, 2, 3):
            with self.subTest(gap=gap):
                _, fetch, save = self.run_main([], gap=gap)
                fetch.assert_called_once()
                entry = save.call_args.args[0][0]
                self.assertEqual(entry["next_update"], f"2026-12-{22 + gap}")

    def test_api_uses_local_midnight_and_validates_response(self):
        now = datetime(2026, 12, 21, 23, 45, tzinfo=update.SRI_LANKA)
        for count in (0, 2):
            result = {"data": {"user": {"contributionsCollection": {"totalCommitContributions": count}}}}
            with (
                patch.dict(update.os.environ, {"GH_TOKEN": "test", "GH_USERNAME": "example"}),
                patch.object(update.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(result).encode())) as request,
            ):
                self.assertEqual(update.has_commit_today(now), count > 0)
                variables = json.loads(request.call_args.args[0].data)["variables"]
                self.assertEqual(variables["from"], "2026-12-21T00:00:00+05:30")
                self.assertEqual(variables["login"], "example")

    def test_api_error_prevents_writes(self):
        with (
            patch.object(update, "load_history", return_value=[]),
            patch.object(update, "has_commit_today", side_effect=RuntimeError("API failed")),
            patch.object(update, "save_history") as save,
        ):
            with self.assertRaises(RuntimeError):
                update.main()
            save.assert_not_called()

    def test_graphql_errors_fail_closed(self):
        with (
            patch.dict(update.os.environ, {"GH_TOKEN": "test", "GH_USERNAME": "example"}),
            patch.object(update.urllib.request, "urlopen", return_value=io.BytesIO(b'{"errors": [{"message": "Denied"}]}')),
        ):
            with self.assertRaises(RuntimeError):
                update.has_commit_today(datetime.now(update.SRI_LANKA))


if __name__ == "__main__":
    unittest.main()
