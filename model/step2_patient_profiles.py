import pandas as pd
import numpy as np

DATA = 'synthea_data'

patients = pd.read_csv(f'{DATA}/patients.csv')
conditions = pd.read_csv(f'{DATA}/conditions.csv')
encounters = pd.read_csv(f'{DATA}/encounters.csv')

REF_DATE = pd.Timestamp('2026-07-01')  # snapshot date for age calc (dataset extends to mid-2026)

patients['BIRTHDATE'] = pd.to_datetime(patients['BIRTHDATE'])
patients['AGE'] = ((REF_DATE - patients['BIRTHDATE']).dt.days / 365.25)

# --- Condition categories: use the FULL condition vocabulary (201 distinct codes) so that
# item REASONDESCRIPTION values (which are almost all real clinical diagnoses) map cleanly
# onto the same feature space as patient conditions, instead of truncating to top-N and
# losing the overlap between what patients have and what interventions treat.
conditions['COND_CAT'] = conditions['DESCRIPTION']

patient_conditions = (conditions.drop_duplicates(['PATIENT','COND_CAT'])
                      .pivot_table(index='PATIENT', columns='COND_CAT', values='CODE',
                                   aggfunc=lambda x: 1, fill_value=0))
patient_conditions.columns = ['COND__' + c for c in patient_conditions.columns]

# --- Healthcare utilization features ---
util = encounters.groupby('PATIENT').agg(
    N_ENCOUNTERS=('Id','count'),
    TOTAL_CLAIM_COST=('TOTAL_CLAIM_COST','sum')
)

# --- Demographic feature frame ---
demo = patients.set_index('Id')[['AGE','GENDER','RACE','ETHNICITY','MARITAL',
                                  'INCOME','HEALTHCARE_EXPENSES','HEALTHCARE_COVERAGE']].copy()
demo['MARITAL'] = demo['MARITAL'].fillna('U')

demo_encoded = pd.get_dummies(demo, columns=['GENDER','RACE','ETHNICITY','MARITAL'], prefix=['SEX','RACE','ETH','MAR'])

# normalize continuous vars (min-max)
for col in ['AGE','INCOME','HEALTHCARE_EXPENSES','HEALTHCARE_COVERAGE']:
    mn, mx = demo_encoded[col].min(), demo_encoded[col].max()
    demo_encoded[col] = (demo_encoded[col] - mn) / (mx - mn + 1e-9)

profile = demo_encoded.join(util, how='left').fillna(0)
profile = profile.join(patient_conditions, how='left').fillna(0)

for col in ['N_ENCOUNTERS','TOTAL_CLAIM_COST']:
    mn, mx = profile[col].min(), profile[col].max()
    profile[col] = (profile[col] - mn) / (mx - mn + 1e-9)

print('Patient profile matrix shape:', profile.shape)
print('Feature columns sample:', list(profile.columns[:15]), '...')
print(profile.isna().sum().sum(), 'NaNs remaining')

profile.to_pickle('patient_profiles.pkl')
print('\nSaved patient_profiles.pkl')
