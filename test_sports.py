"""בדיקות לפונקציות הטהורות של sports.py (בלי רשת). הרצה: python -m unittest test_sports -v"""
import json
import os
import unittest

import sports

GAMES_RAW = {
    "games": [
        {
            "id": 4739294, "sportId": 1, "competitionId": 42, "competitionDisplayName": "ליגת העל",
            "startTime": "2026-11-06T12:00:00+00:00", "statusText": "הסתיים", "shortStatusText": "הסתיים",
            "statusGroup": 4, "gameTime": 90.0, "roundNum": 10,
            "homeCompetitor": {"id": 566, "name": "מכבי תל אביב", "symbolicName": "MTA", "score": 2.0, "color": "#FFEE05"},
            "awayCompetitor": {"id": 564, "name": "מכבי פתח תקוה", "symbolicName": "MPT", "score": 2.0, "color": "#00843D"},
        },
        {
            "id": 4739300, "sportId": 1, "competitionId": 42, "competitionDisplayName": "ליגת העל",
            "startTime": "2026-11-14T18:30:00+00:00", "statusText": "טרם החל", "statusGroup": 1,
            "gameTime": -1.0, "roundNum": 11,
            "homeCompetitor": {"id": 567, "name": "הפועל תל אביב", "symbolicName": "HTA", "score": -1.0},
            "awayCompetitor": {"id": 568, "name": "מכבי חיפה", "symbolicName": "MHA", "score": -1.0},
        },
        {"id": 1, "competitionId": 42, "startTime": "", "homeCompetitor": {}, "awayCompetitor": {}},
    ]
}

TABLE_RAW = {
    "standings": [{
        "competitionId": 42,
        "rows": [
            # recentForm מגיע כרשימת מספרים (נמדד 11.11.2026), לא כמחרוזת "WWDWW".
            {"position": 1, "points": 25.0, "gamePlayed": 10, "gamesWon": 8, "gamesEven": 1, "gamesLost": 1,
             "for": 21, "against": 6, "recentForm": [1, 1, 2, 1, 1],
             "competitor": {"id": 567, "name": "הפועל תל אביב", "symbolicName": "HTA", "color": "#CC0000"}},
            {"position": 2, "points": 24.0, "gamePlayed": 10, "gamesWon": 7, "gamesEven": 3, "gamesLost": 0,
             "for": 18, "against": 7,
             "competitor": {"id": 566, "name": "מכבי תל אביב", "symbolicName": "MTA"}},
        ],
    }]
}


class Games(unittest.TestCase):
    def test_a_finished_game_keeps_its_score_and_hebrew_names(self):
        g = sports.parse_games(GAMES_RAW)[0]
        self.assertEqual(g["id"], 4739294)
        self.assertEqual(g["comp"], 42)
        self.assertEqual(g["status"], "הסתיים")
        self.assertEqual(g["home"]["name"], "מכבי תל אביב")
        self.assertEqual(g["home"]["score"], 2)
        self.assertEqual(g["away"]["score"], 2)
        self.assertEqual(g["round"], 10)

    def test_a_game_that_has_not_started_has_no_score(self):
        g = sports.parse_games(GAMES_RAW)[1]
        self.assertIsNone(g["home"]["score"])
        self.assertIsNone(g["away"]["score"])
        self.assertIsNone(g["minute"])

    # ---------------------------------------------------------------- הפורמט שדף הספורט קורא

    def test_the_state_is_the_one_the_app_knows(self):
        games = sports.parse_games(GAMES_RAW)
        self.assertEqual("post", games[0]["state"])
        self.assertEqual("pre", games[1]["state"])

    def test_a_score_is_written_only_when_there_is_one(self):
        games = sports.parse_games(GAMES_RAW)
        self.assertEqual((2, 2), (games[0]["hs"], games[0]["as"]))
        self.assertNotIn("hs", games[1])

    def test_the_start_time_is_written_the_way_the_app_reads_it(self):
        self.assertEqual("2026-11-06T12:00:00Z", sports.parse_games(GAMES_RAW)[0]["start"])

    def test_a_game_without_a_start_time_is_dropped(self):
        raw = {"games": [{"id": 9, "startTime": "", "homeCompetitor": {"name": "a"}, "awayCompetitor": {"name": "b"}}]}
        self.assertEqual([], sports.parse_games(raw))

    def test_an_unknown_status_falls_back_to_the_score(self):
        """קוד סטטוס שלא מוכר: תוצאה קיימת אומרת שהמשחק התחיל."""
        started = {"games": [{"id": 9, "startTime": "2026-11-06T12:00:00+00:00", "statusGroup": 77,
                              "homeCompetitor": {"name": "a", "score": 1.0}, "awayCompetitor": {"name": "b", "score": 0.0}}]}
        self.assertEqual("in", sports.parse_games(started)[0]["state"])

    def test_the_minute_is_kept_only_while_it_means_something(self):
        self.assertEqual(sports.parse_games(GAMES_RAW)[0]["minute"], 90)

    def test_a_game_without_sides_is_dropped(self):
        self.assertEqual(2, len(sports.parse_games(GAMES_RAW)))

    def test_nothing_at_all_gives_nothing(self):
        self.assertEqual([], sports.parse_games({}))
        self.assertEqual([], sports.parse_games({"games": []}))


