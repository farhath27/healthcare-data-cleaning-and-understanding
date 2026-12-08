"""
Workora Healthcare & Pharmacy Data Analytics - Task 1
Healthcare Data Cleaning & Understanding
Runs from patients_admissions_raw.csv to patients_clean.csv with no hand edits.
Usage:  python clean_healthcare_data.py
"""
import numpy as np
import pandas as pd

RAW_FILE, CLEAN_FILE, SUMMARY_FILE = 'patients_admissions_raw.csv', 'patients_clean.csv', 'summary_statistics.txt'

raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)   # everything as text: nothing silently converted
df = raw.copy()
df['CleaningNote'] = ''
LOG = []                                                        # (problem, rows) for the cleaning log

def note(mask, text):
    mask = mask.fillna(False).astype(bool)
    df.loc[mask, 'CleaningNote'] += text + '; '
    LOG.append((text, int(mask.sum())))

print('Raw shape:', raw.shape)

# ---------------- 1. Profile: missing values ----------------
blank = (raw.apply(lambda s: s.str.strip()) == '').sum()
print('\nBlank values per column:\n', blank[blank > 0])
diab = raw['ICD10'] == 'E11'
print('HbA1c blank, diabetes stays (missing):', (raw.loc[diab, 'HbA1c'] == '').sum())
print('HbA1c blank, other stays (expected):', (raw.loc[~diab, 'HbA1c'] == '').sum())
print('HbA1c filled, non-diabetes stays:', (raw.loc[~diab, 'HbA1c'] != '').sum())

# ---------------- 2. Duplicates ----------------
n_raw = len(df)
exact = df.drop(columns='CleaningNote').duplicated()
print('\nExact duplicate rows removed:', exact.sum())
df = df[~exact].copy()

twice = df[df['PatientID'].duplicated(keep=False)]
conflicts = []
for pid, pair in twice.groupby('PatientID'):
    differ = [c for c in df.columns if c != 'CleaningNote' and pair[c].nunique() > 1]
    conflicts.append((pid, {c: pair[c].tolist() for c in differ}))
    print(pid, {c: pair[c].tolist() for c in differ})
n_conflict_ids = twice['PatientID'].nunique()
note(df['PatientID'].isin(twice['PatientID']), 'Two records for this PatientID, first kept')
n_after_exact = len(df)
df = df.drop_duplicates(subset='PatientID', keep='first').copy()
print('Rows:', len(df), '| unique PatientIDs:', df['PatientID'].nunique())
raw_aligned = raw.loc[df.index]          # raw values of the kept rows (for comparison)

# ---------------- 3. Text columns ----------------
sex = df['Sex'].str.strip().str.lower().map({'f': 'Female', 'female': 'Female', 'm': 'Male', 'male': 'Male'})
note(sex.notna() & sex.ne(df['Sex']), 'Sex spelling')
note(sex.isna(), 'Sex unknown or missing, set blank')
df['Sex'] = sex

CODES = {'E11': 'Type 2 Diabetes', 'I10': 'Hypertension', 'I50': 'Heart Failure', 'J44': 'COPD',
         'J45': 'Asthma', 'J18': 'Pneumonia', 'N18': 'Chronic Kidney Disease', 'I63': 'Stroke'}
named = df['ICD10'].str.strip().map(CODES)
assert named.notna().all()
note(named.ne(df['Diagnosis']), 'Diagnosis spelling (named from ICD10)')
df['Diagnosis'] = named

YES_NO = {'yes': 'Yes', 'y': 'Yes', 'no': 'No', 'n': 'No'}
for col in ['FollowUpBooked', 'Readmitted30Days']:
    tidy = df[col].str.strip().str.lower().map(YES_NO)
    note(tidy.ne(df[col]) & tidy.notna(), col + ' spelling')
    df[col] = tidy
for col in ['HospitalSite', 'TreatmentOutcome', 'DischargeDisposition', 'PrimaryMedication', 'ICD10']:
    df[col] = df[col].str.strip()

# ---------------- 4. Dates ----------------
def parse_dob(text):
    text = str(text).strip()
    for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%d %b %Y']:
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            pass
    return pd.NaT

