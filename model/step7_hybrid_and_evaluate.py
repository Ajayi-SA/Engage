import numpy as np
import pickle
from metrics import evaluate

with open('split_data.pkl','rb') as f:
    sd = pickle.load(f)
patients, items, i_idx = sd['patients'], sd['items'], sd['i_idx']
U_train = sd['U_train']
test_sets = sd['test_sets']

CBF = np.load('cbf_scores.npy')
CF = np.load('cf_scores.npy')

def minmax_rows(X):
    mn = X.min(axis=1, keepdims=True)
    mx = X.max(axis=1, keepdims=True)
    return (X - mn) / (mx - mn + 1e-9)

CBF_n = minmax_rows(CBF)
CF_n = minmax_rows(CF)

K_EVAL = 10

# --- Alpha selection via 5-fold cross-validation over patients (avoids tuning on the final test set) ---
rng = np.random.RandomState(42)
eval_patients = [p for p in patients if test_sets.get(p)]
shuffled = rng.permutation(eval_patients)
folds = np.array_split(shuffled, 5)

alphas = np.round(np.arange(0.0, 1.01, 0.1), 2)
alpha_scores = {a: [] for a in alphas}

for fold in folds:
    fold_set = set(fold)
    fold_test_sets = {p: v for p, v in test_sets.items() if p in fold_set}
    for a in alphas:
        hybrid_scores = a * CBF_n + (1 - a) * CF_n
        res = evaluate(hybrid_scores, U_train, patients, items, i_idx, fold_test_sets, K=K_EVAL)
        alpha_scores[a].append(res['NDCG@K'])

alpha_avg = {a: np.mean(v) for a, v in alpha_scores.items()}
best_alpha = max(alpha_avg, key=alpha_avg.get)

print('Alpha grid search (mean NDCG@10 across 5 folds):')
for a in alphas:
    marker = '  <-- best' if a == best_alpha else ''
    print(f'  alpha={a:.1f}: {alpha_avg[a]:.4f}{marker}')

Hybrid = best_alpha * CBF_n + (1 - best_alpha) * CF_n

with open('hybrid_alpha.pkl', 'wb') as f:
    pickle.dump({'best_alpha': best_alpha, 'alpha_avg': alpha_avg}, f)
np.save('hybrid_scores.npy', Hybrid)

# --- Final comparison across K values on the held-out test set ---
results = []
for K in [5, 10, 20]:
    for name, scores in [('Content-Based Filtering', CBF), ('Collaborative Filtering', CF),
                          (f'Hybrid (alpha={best_alpha:.1f})', Hybrid)]:
        res = evaluate(scores, U_train, patients, items, i_idx, test_sets, K=K)
        res['Model'] = name
        res['K'] = K
        results.append(res)

import pandas as pd
results_df = pd.DataFrame(results)[['Model','K','Precision@K','Recall@K','NDCG@K','HitRatio@K','N_patients_evaluated']]
results_df.to_csv('final_results.csv', index=False)
print('\nFinal comparison:')
print(results_df.to_string(index=False))
