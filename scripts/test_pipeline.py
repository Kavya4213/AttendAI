
import unittest

from group_suggestions import group_suggestions

from vector_math import cosine_similarity

import numpy as np


class TestPipeline(unittest.TestCase):

    def test_repeated_sightings(self):

        sightings = [
            {
                "employee_id": "EMP001",
                "elapsed_seconds": 10
            },
            {
                "employee_id": "EMP001",
                "elapsed_seconds": 2
            },
            {
                "employee_id": "EMP001",
                "elapsed_seconds": 7
            }
        ]

        result = group_suggestions(sightings)

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["elapsed_seconds"], 2
        )


    def test_empty_input(self):

        result = group_suggestions([])

        self.assertEqual(result, [])


    def test_unknown_sightings(self):

        sightings = [
            {
                "employee_id": "Unknown",
                "elapsed_seconds": 2
            },
            {
                "employee_id": "Unknown",
                "elapsed_seconds": 5
            }
        ]

        result = group_suggestions(sightings)

        self.assertEqual(len(result), 2)


    def test_identical_vectors(self):

        a = np.array([1, 2, 3])

        result = cosine_similarity(a, a)

        self.assertAlmostEqual(result, 1.0)


    def test_zero_vector(self):

        a = np.array([0, 0])
        b = np.array([1, 2])

        with self.assertRaises(ValueError):

            cosine_similarity(a, b)


if __name__ == "__main__":
    unittest.main()
