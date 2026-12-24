"""Which handwritten digits does a linear classifier find hard? Out-of-fold margins on scikit-learn's digits set (1,797 images of 8 x 8 pixels).

Multinomial logistic regression, ten-fold cross-validation; margin = log-probability of the true class minus that of the best other class. Writes data.npz. Seconds.
"""
import pathlib
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

D = load_digits(); y = D.target; P = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), D.data, y, cv=StratifiedKFold(10, shuffle=True, random_state=0), method="predict_log_proba")
i = np.arange(len(y)); own = P[i, y]; Q = P.copy(); Q[i, y] = -np.inf; other = Q.argmax(1); m = own - Q.max(1); C = np.zeros((10, 10), int); np.add.at(C, (y, P.argmax(1)), 1)
print(f"accuracy {100 * np.mean(m > 0):.1f}% ({(m <= 0).sum()} of {len(y)} wrong); median margin by class", {c: round(float(np.median(m[y == c])), 1) for c in range(10)}); print(C)
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), images=D.images.astype(np.uint8), y=y.astype(np.uint8), margin=m.astype(np.float32), other=other.astype(np.uint8), confusion=C)