class Table(unittest.TestCase):
    def test_a_row_carries_what_a_table_shows(self):
        r = sports.parse_table(TABLE_RAW)[0]
        self.assertEqual(r["pos"], 1)
        self.assertEqual(r["team"], "הפועל תל אביב")
        self.assertEqual(r["played"], 10)
        self.assertEqual(r["points"], 25)
        self.assertEqual((r["w"], r["d"], r["l"]), (8, 1, 1))
        self.assertEqual((r["gf"], r["ga"]), (21, 6))

    def test_the_recent_form_comes_through_when_there_is_one(self):
        rows = sports.parse_table(TABLE_RAW)
        self.assertEqual(rows[0]["form"], [1, 1, 2, 1, 1])
        self.assertIsNone(rows[1]["form"])

    def test_the_whole_table_arrives_not_the_first_five_rows(self):
        self.assertEqual(2, len(sports.parse_table(TABLE_RAW)))

    def test_a_cup_without_a_table_gives_nothing(self):
        self.assertEqual([], sports.parse_table({"standings": []}))
        self.assertEqual([], sports.parse_table({}))


class Build(unittest.TestCase):
    def fake(self, path):
        if "/standings/" in path:
            return TABLE_RAW
        if "/games/" in path:
            return GAMES_RAW
        raise AssertionError("unexpected " + path)

    def test_it_collects_every_competition(self):
        doc = sports.build(self.fake, [sports.Comp(42, "ליגת העל", 1)])
        self.assertEqual([42], [c["id"] for c in doc["competitions"]])
        self.assertEqual(2, len(doc["games"]))
        self.assertEqual(2, len(doc["tables"]["42"]))
        self.assertTrue(doc["built"])

    def test_a_competition_that_fails_does_not_take_the_others_with_it(self):
        def flaky(path):
            if "competitions=43" in path:
                raise OSError("down")
            return self.fake(path)

        doc = sports.build(flaky, [sports.Comp(42, "ליגת העל", 1), sports.Comp(43, "ליגה לאומית", 1)])
        self.assertEqual(2, len(doc["games"]))
        self.assertIn("42", doc["tables"])
        self.assertNotIn("43", doc["tables"])
        self.assertEqual([43], doc["failed"])

    def test_every_israeli_competition_we_promise_is_in_the_list(self):
        ids = [c.id for c in sports.COMPETITIONS]
        for wanted in (42, 43, 47, 49, 546, 609):
            self.assertIn(wanted, ids)

    def test_a_run_that_brought_almost_nothing_is_refused(self):
        self.assertTrue(sports.too_little({"games": [], "tables": {}}))
        self.assertFalse(sports.too_little({"games": [1] * 20, "tables": {"42": [1]}}))


