import numpy as np
import pickle
from sklearn.metrics.pairwise import cosine_similarity

with open('split_data.pkl','rb') as f:
    sd = pickle.load(f)
U_train = sd['U_train']  # (m patients, n items) binary

# Patient-patient similarity (equation 7)
Sim = cosine_similarity(U_train)
np.fill_diagonal(Sim, 0)  # exclude self when predicting

K_NEIGHBORS = 15
m, n = U_train.shape
CF_scores = np.zeros((m, n), dtype=np.float64)

# For each patient, use top-K neighbors (by similarity) to predict scores (equation 8)
for i in range(m):
    sims = Sim[i]
    neighbor_idx = np.argsort(sims)[::-1][:K_NEIGHBORS]
    neighbor_sims = sims[neighbor_idx]
    denom = np.abs(neighbor_sims).sum()
    if denom < 1e-9:
        continue
    CF_scores[i] = (neighbor_sims[:, None] * U_train[neighbor_idx]).sum(axis=0) / denom

print('CF score matrix shape:', CF_scores.shape)
print('CF score stats -> min:', CF_scores.min(), 'max:', CF_scores.max(), 'mean:', CF_scores.mean())
print('Patients with all-zero CF scores (no similar neighbors):', (CF_scores.sum(axis=1) == 0).sum())

np.save('cf_scores.npy', CF_scores)
np.save('cf_similarity.npy', Sim)
print('Saved cf_scores.npy, cf_similarity.npy')
