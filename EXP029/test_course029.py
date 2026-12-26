import unittest
from course029 import LIMIT, outcome, rule, run, summarize, trial


class CourseTests(unittest.TestCase):
    def test_contact_priority(self):
        self.assertEqual(outcome((3.2,2.25,0),LIMIT),'contact')

    def test_finish(self):
        self.assertEqual(outcome((2.9,.5,0),LIMIT),'finish')

    def test_timeout(self):
        self.assertEqual(outcome((1,1,0),LIMIT),'timeout')

    def test_rule(self):
        self.assertEqual(rule((1,.8,2)),(.30,-.13))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            trial('missing',(),[])

    def test_course(self):
        rows = list(run())
        result = list(summarize(rows))
        self.assertEqual(len(rows),180)
        self.assertEqual([r[3] for r in result[1:4]],[27,36,36])
        self.assertEqual(result[2][-1],result[3][-1])
        self.assertLess(result[3][-2],result[2][-2])
        with self.assertRaises(ValueError):
            list(summarize(rows[:-1]+rows[:1]))
