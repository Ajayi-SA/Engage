import pandas as pd
import numpy as np
import pickle
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({'font.size': 11, 'figure.dpi': 150})

with open('split_data.pkl','rb') as f:
    sd = pickle.load(f)
patients, items = sd['patients'], sd['items']
U_train = sd['U_train']

CBF = np.load('cbf_scores.npy')
CF = np.load('cf_scores.npy')
HYB = np.load('hybrid_scores.npy')
item_catalog = pd.read_pickle('item_catalog.pkl')

# ---------- 1. Hybrid score distribution (masked, top recommendation per patient) ----------
masked = HYB.copy()
masked[U_train > 0] = -np.inf
top_scores = np.max(masked, axis=1)
top_scores = top_scores[np.isfinite(top_scores)]

fig, ax = plt.subplots(figsize=(6.2, 4))
ax.hist(top_scores, bins=20, color='#B5872C', edgecolor='white')
ax.set_xlabel('Top Hybrid Recommendation Score')
ax.set_ylabel('Number of Patients')
ax.set_title('Figure A1: Distribution of Each Patient\u2019s\nTop-Ranked Hybrid Recommendation Score')
fig.tight_layout()
fig.savefig('supp_shots/A1_hybrid_top_score_dist.png')
plt.close(fig)

# ---------- 2. Coverage analysis: how many patients get >=N recommendations per model ----------
def coverage_counts(scores):
    m = scores.copy()
    m[U_train > 0] = -np.inf
    counts = np.sum(np.isfinite(m) & (m > 0), axis=1)
    return counts

cov_cbf = coverage_counts(CBF)
cov_cf = coverage_counts(CF)
cov_hyb = coverage_counts(HYB)

thresholds = [1, 3, 5, 8]
rows = []
for label, cov in [('Content-Based', cov_cbf), ('Collaborative', cov_cf), ('Hybrid', cov_hyb)]:
    row = {'Model': label}
    for t in thresholds:
        row[f'>={t} recs'] = f"{(cov >= t).sum()} ({(cov >= t).mean()*100:.1f}%)"
    rows.append(row)
coverage_df = pd.DataFrame(rows)
coverage_df.to_csv('supp_shots/coverage_table.csv', index=False)
print(coverage_df.to_string(index=False))

fig, ax = plt.subplots(figsize=(6.5, 4))
x = np.arange(len(thresholds))
width = 0.25
for i, (label, cov, color) in enumerate([('Content-Based', cov_cbf, '#A85238'), ('Collaborative', cov_cf, '#2E655F'), ('Hybrid', cov_hyb, '#B5872C')]):
    pct = [ (cov >= t).mean()*100 for t in thresholds ]
    ax.bar(x + (i-1)*width, pct, width, label=label, color=color)
ax.set_xticks(x); ax.set_xticklabels([f'\u2265{t}' for t in thresholds])
ax.set_xlabel('Minimum number of non-zero recommendations')
ax.set_ylabel('% of patients meeting threshold')
ax.set_title('Figure A2: Recommendation Coverage by Engine')
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig('supp_shots/A2_coverage_chart.png')
plt.close(fig)

# ---------- 3. Top 10 most frequently recommended interventions (Hybrid, top-8 per patient) ----------
from collections import Counter
counter = Counter()
for i in range(len(patients)):
    m = HYB[i].copy()
    m[U_train[i] > 0] = -np.inf
    top8 = np.argsort(m)[::-1][:8]
    for j in top8:
        if np.isfinite(m[j]) and m[j] > 0:
            counter[items[j]] += 1

top10 = counter.most_common(10)
top10_df = pd.DataFrame([
    {'Intervention': item_catalog.set_index('ITEM_ID').loc[iid, 'DESCRIPTION'] if iid in item_catalog.set_index('ITEM_ID').index else iid,
     'Type': item_catalog.set_index('ITEM_ID').loc[iid, 'SOURCE_TYPE'] if iid in item_catalog.set_index('ITEM_ID').index else '',
     'Patients recommended to': cnt}
    for iid, cnt in top10
])
top10_df.to_csv('supp_shots/top10_recommended.csv', index=False)
print()
print(top10_df.to_string(index=False))

fig, ax = plt.subplots(figsize=(7.5, 5))
labels = [d[:45] + ('...' if len(d) > 45 else '') for d in top10_df['Intervention']]
ax.barh(labels[::-1], top10_df['Patients recommended to'][::-1], color='#B5872C')
ax.set_xlabel('Number of patients recommended to')
ax.set_title('Figure A3: Ten Most Frequently Recommended Interventions\n(Hybrid Engine, Top-8 per Patient)')
fig.tight_layout()
fig.savefig('supp_shots/A3_top10_recommended.png')
plt.close(fig)

# ---------- 4. Condition-vocabulary coverage stat (for cold-start discussion) ----------
condition_vocab_size = 201
mapped_reasons = item_catalog['REASONDESCRIPTION'].dropna().nunique()
print()
print(f"Distinct conditions with at least one mapped intervention: {mapped_reasons} / {condition_vocab_size} "
      f"({mapped_reasons/condition_vocab_size*100:.1f}%)")

print('\nAll additional-analysis assets saved to supp_shots/')
