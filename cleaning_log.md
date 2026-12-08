# Cleaning Log
**Workora Healthcare & Pharmacy Data Analytics, Task 1: Healthcare Data Cleaning & Understanding**
Name: ______________ (add your name)

## Part B: Row count
| Count | Number and note |
|---|---|
| Rows in raw file | 1,220 |
| Exact duplicates removed | 14 (second copy of each removed) |
| Repeated PatientIDs resolved | 6 IDs, first record kept, other value logged below |
| Rows in clean file | 1,200 (1,200 unique PatientIDs) |

Conflicting IDs (kept value first, dropped value second): WKP-10040 HeartRate 77/83; WKP-10080 HeartRate 78/84; WKP-10125 BP 125/84 vs 119/84; WKP-10255 BP 130/74 vs 134/74; WKP-10748 BP 120/78 vs 126/78; WKP-10919 HeartRate 60/65. Nothing says which is correct, so the first record was kept.

## Part A: Problems and decisions (rows from the CleaningNote column)
| Problem | Column | Rows | Decision | Why |
|---|---|---|---|---|
| Exact duplicate rows | All | 14 | Removed | Counted a stay twice |
| Same PatientID, different values | HeartRate, BloodPressure | 6 | Kept first, logged other | Right value unknowable |
| Sex in many spellings | Sex | 26 | Female/Male | One spelling per category |
| Sex "Unknown" | Sex | 6 | Blank | Unknown = missing |
| Diagnosis spellings (CVA, T2DM, CHF, HTN, case) | Diagnosis | 24 | Named from ICD10 code | ICD10 has 8 clean codes |
| Yes/No spellings (yes, Y, YES) | FollowUpBooked | 7 | Yes/No | One spelling |
| DOB in 3 formats | DateOfBirth | 403 | YYYY-MM-DD | One comparable format |
| DOB blank | DateOfBirth | 7 | Left blank | Not guessed |
| Impossible DOB (31/02/1975, 1988-13-04, 2031-04-12 after admission) | DateOfBirth | 3 | Blank | Not a real/possible date |
| Admission/discharge reversed | Dates | 2 | Swapped back | Certain fix |
| LengthOfStay wrong | LengthOfStayDays | 8 | Recomputed from dates | Dates are the source |
| Age disagrees with DOB | Age | 12 | Recomputed from DOB | Birthday-aware calculation |
| BP numbers swapped | BloodPressure | 4 | Swapped back | Systolic must be higher |
| BP not believable (12/63, 111/6, 940/63) | BloodPressure | 3 | Bad value blank, other kept | Right value unknown |
| BP missing | BloodPressure | 20 | Left blank | Not invented |
| Dose in g | Dosage | 53 | x1000, unit mg | 1 g = 1000 mg exactly |
| Dose out of usual range (800 mg atorvastatin, 5000 mg metformin, 400 mg telmisartan, 50 mg amlodipine) | Dosage | 4 | DoseValue blank | Likely 10x slips, not certain |
| Dose missing | Dosage | 15 | Blank | DoseUnit still set (one unit per medicine) |
| Height in metres | HeightCm | 10 | x100 to cm | Certain |
| HbA1c in mmol/mol | HbA1c | 2 | Converted with %=mmol/mol/10.929+2.15 | Dictionary formula |
| HeartRate impossible (0, 8, 720) | HeartRate | 3 | Blank | Outside 35-180 |
| Weight impossible (0, 650) | WeightKg | 2 | Blank | Outside 30-200 |
| Died but Readmitted = Yes | Readmitted30Days | 2 | Blank | Logically impossible |
| Missing values | HeartRate 10, WeightKg 12, HeightCm 8, ComorbidityCount 11 | 41 | Left blank | Not invented |
| HbA1c blank, not diabetes | HbA1c | 1,013 | Expected blank | Measured for diabetes only |
| HbA1c blank, diabetes | HbA1c | 17 (after dedup) | Left blank, flagged | Genuinely missing |

## Part C: Type conversions
| Column | Before | After | Method |
|---|---|---|---|
| Sex | F, male, " Female", MALE, Unknown | Female / Male / blank | strip, lower, map |
| DateOfBirth | 1967-08-23, 23/08/1967, 23 Aug 1967 | YYYY-MM-DD | try 3 formats, invalid -> blank |
| BloodPressure | 128/82 mmHg | Systolic, Diastolic (ints) | regex |
| Dosage | 500mg, 0.5 g, 500 MG | DoseValue + DoseUnit (mg/mcg/units) | regex, g -> mg |
| HeightCm | 1.62 | 162 | x100 if < 3 |
| HbA1c | 53 (mmol/mol) | 7.0 (%) | formula |
| Other | Diagnosis, Yes/No columns, dates | standardised | maps / to_datetime |

## Part D: Descriptive statistics
See `summary_statistics.txt` (numeric: count, missing, mean, median, SD, min, max; categoricals: n and %).

## Part E: Findings
1. Stroke (median 12 days) and heart failure (11) stays were longest, vs 7 days overall; asthma was shortest at 3.
2. Heart failure had the highest 30-day readmission rate (22.4%) followed by COPD (18.8%), against 11.8% overall.
3. 74.6% of stays had a follow-up booked; 67.2% improved and 3.0% (36 stays) ended in death.
