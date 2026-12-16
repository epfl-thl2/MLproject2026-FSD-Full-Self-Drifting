import unittest
import numpy as np
from Project2.prediction.src.prediction_ensemble import combine_uint8_predictions


class EnsembleTests(unittest.TestCase):
    def test_mean_and_median_use_only_predictions_and_do_not_overflow(self):
        values=np.stack([np.full((2,160,240),n,np.uint8) for n in (100,200,255)])
        self.assertTrue(np.all(combine_uint8_predictions(values,'mean')==185))
        self.assertTrue(np.all(combine_uint8_predictions(values,'median')==200))
        self.assertTrue(np.all(values[0]==100))

    def test_unknown_rules_and_float_predictions_rejected(self):
        values=np.zeros((3,1,160,240),np.uint8)
        with self.assertRaises(ValueError): combine_uint8_predictions(values,'best_for_target')
        with self.assertRaises(ValueError): combine_uint8_predictions(values.astype(float),'mean')


if __name__=='__main__': unittest.main()
