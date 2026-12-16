"""Fixed pixel combinations of predictions; never uses future targets."""
import numpy as np


def combine_uint8_predictions(predictions, rule):
    values = np.asarray(predictions)
    if values.dtype != np.uint8 or values.ndim != 4 or values.shape[0] < 1 or values.shape[-2:] != (160, 240):
        raise ValueError('Expected uint8 [models,batch,160,240] predictions')
    if rule == 'mean':
        result = values.mean(axis=0)
    elif rule == 'median':
        result = np.median(values, axis=0)
    else:
        raise ValueError('Expected mean or median ensemble rule')
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)
