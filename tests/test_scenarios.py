import unittest

from roverguard.scenarios import SCENARIO_NAMES, scenario_primitives


class ScenarioTests(unittest.TestCase):
    def test_normal_scenario_has_no_extra_props(self):
        self.assertEqual(scenario_primitives("normal"), ())

    def test_person_down_is_a_reproducible_six_part_mannequin(self):
        primitives = scenario_primitives("person-down")
        self.assertEqual(len(primitives), 6)
        self.assertEqual(
            {item.name for item in primitives},
            {
                "MANNEQUIN_HEAD",
                "MANNEQUIN_TORSO",
                "MANNEQUIN_LEFT_ARM",
                "MANNEQUIN_RIGHT_ARM",
                "MANNEQUIN_LEFT_LEG",
                "MANNEQUIN_RIGHT_LEG",
            },
        )
        self.assertIn("person-down", SCENARIO_NAMES)

    def test_unknown_scenario_is_rejected(self):
        with self.assertRaises(ValueError):
            scenario_primitives("invented")


if __name__ == "__main__":
    unittest.main()