for col in ['AdmissionDate', 'DischargeDate']:
    df[col] = pd.to_datetime(df[col], format='%Y-%m-%d')
pair = ['AdmissionDate', 'DischargeDate']
backwards = df['DischargeDate'] < df['AdmissionDate']
note(backwards, 'Admission and discharge dates swapped back')
df.loc[backwards, pair] = df.loc[backwards, pair[::-1]].to_numpy()

dob = df['DateOfBirth'].apply(parse_dob)
missing_dob = df['DateOfBirth'].str.strip().eq('')
unreadable = dob.isna() & ~missing_dob
future = dob > df['AdmissionDate']
print('\nImpossible DOB:', df.loc[unreadable, 'DateOfBirth'].tolist())
print('Born after admission:', df.loc[future, 'DateOfBirth'].tolist())
note(unreadable | future, 'DateOfBirth impossible, set blank')
note(missing_dob, 'DateOfBirth missing')
note(~missing_dob & ~unreadable & ~future & df['DateOfBirth'].str.strip().ne(dob.dt.strftime('%Y-%m-%d')),
     'DateOfBirth format changed to YYYY-MM-DD')
df['DateOfBirth'] = dob.mask(future)

stay = (df['DischargeDate'] - df['AdmissionDate']).dt.days
typed = pd.to_numeric(df['LengthOfStayDays'], errors='coerce')
note(stay.ne(typed), 'LengthOfStayDays worked out from the dates')
df['LengthOfStayDays'] = stay

adm, born = df['AdmissionDate'], df['DateOfBirth']
not_yet = (adm.dt.month < born.dt.month) | ((adm.dt.month == born.dt.month) & (adm.dt.day < born.dt.day))
age = adm.dt.year - born.dt.year - not_yet.astype(int)
typed = pd.to_numeric(df['Age'], errors='coerce')
note(age.notna() & age.ne(typed), 'Age worked out from DateOfBirth')
df['Age'] = age.fillna(typed)

# ---------------- 5. Blood pressure ----------------
bp = df['BloodPressure'].str.extract(r'(\d+)\s*/\s*(\d+)')
df['Systolic'] = pd.to_numeric(bp[0]); df['Diastolic'] = pd.to_numeric(bp[1])
note(df['BloodPressure'].str.strip().eq(''), 'BloodPressure missing')
s, d = df['Systolic'], df['Diastolic']
swapped = (s < d) & d.between(70, 250) & s.between(40, 150)
note(swapped, 'Blood pressure numbers swapped back')
cols = ['Systolic', 'Diastolic']
df.loc[swapped, cols] = df.loc[swapped, cols[::-1]].to_numpy()
bad_s = df['Systolic'].notna() & ~df['Systolic'].between(70, 250)
bad_d = df['Diastolic'].notna() & ~df['Diastolic'].between(40, 150)
print('Not believable BP:', df.loc[bad_s | bad_d, 'BloodPressure'].tolist())
note(bad_s | bad_d, 'Blood pressure value not believable, set blank')
df.loc[bad_s, 'Systolic'] = np.nan; df.loc[bad_d, 'Diastolic'] = np.nan
# systolic must exceed diastolic where both survive
inv = df['Systolic'].notna() & df['Diastolic'].notna() & (df['Systolic'] <= df['Diastolic'])
note(inv, 'Systolic not above diastolic, both set blank')
df.loc[inv, cols] = np.nan

# ---------------- 6. Dosage ----------------
note(df['Dosage'].str.strip().eq(''), 'Dosage missing')
dose = df['Dosage'].str.strip().str.extract(r'^([0-9.]+)\s*([A-Za-z]+)$')
df['DoseValue'] = pd.to_numeric(dose[0]); df['DoseUnit'] = dose[1].str.lower()
grams = df['DoseUnit'] == 'g'
note(grams, 'Dose in g changed to mg')
df.loc[grams, 'DoseValue'] = (df.loc[grams, 'DoseValue'] * 1000).round(3)
df.loc[grams, 'DoseUnit'] = 'mg'
print('\n', pd.crosstab(df['PrimaryMedication'], df['DoseUnit']))
# Ceftriaxone, usual 1-2 g: converted to mg above. All else in its own unit.
USUAL = {'Metformin': (500, 1000), 'Glimepiride': (1, 8), 'Insulin glargine': (2, 80),
         'Amlodipine': (2.5, 10), 'Telmisartan': (20, 80), 'Furosemide': (20, 80),
         'Bisoprolol': (1.25, 10), 'Tiotropium': (2.5, 18), 'Budesonide': (100, 800),
         'Salbutamol': (100, 200), 'Amoxicillin-clavulanate': (375, 1000),
         'Ceftriaxone': (1000, 2000), 'Sevelamer': (800, 1600), 'Aspirin': (75, 325),
         'Atorvastatin': (10, 80), 'Clopidogrel': (75, 600)}
