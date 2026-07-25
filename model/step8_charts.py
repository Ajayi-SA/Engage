import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({'font.size': 11, 'figure.dpi': 150})

patients = pd.read_csv('synthea_data/patients.csv')
conditions = pd.read_csv('synthea_data/conditions.csv')
encounters = pd.read_csv('synthea_data/encounters.csv')
patient_item = pd.read_pickle('patient_item.pkl')

bd = pd.to_datetime(patients['BIRTHDATE'])
age = (pd.Timestamp('2026-07-01') - bd).dt.days / 365.25

# --- Fig A: Age distribution ---
fig, ax = plt.subplots(figsize=(6, 4))
ax.hist(age, bins=20, color='#4C72B0', edgecolor='white')
ax.set_xlabel('Patient Age (years)')
ax.set_ylabel('Number of Patients')
ax.set_title('Figure 3: Distribution of Patient Age')
fig.tight_layout()
fig.savefig('figs/fig3_age_distribution.png')
plt.close(fig)

# --- Fig B: Gender and Race ---
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
patients['GENDER'].value_counts().plot(kind='bar', ax=axes[0], color='#55A868')
axes[0].set_title('(a) Gender Distribution')
axes[0].set_xlabel('Gender'); axes[0].set_ylabel('Number of Patients')
axes[0].tick_params(axis='x', rotation=0)

patients['RACE'].value_counts().plot(kind='bar', ax=axes[1], color='#C44E52')
axes[1].set_title('(b) Race Distribution')
axes[1].set_xlabel('Race'); axes[1].set_ylabel('Number of Patients')
axes[1].tick_params(axis='x', rotation=30)
fig.suptitle('Figure 4: Demographic Composition of the Dataset')
fig.tight_layout()
fig.savefig('figs/fig4_demographics.png')
plt.close(fig)

# --- Fig C: Top 15 conditions ---
top15 = conditions['DESCRIPTION'].value_counts().head(15).sort_values()
fig, ax = plt.subplots(figsize=(7, 5))
top15.plot(kind='barh', ax=ax, color='#8172B2')
ax.set_xlabel('Number of Occurrences')
ax.set_title('Figure 5: Fifteen Most Frequent Diagnosed Conditions')
fig.tight_layout()
fig.savefig('figs/fig5_top_conditions.png')
plt.close(fig)

# --- Fig D: Encounter class distribution ---
fig, ax = plt.subplots(figsize=(7, 4))
encounters['ENCOUNTERCLASS'].value_counts().plot(kind='bar', ax=ax, color='#64B5CD')
ax.set_xlabel('Encounter Class'); ax.set_ylabel('Number of Encounters')
ax.set_title('Figure 6: Distribution of Healthcare Encounter Types')
ax.tick_params(axis='x', rotation=30)
fig.tight_layout()
fig.savefig('figs/fig6_encounter_classes.png')
plt.close(fig)

# --- Fig E: Interactions per patient (histogram) ---
per_patient = patient_item.groupby('PATIENT').size()
fig, ax = plt.subplots(figsize=(6, 4))
ax.hist(per_patient, bins=20, color='#DD8452', edgecolor='white')
ax.set_xlabel('Number of Distinct Interventions Received')
ax.set_ylabel('Number of Patients')
ax.set_title('Figure 7: Distribution of Interventions per Patient')
fig.tight_layout()
fig.savefig('figs/fig7_interactions_per_patient.png')
plt.close(fig)

# --- Fig F: Item catalog composition ---
item_catalog = pd.read_pickle('item_catalog.pkl')
fig, ax = plt.subplots(figsize=(5, 4))
item_catalog['SOURCE_TYPE'].value_counts().plot(kind='bar', ax=ax, color='#4C72B0')
ax.set_xlabel('Intervention Source Type'); ax.set_ylabel('Number of Unique Interventions')
ax.set_title('Figure 8: Composition of the Intervention Catalog (n=418)')
ax.tick_params(axis='x', rotation=0)
fig.tight_layout()
fig.savefig('figs/fig8_catalog_composition.png')
plt.close(fig)

print('EDA figures saved to figs/')

# --- Fig G: Model comparison bar chart (K=10) ---
results_df = pd.read_csv('final_results.csv')
r10 = results_df[results_df['K'] == 10].set_index('Model')[['Precision@K','Recall@K','NDCG@K','HitRatio@K']]

fig, ax = plt.subplots(figsize=(9, 5))
r10.T.plot(kind='bar', ax=ax, color=['#C44E52','#4C72B0','#55A868'])
ax.set_ylabel('Score')
ax.set_title('Figure 9: Model Performance Comparison at K=10')
ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
ax.legend(title='Model', bbox_to_anchor=(1.02, 1), loc='upper left')
fig.tight_layout()
fig.savefig('figs/fig9_model_comparison_k10.png')
plt.close(fig)

# --- Fig H: Alpha tuning curve ---
import pickle
with open('hybrid_alpha.pkl','rb') as f:
    hyb = pickle.load(f)
alphas = sorted(hyb['alpha_avg'].keys())
vals = [hyb['alpha_avg'][a] for a in alphas]
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.plot(alphas, vals, marker='o', color='#4C72B0')
best_a = hyb['best_alpha']
ax.axvline(best_a, color='#C44E52', linestyle='--', label=f'Best alpha = {best_a}')
ax.set_xlabel('alpha (weight on Content-Based Filtering)')
ax.set_ylabel('Mean NDCG@10 (5-fold CV)')
ax.set_title('Figure 10: Hybrid Weighting Coefficient (alpha) Tuning')
ax.legend()
fig.tight_layout()
fig.savefig('figs/fig10_alpha_tuning.png')
plt.close(fig)

# --- Fig I: Precision/Recall across K for all models ---
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
for metric, ax in zip(['Precision@K','Recall@K'], axes):
    for model in results_df['Model'].unique():
        sub = results_df[results_df['Model'] == model]
        ax.plot(sub['K'], sub[metric], marker='o', label=model)
    ax.set_xlabel('K'); ax.set_ylabel(metric)
    ax.set_title(metric)
axes[0].legend(fontsize=8)
fig.suptitle('Figure 11: Precision@K and Recall@K Across Recommendation List Sizes')
fig.tight_layout()
fig.savefig('figs/fig11_precision_recall_curves.png')
plt.close(fig)

print('Model evaluation figures saved to figs/')
