"""End-to-end checks of app.py in Streamlit's test runner.

Every page renders for every level, every lesson shows its walkthrough and
hands-on activity, and the main features (landing buttons, lesson checkpoint,
quizzes, lab, Professor Qubit, tutoring, analytics) work. These run the whole
app on every interaction, so they take a couple of minutes.

Run from the repo root:  python -m unittest discover tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.activity_content import ACTIVITIES  # noqa: E402

LEVELS = ["Elementary", "Proficient", "Erudite"]

def url(at) -> dict[str, str]:
    """The address bar's parameters. Streamlit's test runner gives each value as a list up to 1.60, a string after."""
    return {k: v[-1] if isinstance(v, list) else v for k, v in at.query_params.items()}

PAGES = ["Home", "Recorded Learning", "Quantum Lab", "Quiz & Games", "AI Professor", "Analytics", "Responsible AI"]


class AppTestCase(unittest.TestCase):
    def app(self, page: str = "Welcome", level: str | None = None):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.session_state["page"] = page
        if level:
            at.session_state["learner_level_select"] = level
        return self.run_ok(at)

    def run_ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    @staticmethod
    def button(at, label: str):
        return next(b for b in at.button if b.label == label)


class TestPages(AppTestCase):
    def test_every_page_renders_for_every_level(self):
        self.app()
        for level in LEVELS:
            for page in PAGES:
                with self.subTest(level=level, page=page):
                    self.app(page, level)

    def test_landing_buttons_open_the_pathway(self):
        for level in LEVELS:
            for key in (f"pick_{level.lower()}", f"landing_begin_{level.lower()}"):
                with self.subTest(button=key):
                    at = self.app()
                    at.button(key=key).click()
                    self.run_ok(at)
                    self.assertEqual(at.session_state["page"], "Recorded Learning")
                    self.assertEqual(at.session_state["learner_level_select"], level)
                    at.button(key="lessons_dashboard").click()
                    self.run_ok(at)
                    self.assertEqual(at.session_state["page"], "Home")
                    at.button(key="nav_back_to_landing").click()
                    self.run_ok(at)
                    self.assertEqual(at.session_state["page"], "Welcome")

    def test_sidebar_settings_survive_the_landing_page(self):
        at = self.app("Home", "Proficient")
        at.sidebar.text_input(key="learner_name").set_value("Ada")
        at.sidebar.slider(key="weekly_hours").set_value(7.5)
        self.run_ok(at)
        at.button(key="nav_back_to_landing").click()
        self.run_ok(at)
        at.button(key="pick_proficient").click()  # the lessons page, which has no sidebar
        self.run_ok(at)
        at.button(key="lessons_dashboard").click()
        self.run_ok(at)
        self.assertEqual(at.sidebar.text_input(key="learner_name").value, "Ada")
        self.assertEqual(at.sidebar.slider(key="weekly_hours").value, 7.5)


    def test_the_lessons_page_has_no_sidebar_just_a_dashboard_button(self):
        at = self.app("Home", "Erudite")
        at.sidebar.text_input(key="learner_name").set_value("Ada")
        self.run_ok(at)
        at.sidebar.radio(key="page").set_value("Recorded Learning")
        self.run_ok(at)
        self.assertEqual(len(at.sidebar), 0)
        self.assertFalse(any(b.key == "nav_back_to_landing" for b in at.button))
        self.assertTrue(at.selectbox(key="lesson_select_Erudite").value)  # still on the Erudite pathway
        at.button(key="lessons_dashboard").click()
        self.run_ok(at)
        self.assertEqual(at.session_state["page"], "Home")
        self.assertEqual(at.sidebar.text_input(key="learner_name").value, "Ada")


class TestUrls(AppTestCase):
    def open_url(self, **params):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.query_params.update(params)
        return self.run_ok(at)

    def test_a_link_opens_its_page_level_and_lesson(self):
        at = self.open_url(page="lessons", level="erudite", lesson="HA3")
        self.assertEqual(at.session_state["page"], "Recorded Learning")
        self.assertEqual(at.session_state["learner_level_select"], "Erudite")
        self.assertEqual(at.session_state["erudite_track_select"], "Entanglement & Algorithms")
        self.assertTrue(at.selectbox(key="lesson_select_Erudite").value.startswith("HA3"))
        at = self.open_url(page="lab", level="proficient")
        self.assertEqual(at.session_state["page"], "Quantum Lab")
        self.assertEqual(at.session_state["learner_level_select"], "Proficient")

    def test_unknown_or_hidden_links_fall_back_to_the_landing_page(self):
        for params in ({"page": "nope"}, {"page": "tutoring", "level": "erudite"}):
            with self.subTest(params=params):
                at = self.open_url(**params)
                self.assertEqual(at.session_state["page"], "Welcome")
                self.assertEqual(url(at), {})
        at = self.open_url(page="home", level="nope", lesson="EL1")
        self.assertEqual(at.session_state["page"], "Home")
        self.assertEqual(at.session_state["learner_level_select"], "Elementary")

    def test_the_url_follows_navigation(self):
        at = self.app()
        self.assertEqual(url(at), {})
        at.button(key="pick_proficient").click()
        self.run_ok(at)
        self.assertEqual(url(at), {"page": "lessons", "level": "proficient", "lesson": "MS1"})
        at.selectbox(key="lesson_select_Proficient").set_value(at.selectbox(key="lesson_select_Proficient").options[2])
        self.run_ok(at)
        self.assertEqual(url(at)["lesson"], "MS3")
        at.button(key="lessons_dashboard").click()
        self.run_ok(at)
        self.assertEqual(url(at), {"page": "home", "level": "proficient"})
        at.sidebar.radio(key="page").set_value("Quantum Lab")
        self.run_ok(at)
        self.assertEqual(url(at), {"page": "lab", "level": "proficient"})
        at.button(key="nav_back_to_landing").click()
        self.run_ok(at)
        self.assertEqual(url(at), {})


class TestLessons(AppTestCase):
    def test_every_lesson_shows_its_walkthrough_and_activity(self):
        tracks = {"HF": "Foundations", "HA": "Entanglement & Algorithms", "HR": "Advanced Research"}
        for level in LEVELS:
            at = self.app("Recorded Learning", level)
            select = at.selectbox(key=f"lesson_select_{level}")
            for lesson_id, activity in ACTIVITIES.items():
                option = next((o for o in select.options if o.startswith(lesson_id)), None)
                if option is None and level == "Erudite" and lesson_id[:2] in tracks:
                    at.radio(key="erudite_track_select").set_value(tracks[lesson_id[:2]])
                    self.run_ok(at)
                    select = at.selectbox(key=f"lesson_select_{level}")
                    option = next(o for o in select.options if o.startswith(lesson_id))
                if option is None:
                    continue  # another level's lesson
                with self.subTest(lesson=lesson_id):
                    select.set_value(option)
                    self.run_ok(at)
                    text = [m.value for m in at.markdown]
                    self.assertIn("#### \U0001F9ED Guided walkthrough", text)
                    self.assertIn(f"#### \U0001F6E0️ Hands-on activity: {activity['title']}", text)
                    select = at.selectbox(key=f"lesson_select_{level}")

    def test_checkpoint_tracks_walkthrough_activity_and_completion(self):
        at = self.app("Recorded Learning", "Elementary")
        self.assertTrue(any("⬜ Finish the guided walkthrough" in m.value for m in at.markdown))
        at.session_state["wt_EL1_done"] = True
        at.session_state["act_EL1_done"] = True
        self.run_ok(at)
        checklist = next(m.value for m in at.markdown if "Finish the guided walkthrough" in m.value)
        self.assertIn("✅ Finish the guided walkthrough", checklist)
        self.assertIn("✅ Complete the hands-on activity", checklist)
        # No button to press: the lesson completed by itself, once.
        self.assertFalse(any(b.key == "complete_EL1" for b in at.button))
        self.assertEqual(at.session_state["completed_lessons"], ["EL1"])
        self.assertEqual(at.session_state["xp"], 40)
        self.run_ok(at)
        self.assertEqual(at.session_state["xp"], 40)


class TestFeatures(AppTestCase):
    def test_quizzes_need_every_answer_and_score_correctly(self):
        import ast

        # app.py runs Streamlit on import, so read the QUIZZES literal from its source instead.
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        quizzes = ast.literal_eval(source.split("QUIZZES: dict[str, Any] = ", 1)[1].split("\n\nKNOWLEDGE_BASE", 1)[0])
        for level in LEVELS:
            at = self.app("Quiz & Games", level)
            items, quiz_key = quizzes[level], level
            if level == "Erudite":
                items, quiz_key = quizzes["Erudite"]["Foundations"], "Erudite_Foundations"
            with self.subTest(level=level, answers="none"):
                self.button(at, "Submit quiz").click()
                self.run_ok(at)
                self.assertEqual(at.session_state["quiz_history"], [])
                self.assertTrue(any("Answer all 4 questions" in w.value for w in at.warning))
            with self.subTest(level=level, answers="all correct"):
                for idx, item in enumerate(items, start=1):
                    at.radio(key=f"{quiz_key}_{idx}").set_value(item["options"][item["answer"]])
                self.button(at, "Submit quiz").click()
                self.run_ok(at)
                self.assertEqual([m.value for m in at.metric if m.label == "Quiz score"], ["4/4"])
                self.assertEqual(at.session_state["quiz_history"][-1]["score_pct"], 100)
                self.assertEqual(at.session_state["xp"], 40)
            with self.subTest(level=level, page="Analytics"):
                self.button(at, "Submit quiz").click()  # a second attempt in the same minute
                self.run_ok(at)
                self.assertEqual(at.session_state["xp"], 40)  # each question pays once
                self.assertEqual(len(at.session_state["quiz_history"]), 2)
                at.session_state["page"] = "Analytics"
                self.run_ok(at)

    def test_quantum_lab(self):
        at = self.app("Quantum Lab", "Elementary")
        at.button(key="spin_coin_btn").click()
        self.run_ok(at)
        self.assertEqual(sum(int(m.value) for m in at.metric), 20)
        at.button(key="spin_coin_btn").click()
        self.run_ok(at)
        self.assertEqual(at.session_state["xp"], 10)  # spinning again is fun, but earns nothing
        for level, experiments in [("Proficient", ["Quantum coin (H gate)", "Bell entanglement"]),
                                   ("Erudite", ["Quantum coin (H gate)", "Bell entanglement", "Three-qubit GHZ", "Custom Ry rotation"])]:
            at = self.app("Quantum Lab", level)
            for experiment in experiments:
                with self.subTest(level=level, experiment=experiment):
                    at.selectbox[0].set_value(experiment)
                    self.run_ok(at)
                    sliders = [s.label for s in at.slider]
                    self.assertEqual("Rotation angle θ" in sliders, experiment == "Custom Ry rotation")
                    self.button(at, "Run quantum experiment").click()
                    self.run_ok(at)
                    self.assertEqual(len(at.get("plotly_chart")), 1)
        # A matching prediction pays once per experiment, however often it's repeated.
        at.selectbox[0].set_value("Bell entanglement")
        at.selectbox[1].set_value("Only correlated all-zero/all-one outcomes")
        for _ in range(2):
            self.button(at, "Run quantum experiment").click()
            self.run_ok(at)
        self.assertEqual(at.session_state["xp_awarded"], ["lab:Bell entanglement"])
        self.assertEqual(at.session_state["xp"], 25)

    def test_professor_qubit(self):
        at = self.app("AI Professor", "Elementary")
        at.chat_input[0].set_value("hi")
        self.run_ok(at)
        self.assertIn("Try asking about one of these topics", at.chat_message[-1].markdown[0].value)
        at.chat_input[0].set_value("what is entanglement?")
        self.run_ok(at)
        self.assertIn("Core idea — Entanglement", at.chat_message[-1].markdown[0].value)
        at.button(key="fb_helpful").click()
        self.run_ok(at)
        self.assertEqual(sum(at.session_state["bandit_counts"].values()), 1)

    def test_live_tutoring_is_hidden(self):
        # Its tutors are placeholders (SHOW_LIVE_TUTORING in app.py). The top pills use the same PAGE_KEYS list.
        at = self.app("Home", "Proficient")
        self.assertFalse(any("Tutoring" in option for option in at.sidebar.radio(key="page").options))


if __name__ == "__main__":
    unittest.main()