low = df['PrimaryMedication'].map(lambda m: USUAL[m][0]); high = df['PrimaryMedication'].map(lambda m: USUAL[m][1])
odd = df['DoseValue'].notna() & ~df['DoseValue'].between(low, high)
print(df.loc[odd, ['PatientID', 'PrimaryMedication', 'Dosage']])
note(odd, 'Dose outside the usual range, set blank')
df.loc[odd, 'DoseValue'] = np.nan
df.loc[df['DoseValue'].isna(), 'DoseUnit'] = df['PrimaryMedication'].map(
    {'Insulin glargine': 'units', 'Tiotropium': 'mcg', 'Budesonide': 'mcg', 'Salbutamol': 'mcg'}).fillna('mg')

# ---------------- 7. Range and logic checks ----------------
for col in ['HeartRate', 'WeightKg', 'HeightCm', 'HbA1c', 'ComorbidityCount', 'PriorAdmissions12M']:
    if col != 'HbA1c':   # HbA1c blanks handled below: expected outside diabetes
        note(df[col].astype(str).str.strip().eq(''), col + ' missing')
    df[col] = pd.to_numeric(df[col], errors='coerce')
metres = df['HeightCm'] < 3
note(metres, 'Height in metres changed to cm')
df.loc[metres, 'HeightCm'] = (df.loc[metres, 'HeightCm'] * 100).round()
mmol = df['HbA1c'] > 20
note(mmol, 'HbA1c in mmol/mol changed to %')
df.loc[mmol, 'HbA1c'] = (df.loc[mmol, 'HbA1c'] / 10.929 + 2.15).round(1)
# HbA1c is measured for diabetes stays only
note(df['HbA1c'].isna() & (df['ICD10'] == 'E11'), 'HbA1c missing for a diabetes stay (not expected)')
nd = df['HbA1c'].notna() & (df['ICD10'] != 'E11')
note(nd, 'HbA1c recorded for non-diabetes stay (kept, flagged)')   # flagged only; none expected

died = df['DischargeDisposition'].eq('Died') & df['Readmitted30Days'].eq('Yes')
note(died, 'Died yet readmitted, Readmitted30Days set blank')
df.loc[died, 'Readmitted30Days'] = np.nan

RULES = {'Age': (18, 100), 'HeartRate': (35, 180), 'WeightKg': (30, 200), 'HeightCm': (130, 210),
         'HbA1c': (4, 18), 'ComorbidityCount': (0, 10), 'PriorAdmissions12M': (0, 12), 'LengthOfStayDays': (0, 60)}
for col, (lo, hi) in RULES.items():
    bad = df[col].notna() & ~df[col].between(lo, hi)
    print(col, 'out of range:', sorted(df.loc[bad, col]))
    note(bad, col + ' not believable, set blank')
    df.loc[bad, col] = np.nan
for col, lo, hi in [('AdmissionDate', '2025-01-06', '2026-06-30')]:
    assert df[col].between(lo, hi).all()

# ---------------- 8. Save ----------------
ORDER = ['PatientID', 'DateOfBirth', 'Age', 'Sex', 'HospitalSite', 'AdmissionDate', 'DischargeDate', 'Diagnosis',
         'ICD10', 'PrimaryMedication', 'DoseValue', 'DoseUnit', 'Systolic', 'Diastolic', 'HeartRate', 'WeightKg',
         'HeightCm', 'HbA1c', 'ComorbidityCount', 'PriorAdmissions12M', 'LengthOfStayDays', 'TreatmentOutcome',
         'DischargeDisposition', 'FollowUpBooked', 'Readmitted30Days', 'CleaningNote']