class Tv(unittest.TestCase):
    """ערוץ השידור של כל משחק ("tv"), מנתונים אמיתיים של 28.11.2026 (testdata/365-2026-11-28.json)."""

    NOW = sports.dt.datetime(2026, 11, 28, 12, 45, tzinfo=sports.UTC)

    @classmethod
    def setUpClass(cls):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "testdata", "365-2026-11-28.json"), encoding="utf-8") as f:
            cls.real = json.load(f)

    def run_build(self, fail=()):
        asked = []

        def get(path):
            if "/standings/" in path:
                return {"standings": []}
            if path.startswith("/games/current/"):
                return self.real["games"]
            raise AssertionError("unexpected " + path)

        def get_one(path):
            asked.append(path)
            gid = path.rsplit("gameId=", 1)[1]
            if gid in fail:
                raise OSError("down")
            return self.real["game"].get(gid, {"game": {"id": int(gid)}})

        doc = sports.build(get, [sports.Comp(42, "ליגת העל", 1)], now=self.NOW, get_one=get_one)
        return {g["id"]: g for g in doc["games"]}, asked

    def test_the_channel_365scores_names_is_written(self):
        games, _ = self.run_build()
        self.assertEqual(["ספורט 3"], games[4739285]["tv"])         # בני סכנין - מכבי חיפה, 28.11 15:00
        self.assertEqual(["ספורט 5 Stars"], games[4739283]["tv"])   # הפועל חיפה - עירוני טבריה, 18:00
        self.assertEqual(["ספורט 5"], games[4739276]["tv"])         # מכבי חיפה - בית"ר, 2.12

    def test_the_game_is_asked_for_israel(self):
        _, asked = self.run_build()
        self.assertIn("/game/?appTypeId=5&langId=2&userCountryId=6&gameId=4739285", asked)

    def test_only_games_still_to_come_are_asked(self):
        _, asked = self.run_build()
        ids = {int(p.rsplit("=", 1)[1]) for p in asked}
        self.assertIn(4739285, ids)                      # on now
        self.assertIn(4739270, ids)                      # 5.12
        self.assertNotIn(4739265, ids)                   # 11.12, more than 8 days ahead
        self.assertEqual(len(ids), len(asked))           # once each

    def test_no_channel_yet_writes_no_key(self):
        games, _ = self.run_build()
        self.assertNotIn("tv", games[4739270])           # הפועל חיפה - מכבי חיפה, 5.12: not decided yet
        self.assertNotIn("tv", games[4739265])           # not asked

    def test_a_game_that_is_over_is_not_asked(self):
        over = {"id": 1, "state": "post", "start": "2026-11-28T12:00:00Z"}
        self.assertFalse(sports.wants_tv(over, self.NOW))
        self.assertTrue(sports.wants_tv(dict(over, state="in"), self.NOW))
        self.assertFalse(sports.wants_tv(dict(over, state="pre", start="2026-11-28T08:00:00Z"), self.NOW))
        self.assertFalse(sports.wants_tv(dict(over, state="pre", start=None), self.NOW))

    def test_a_failed_game_does_not_take_the_others_with_it(self):
        games, _ = self.run_build(fail={"4739285"})
        self.assertNotIn("tv", games[4739285])
        self.assertEqual(["ספורט 5 Stars"], games[4739283]["tv"])
        self.assertEqual(21, len(games))

    def test_the_names_are_read_as_written_without_repeats(self):
        raw = {"game": {"tvNetworks": [{"name": " ספורט 5 "}, {"name": "ספורט 5"}, {"name": ""}, {}, None, {"name": 7}]}}
        self.assertEqual(["ספורט 5"], sports.parse_tv(raw))
        self.assertEqual([], sports.parse_tv({}))
        self.assertEqual([], sports.parse_tv({"game": {"tvNetworks": None}}))

    def test_the_file_stays_readable_by_the_old_app(self):
        """The other keys of a game are as before: "tv" is only added."""
        games, _ = self.run_build()
        g = games[4739285]
        for key in ("id", "comp", "start", "state", "home", "away", "round"):
            self.assertIn(key, g)
        self.assertEqual("2026-11-28T13:00:00Z", g["start"])

    def test_a_dead_service_is_given_up_quickly(self):
        """Three failures in a row and no more requests: the file itself must still be published in time."""
        games = [{"id": i, "state": "pre", "start": "2026-11-29T12:00:00Z"} for i in range(50)]

        def down(path):
            raise OSError("timed out")

        self.assertEqual(sports.TV_FAILS_IN_A_ROW, sports.add_tv(games, down, self.NOW))
        self.assertFalse(any("tv" in g for g in games))

    def test_one_failure_among_answers_does_not_stop_it(self):
        games = [{"id": i, "state": "pre", "start": "2026-11-29T12:00:00Z"} for i in range(6)]

        def flaky(path):
            if path.endswith("=1") or path.endswith("=3"):
                raise OSError("timed out")
            return {"game": {"tvNetworks": [{"name": "ספורט 1"}]}}

        self.assertEqual(6, sports.add_tv(games, flaky, self.NOW))
        self.assertEqual([0, 2, 4, 5], [g["id"] for g in games if "tv" in g])

    def test_the_time_budget_stops_it(self):
        games = [{"id": i, "state": "pre", "start": "2026-11-29T12:00:00Z"} for i in range(10)]
        ticks = iter([0, 0, 100, 200, 300, 400, 500])
        asked = sports.add_tv(games, lambda p: {"game": {"tvNetworks": [{"name": "ספורט 1"}]}}, self.NOW, clock=lambda: next(ticks))
        self.assertEqual(3, asked)

    def test_requests_are_capped(self):
        games = [{"id": i, "state": "pre", "start": "2026-11-29T12:00:00Z"} for i in range(200)]
        asked = sports.add_tv(games, lambda p: {"game": {"tvNetworks": [{"name": "ספורט 1"}]}}, self.NOW)
        self.assertEqual(sports.TV_MAX, asked)


if __name__ == "__main__":
    unittest.main()