WHOLE = ['Age', 'Systolic', 'Diastolic', 'HeartRate', 'HeightCm', 'ComorbidityCount', 'PriorAdmissions12M', 'LengthOfStayDays']
clean = df[ORDER].copy()
clean[WHOLE] = clean[WHOLE].round().astype('Int64')
for col in ['DateOfBirth', 'AdmissionDate', 'DischargeDate']:
    clean[col] = clean[col].dt.strftime('%Y-%m-%d')
clean['CleaningNote'] = clean['CleaningNote'].str.rstrip('; ')
clean['DoseValue'] = clean['DoseValue'].map(lambda v: '' if pd.isna(v) else ('%g' % v))
clean.to_csv(CLEAN_FILE, index=False)

check = pd.read_csv(CLEAN_FILE)
print('\nSaved', CLEAN_FILE, check.shape, '| one row per PatientID:', check['PatientID'].is_unique)
counts = check['CleaningNote'].dropna().str.split('; ').explode().value_counts()
print('\nCleaningNote counts (for Part A of the log):\n', counts)

# ---------------- 9. Descriptive statistics ----------------
out = []
num = ['Age', 'Systolic', 'Diastolic', 'HeartRate', 'WeightKg', 'HeightCm', 'HbA1c', 'ComorbidityCount',
       'PriorAdmissions12M', 'LengthOfStayDays', 'DoseValue']
tab = check[num].describe().T[['count', 'mean', '50%', 'std', 'min', 'max']]
tab.insert(1, 'missing', check[num].isna().sum())
tab.columns = ['count', 'missing', 'mean', 'median', 'sd', 'min', 'max']
out.append('NUMERIC SUMMARY (clean file; HbA1c is diabetes stays only; DoseValue is in each medicine\'s own unit)\n'
           + tab.round(2).to_string())
for col in ['Sex', 'Diagnosis', 'HospitalSite', 'TreatmentOutcome', 'DischargeDisposition', 'FollowUpBooked', 'Readmitted30Days']:
    n = check[col].value_counts(dropna=False)
    out.append(f'\n{col}\n' + pd.DataFrame({'n': n, '%': (n / len(check) * 100).round(1)}).to_string())
out.append('\nMedian length of stay by diagnosis\n' + check.groupby('Diagnosis')['LengthOfStayDays'].median().sort_values().to_string())
out.append('\nReadmission rate by diagnosis (%)\n' + (check.assign(r=check['Readmitted30Days'].eq('Yes').where(check['Readmitted30Days'].notna()))
           .groupby('Diagnosis')['r'].mean().mul(100).round(1).sort_values().to_string()))
out.append('\nMedian LOS overall: %s' % check['LengthOfStayDays'].median())
out.append('\nDose unit per medicine\n' + check.groupby('PrimaryMedication')['DoseUnit'].unique().to_string())
open(SUMMARY_FILE, 'w').write('\n'.join(out))
print('\n'.join(out))

# ---------------- 10. Integrity checks ----------------
assert check['PatientID'].is_unique
assert (check['LengthOfStayDays'] == (pd.to_datetime(check['DischargeDate']) - pd.to_datetime(check['AdmissionDate'])).dt.days).all()
assert (check['DischargeDate'] >= check['AdmissionDate']).all()
k = check.dropna(subset=['DateOfBirth'])
assert (k['DateOfBirth'] < k['AdmissionDate']).all()
k = check.dropna(subset=['Systolic', 'Diastolic']); assert (k['Systolic'] > k['Diastolic']).all()
assert check.loc[check['ICD10'] != 'E11', 'HbA1c'].isna().all()
assert not ((check['DischargeDisposition'] == 'Died') & (check['Readmitted30Days'] == 'Yes')).any()
for col, (lo, hi) in RULES.items():
    assert check[col].dropna().between(lo, hi).all(), col
print('\nAll integrity checks passed. Exact copies:', int(exact.sum()), '| repeated IDs resolved:', n_conflict_ids,
      '| rows raw/clean:', n_raw, len(check))
