# Detection and localization of surgically resectable cancers with a multi-analyte blood test (CancerSEEK)

**Folder:** `02_Cohen_2018_CancerSEEK` · **Field:** Oncology / cancer diagnostics (liquid biopsy) · **Design:** Case-control diagnostic accuracy study: 1005 stage I-III cancer patients (8 types) vs 812 healthy controls; logistic regression on ctDNA mutations and 8 proteins, evaluated by 10x 10-fold cross-validation; random forest for tissue localization.

**Recommendation:** Minor revision · **Confidence:** High

*How to read it. Every quote was found in the file and on the page shown (pages of the PDF file) and is copied from its text layer, line-break hyphens included; its label says whether it matches word for word, and the code after the page, such as A:4.6, marks the block of text. Every suspicion that accuses the authors goes to a second model, the defender, which looks for an innocent explanation: “confirmed after review” means the suspicion held, “unconfirmed” that it became a question for the authors, and “no adversarial review” marks what accuses no one, such as missing information. The defender sees only excerpts of the text around the quotes: when it says something does not appear in these fragments, it means those excerpts, not the whole folder. `basis audit` checks every quote again without calling any model.*

## 1. Summary

The study asks whether a blood test combining circulating-tumor DNA mutations (61 amplicons, 16 genes) and eight protein biomarkers can detect and localize common cancers before metastasis. CancerSEEK was applied to 1005 patients with nonmetastatic stage I-III cancers of eight types and 812 healthy controls. A logistic regression classifier was evaluated by repeated 10-fold cross-validation, and a random forest predicted tissue of origin. Median sensitivity was 70% (33% breast to 98% ovary) at >99% specificity (7/812 false positives); stage I sensitivity was 43%. Cancer site was localized to two sites in a median 83% of positives. The authors note limitations: symptomatic cases, healthy controls only, no independent validation set, and non-representative cancer mix; prospective studies are needed.

## 2. Main claims

1. **CancerSEEK detects eight common cancer types with a median sensitivity of 70% at >99% specificity.** — Verified · central claim

   > “The median sensitivity of CancerSEEK among the eight cancer types evaluated was 70% (P < 10−96 one-sided binomial test) and ranged from 98% in ovarian cancers to 33% in breast cancers (Fig. 2C).”  
   > — *paper.pdf, page 3 · A:3.2* (exact quote)

2. **Sensitivity is 69 to 98% for five cancer types without average-risk screening tests (ovary, liver, stomach, pancreas, esophagus).** — Verified · central claim

   > “The sensitivities ranged from 69 to 98% for the detection of five cancer types (ovary, liver, stomach, pancreas, and esophagus) for which there are no screening tests available for average-risk individuals.”  
   > — *paper.pdf, page 1 · A:1.4* (exact quote)

3. **Specificity is greater than 99%, with only 7 of 812 healthy controls testing positive.** — Verified · central claim

   > “>99%; only 7 of the 812 individuals without known cancers scored positive.”  
   > — *paper.pdf, page 3 · A:3.3* (exact quote)

4. **CancerSEEK localizes the cancer to a small number of anatomic sites (two sites in a median 83%; one organ in 63%) of test-positive patients.** — Verified · central claim

   > “we were able to localize the source of the cancer to two anatomic sites in a median of 83% of these patients (P < 10−77 one-sided binomial test) (Fig. 3 and table S8).”  
   > — *paper.pdf, page 3 · A:3.8* (exact quote)

5. **Sensitivity is lower for stage I (43%) than stage II (73%) and III (78%) cancers.** — Verified · secondary claim

   > “The median sensitivity of CancerSEEK was 73% for the most common stage evaluated (stage II), similar (78%) for stage III cancers, and lower (43%) for stage I cancers (Fig. 2B).”  
   > — *paper.pdf, page 3 · A:3.6* (exact quote)

6. **Plasma mutations match the primary tumor mutation in 90% of 153 cases with significant ctDNA.** — Verified · secondary claim

   > “We found that the mutation in the plasma was identical to a mutation found in the primary tumor of the same individual in 138 (90%) of these 153 cases (table S7).”  
   > — *paper.pdf, page 3 · A:3.7* (exact quote)

7. **Sensitivity weighted to US incidence would be 55% overall, and screening-setting sensitivity is likely lower than reported.** — Verified · secondary claim

   > “When weighted for actual incidence in the United States, we estimate the sensitivity of CancerSEEK to be 55% among all eight cancer types.”  
   > — *paper.pdf, page 4 · A:4.4* (exact quote)

## 3. Evidence check

### A1. CancerSEEK detects eight common cancer types with a median sensitivity of 70% at >99% specificity.

**Verdict:** Verified · **Confidence:** High · Central claim

*A figure of this claim was recalculated from the folder's data and matches.*

The text, figure legend and the authors' code outputs are consistent with a cross-validated median sensitivity of about 70% across eight cancer types and specificity above 99% (7/812 false positives, about 99.1%). The claim is stated for the studied cohort, and the main limits (known cancers, healthy controls, no independent test set) are acknowledged by the authors.

**Verified evidence**

- **For**

  > “The median sensitivity of CancerSEEK among the eight cancer types evaluated was 70% (P < 10−96 one-sided binomial test) and ranged from 98% in ovarian cancers to 33% in breast cancers (Fig. 2C).”  
  > — *paper.pdf, page 3 · A:3.2* (exact quote)

- **For**

  > “>99%; only 7 of the 812 individuals without known cancers scored positive.”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

- **Context**

  > “The mean sensitivities and specificities were determined by 10 iterations of 10-fold cross-validations.”  
  > — *paper.pdf, page 3 · A:3.1* (exact quote)

- **Context**

  > “The red point on the curve indicates the test’s average performance (62%) at >99% specificity.”  
  > — *paper.pdf, page 3 · A:3.11* (exact quote)

- **Context**

  > “we were not able to use a completely independent set of cases for testing, which would have been optimal.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **For**

  > “Sensitivity: 0.6287562”  
  > — *descargas/github-cristomasetti-CancerSEEKv1/Results/ResultSummary.txt, page 1 · S2:1.1* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Specificity from 7 false positives among 812 controls | `(812-7)/812*100` | 99.1379 | >99% | yes |

**Checks with the folder's data** (section 4)

- Check 2: Compute the median sensitivity across the eight cancer types from Table S4 (reported: 70%). — reported 70%, recalculated 70.4659 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): No fully independent validation set was used. The authors acknowledge this, and the cross-validated estimates may be optimistic; the claim describes the studied sample and is stated as such.

  > “we were not able to use a completely independent set of cases for testing, which would have been optimal.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)


**Alternative readings considered**

- The 70% figure is a median across cancer types, while the 62% overall figure in Fig. 2A is pooled over all patients; these are different summaries, not a contradiction.
- Cross-validation gives an out-of-sample estimate, so the sensitivity is not simply fitted to the training data.

### A2. Sensitivity is 69 to 98% for five cancer types without average-risk screening tests (ovary, liver, stomach, pancreas, esophagus).

**Verdict:** Verified · **Confidence:** High · Central claim

*A figure of this claim was recalculated from the folder's data and matches.*

The text consistently reports 98% for ovary as the maximum and 69 to 98% for the five cancer types in both the abstract and the discussion. The ovary maximum is confirmed in A:3.2. The lower bound of 69% could not be confirmed directly from the per-type table or figure available. Nothing in the folder contradicts the claim, and the claim is limited to the studied sample. I lean toward verified, with the unconfirmed lower bound noted as a minor gap.

**Verified evidence**

- **Context**

  > “The sensitivities ranged from 69 to 98% for the detection of five cancer types (ovary, liver, stomach, pancreas, and esophagus)”  
  > — *paper.pdf, page 1 · A:1.4* (exact quote)

- **For**

  > “ranged from 98% in ovarian cancers to 33% in breast cancers (Fig. 2C).”  
  > — *paper.pdf, page 3 · A:3.2* (exact quote)

- **Context**

  > “This weighting would not affect the high sensitivities of CancerSEEK (69 to 98%) to detect five cancer types”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **Context**

  > “The features of the test that were most im-portant to the algorithm were the presence of a ctDNA mutation”  
  > — *paper.pdf, page 3 · A:3.4* (exact quote)

**Checks with the folder's data** (section 4)

- Check 3: Compute ovarian cancer sensitivity (reported: 98%, top of range). — reported 98%, recalculated 98.1481 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): Fig. 2C and the per-type sensitivities were not available in the text provided, so the 69% lower bound and the individual values for liver, stomach, pancreas and esophagus could not be confirmed against a table or figure within the pages given. The 98% for ovary is confirmed in the text.
- **Missing information, minor** (no adversarial review): The paper states that no fully independent test set was used, so the per-type sensitivities are cross-validated estimates only, and the 95% confidence intervals for each type are not reported in the text.

  > “we were not able to use a completely independent set of cases for testing, which would have been optimal.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)


**Alternative readings considered**

- The 69 to 98% range may be a restricted summary of the per-type sensitivities in Fig. 2C, which are in a figure not shown in the pages provided.
- The statement describes sensitivities in the studied sample, so it does not claim generalization to average-risk screening populations.
- The sensitivities come from 10 iterations of 10-fold cross-validation, which is a reasonable internal validation.

### A3. Specificity is greater than 99%, with only 7 of 812 healthy controls testing positive.

**Verdict:** Verified · **Confidence:** High · Central claim

*A figure of this claim was recalculated from the folder's data and matches.*

The arithmetic is consistent: 7 false positives of 812 controls gives about 99.1% specificity, in line with the stated >99%. The estimate comes from cross-validation within one cohort, which the authors acknowledge, but the claim describes the observed result in this sample and does not generalize it. The claim is supported as stated.

**Verified evidence**

- **For**

  > “>99%; only 7 of the 812 individuals without known cancers scored positive.”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

- **Context**

  > “The mean sensitivities and specificities were determined by 10 iterations of 10-fold cross-validations.”  
  > — *paper.pdf, page 3 · A:3.1* (exact quote)

- **Context**

  > “we were not able to use a completely independent set of cases for testing, which would have been optimal.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **Context**

  > “We could not be cer-tain that the few false positive–testing individ-uals identified among the healthy cohort did not actually have an as-yet undetected cancer,”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Specificity from 7 false positives among 812 healthy controls | `(812-7)/812*100` | 99.1379 | >99% | yes |

**Checks with the folder's data** (section 4)

- Check 1: Count healthy controls with a positive CancerSEEK test in Table S4 (reported: 7 of 812). — reported 7, recalculated 7 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): The article does not state how the operating threshold giving >99% specificity was chosen, and whether it was fixed within the cross-validation folds or selected using the full data. The controls' ages also differ from the cases' (median 55 vs 64), but the folder does not show whether this affects specificity.

**Alternative readings considered**

- Specificity is reported as a cross-validated estimate, so it is an out-of-sample estimate within this cohort rather than a result on an independent test set.
- The 7 of 812 count may refer to one specific iteration or threshold, while the mean over 10 iterations may differ slightly; this does not change the >99% figure.

### A4. CancerSEEK localizes the cancer to a small number of anatomic sites (two sites in a median 83%; one organ in 63%) of test-positive patients.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*A figure of this claim was recalculated from the folder's data and matches. Open questions remain.*

The reported figures are internally consistent with the text, the method is described in the repository, and the authors acknowledge the absence of independent validation. I could not independently recompute the medians from the tables, but nothing in the folder contradicts them. Verdict leans on consistency with the stated evidence.

**Verified evidence**

- **For**

  > “we were able to localize the source of the cancer to two anatomic sites in a median of 83% of these patients (P < 10−77 one-sided binomial test)”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

- **For**

  > “we were able to localize the source of the positive test to a single organ in a median of 63% of these patients”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

- **Context**

  > “Random Forest is applied to protein data, gender, and maximum omega score per sample,”  
  > — *descargas/github-cristomasetti-CancerSEEKv1/ReadMe.txt, page 1 · S1:1.7* (exact quote)

- **Context**

  > “it was highest for colorectal cancers and lowest for lung cancers (Fig. 3 and table S10).”  
  > — *paper.pdf, page 4 · A:4.1* (exact quote)

- **Context**

  > “we were not able to use a completely independent set of cases for testing, which would have been optimal.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

**Checks with the folder's data** (section 4)

- Check 6: Compute the percentage of patients whose true type is among the top-2 predictions (median across types; reported: 83%). — reported 83%, recalculated 82.8571 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): I could not verify the 83% and 63% medians against Table S8/S10 or the random forest outputs. The paper does not state whether the localization predictions were produced with cross-validation independent of the training data. The figure bars are not described numerically in the text.
- **Documented problem, minor** (unconfirmed: put to the authors as a question): Localization applies only to cancer patients already flagged positive (626 of 1005), and the median is over cancer types with unequal sizes. The headline medians therefore do not reflect per-patient accuracy across all cancers, and the paper's own limitations note the lack of an independent test set.
  - Defender: The restriction to test-positive patients is explicit in both the claim and the paper, so it is not a hidden flaw. That the median is over cancer types and not over patients is plausible but not confirmed in these fragments. The limitation about an independent test set does not appear in these fragments, so it cannot be verified here. Only a wording point stands: the headline medians should be read as per-type medians among positives.

  > “We then used this algorithm (supplementary materials) to study the 626 cancer patients with positive CancerSEEK tests.”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)


**Alternative readings considered**

- The medians are across cancer types, not pooled patients, so they need not equal the overall proportion.
- The authors state the localization is only among test-positive cancer patients, and the claim does not generalize to screening.

### A5. Sensitivity is lower for stage I (43%) than stage II (73%) and III (78%) cancers.

**Verdict:** Verified · **Confidence:** High · Secondary claim

*A figure of this claim was recalculated from the folder's data and matches.*

The text consistently states 43% for stage I versus 73% and 78% for stages II and III, and the claim is only a descriptive comparison of medians that matches the authors' own text. The figure and table S11 could not be inspected, but nothing in the folder contradicts the numbers, and the direction of the difference is also coherent with the reported per-type values.

**Verified evidence**

- **For**

  > “The median sensitivity of CancerSEEK was 73% for the most common stage evaluated (stage II), similar (78%) for stage III cancers, and lower (43%) for stage I cancers (Fig. 2B).”  
  > — *paper.pdf, page 3 · A:3.6* (exact quote)

- **Context**

  > “(B) Sensitivity of CancerSEEK by stage. Bars represent the median sensitivity of the eight cancer types, and error bars represent standard errors of the median.”  
  > — *paper.pdf, page 3 · A:3.11* (exact quote)

- **Context**

  > “The number of samples per stage for each of the eight tumor types is summarized in table S11.”  
  > — *paper.pdf, page 2 · A:2.7* (exact quote)

**Checks with the folder's data** (section 4)

- Check 4: Compute stage I median sensitivity across cancer types (reported: 43%). — reported 43%, recalculated 43.1677 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): Fig. 2B is not available as an image in the reviewed material, and table S11 contents were not shown in the text, so the 43%, 73% and 78% values and the per-stage sample sizes cannot be checked directly here. The authors do not state a formal test of the stage differences; the error bars are standard errors of a median, and stage I numbers per cancer type may be small.

**Alternative readings considered**

- The figures are medians across the eight cancer types, not pooled sensitivities, so they need not match overall stage-level sensitivity.
- The stage I vs II/III difference is descriptive; no formal test is claimed, and the claim only states 'lower'.

### A6. Plasma mutations match the primary tumor mutation in 90% of 153 cases with significant ctDNA.

**Verdict:** Verified · **Confidence:** High · Secondary claim

*A figure of this claim was recalculated from the folder's data and matches.*

The reported 138/153 equals about 90.2%, consistent with the text. The claim is worded as a result for the 153 cases with significant ctDNA and primary tumor available, and does not generalize beyond them. Table S7 has a row count compatible with 153 cases. I did not re-derive the per-case matches from the table contents.

**Verified evidence**

- **For**

  > “We found that the mutation in the plasma was identical to a mutation found in the primary tumor of the same individual in 138 (90%) of these 153 cases (table S7).”  
  > — *paper.pdf, page 3 · A:3.7* (exact quote)

- **Context**

  > “This concordance between plasma and primary tumor was evident in all eight can-cer types, and ranged from 100% in ovarian and pancreatic cancers to 82% in stomach cancers.”  
  > — *paper.pdf, page 3 · A:3.7* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Proportion of plasma mutations matching the primary tumor | `138/153*100` | 90.1961 | 90% | yes |

**Checks with the folder's data** (section 4)

- Check 5: Compute the percentage of plasma-tumor concordance in Table S7 (reported: 90%). — reported 90%, recalculated 90.1961 · Verified

**Alternative readings considered**

- The 153 cases are a subset in which ctDNA was statistically significant and a primary tumor was available, so 90% describes concordance in this subset, not in all patients.
- Table S7 has 154 rows x 11 columns, consistent with 153 cases plus a header row.

### A7. Sensitivity weighted to US incidence would be 55% overall, and screening-setting sensitivity is likely lower than reported.

**Verdict:** Verified · **Confidence:** Medium · Secondary claim

*Text and table evidence verified, with no recalculation from data.*

The text reports the 55% incidence-weighted estimate and the expectation of lower screening sensitivity, and both are stated consistently with the other reported figures (62% overall, 70% median). The weighting inputs are not shown, so the number cannot be reproduced from the folder. The claim as phrased is an estimate plus a stated expectation, and the text supports it as such. I rate it verified with caveats.

**Verified evidence**

- **For**

  > “When weighted for actual incidence in the United States, we estimate the sensitivity of CancerSEEK to be 55% among all eight cancer types.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **For**

  > “most individuals in a true screening setting would have less advanced dis-ease, and the sensitivity of detection is likely to be less than reported here.”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **Context**

  > “The median sensitivity of CancerSEEK among the eight cancer types evaluated was 70%”  
  > — *paper.pdf, page 3 · A:3.2* (exact quote)

- **Context**

  > “The red point on the curve indicates the test’s average performance (62%) at >99% specificity.”  
  > — *paper.pdf, page 3 · A:3.11* (quote found in another block)

**Findings**

- **Missing information, minor** (no adversarial review): The weighting calculation is not shown in the main text. The incidence figures and per-type sensitivities used to obtain 55% are not reported there, and no table in the folder was identified as containing them, so the number cannot be reproduced.
- **Missing information, minor** (no adversarial review): The claim that screening-setting sensitivity would be lower is a reasoned expectation. The study enrolled patients with known cancers, mostly symptomatic, and the folder contains no data from a screening population to test it.

  > “the patient cohort in our study was composed of individuals with known cancers, most diagnosed on the basis of symp-toms of disease.”  
  > — *paper.pdf, page 4 · A:4.3* (exact quote)


**Alternative readings considered**

- The 55% figure is an incidence-weighted average, so it can legitimately differ from the 70% median and the 62% unweighted overall sensitivity.
- The statement that screening sensitivity is likely lower is presented by the authors as a stated limitation or expectation, not as a measured result.

## 4. Data and code

**Cited resources outside the folder**

What was fetched is cited under `descargas/` (downloads); basis keeps it in its own cache, never in the paper's folder.

| Resource | Source | Cited in | Status | Detail |
|---|---|---|---|---|
| https://pmc.ncbi.nlm.nih.gov/articles/PMC6080308/ | Europe PMC | README | not available | Europe PMC does not offer the supplements of this paper for download. |
| https://github.com/cristomasetti/CancerSEEKv1 | GitHub | README | retrieved | 51 files, 139.3 MB; 1 was already in the folder; 3 did not fit within the 150 MB limit. |

| Claim | Check | Reported | Recalculated | Status | Review |
|---|---|---|---|---|---|
| A3 | Count healthy controls with a positive CancerSEEK test in Table S4 (reported: 7 of 812). | 7 | 7 | Verified | no adversarial review |
| A1 | Compute the median sensitivity across the eight cancer types from Table S4 (reported: 70%). | 70% | 70.4659 | Verified | no adversarial review |
| A2 | Compute ovarian cancer sensitivity (reported: 98%, top of range). | 98% | 98.1481 | Verified | no adversarial review |
| A5 | Compute stage I median sensitivity across cancer types (reported: 43%). | 43% | 43.1677 | Verified | no adversarial review |
| A6 | Compute the percentage of plasma-tumor concordance in Table S7 (reported: 90%). | 90% | 90.1961 | Verified | no adversarial review |
| A4 | Compute the percentage of patients whose true type is among the top-2 predictions (median across types; reported: 83%). | 83% | 82.8571 | Verified | no adversarial review |

<details><summary>Check 1: Count healthy controls with a positive CancerSEEK test in Table S4 (reported: 7 of 812).</summary>

Reported value:

> “only 7 of the 812 individuals without known cancers scored positive.”  
> — *paper.pdf, page 3 · A:3.3* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S4')
n=df[df['Tumor type'].astype(str).str.contains('Normal',case=False)]
v=int((n['CancerSEEK Test Result']=='Positive').sum())
print(json.dumps({'valor':v}))
```

</details>

<details><summary>Check 2: Compute the median sensitivity across the eight cancer types from Table S4 (reported: 70%).</summary>

Reported value:

> “The median sensitivity of CancerSEEK among the eight cancer types evaluated was 70%”  
> — *paper.pdf, page 3 · A:3.2* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S4')
c=df[~df['Tumor type'].astype(str).str.contains('Normal',case=False)&df['Tumor type'].notna()]
s=c.groupby('Tumor type')['CancerSEEK Test Result'].apply(lambda x:(x=='Positive').mean()*100)
print(json.dumps({'valor':float(s.median())}))
```

</details>

<details><summary>Check 3: Compute ovarian cancer sensitivity (reported: 98%, top of range).</summary>

Reported value:

> “ranged from 98% in ovarian cancers to 33% in breast cancers”  
> — *paper.pdf, page 3 · A:3.2* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S4')
o=df[df['Tumor type'].astype(str).str.contains('Ovar',case=False)]
print(json.dumps({'valor':float((o['CancerSEEK Test Result']=='Positive').mean()*100)}))
```

</details>

<details><summary>Check 4: Compute stage I median sensitivity across cancer types (reported: 43%).</summary>

Reported value:

> “lower (43%) for stage I cancers”  
> — *paper.pdf, page 3 · A:3.6* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S4')
c=df[~df['Tumor type'].astype(str).str.contains('Normal',case=False)&(df['AJCC Stage']=='I')]
s=c.groupby('Tumor type')['CancerSEEK Test Result'].apply(lambda x:(x=='Positive').mean()*100)
print(json.dumps({'valor':float(s.median())}))
```

</details>

<details><summary>Check 5: Compute the percentage of plasma-tumor concordance in Table S7 (reported: 90%).</summary>

Reported value:

> “138 (90%) of these 153 cases”  
> — *paper.pdf, page 3 · A:3.7* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S7')
d=df[df['Mutation identified in tumor tissue'].notna()]
print(json.dumps({'valor':float((d['Mutation identified in tumor tissue']=='Present').mean()*100)}))
```

</details>

<details><summary>Check 6: Compute the percentage of patients whose true type is among the top-2 predictions (median across types; reported: 83%).</summary>

Reported value:

> “two anatomic sites in a median of 83% of these patients”  
> — *paper.pdf, page 3 · A:3.8* (exact quote)

```python
import json
df=tabla('data/supplementary_tables_S1_to_S11.xlsx!Table S8')
df['t']=df['Tumor type'].replace({'Esophagus':'Upper GI','Stomach':'Upper GI'})
ok=(df['t']==df['Most likely prediction'])|(df['t']==df['Second most likely prediction'])
print(json.dumps({'valor':float(ok.groupby(df['t']).mean().median()*100)}))
```

</details>

**Not checkable with the available files**

- The weighted-to-US-incidence 55% sensitivity cannot be rechecked without incidence weights.
- Cross-validation results cannot be rerun: the allResults .rda files are too large to load and the input workbooks are partly missing.
- The P values need the binomial test, which depends on the null specificity and is not given in the files.

**Statistical consistency (automatic check, no model)**

| Type | Where | Reported | Recalculated | Consistent |
|---|---|---|---|---|
| percentage | paper.pdf, page 3 · A:3.7 | 90% | 90.2% | yes |

## 5. Reporting gaps

### Documented problems

None beyond those listed under each claim (section 3).


### Missing information

- **External validation:** No independent test cohort; performance rests on cross-validation within the same cases and controls, so generalization is unknown (acknowledged by authors).
- **Control and case comparability:** Controls (median age 55) are younger than patients (median 64); no adjustment or age-matched analysis is described in the main text. Controls were healthy only, so false-positive rates in people with inflammatory disease are unknown.
- **Blinding and sample handling:** Blinding of assay operators and whether cases and controls were processed in the same batches are not described in the main text.
- **Data and code:** Supplementary methods PDF could not be retrieved; data tables and R code are in the repository, but some intermediate .rda files could not be read.
- **Preregistration and exclusions:** No preregistration or participant exclusion criteria are described in the main text; feature and threshold selection details are in the supplement.
- **Conflicts of interest:** Authors hold equity, patents and advisory roles with diagnostics companies; this is disclosed in the acknowledgments but is relevant to interpretation.

## 6. Questions for the authors

**On A1**

1. Were thresholds and features selected within each cross-validation fold, or using the full dataset?
2. Can the 7 false positives be followed up for later cancer diagnoses?

**On A2**

3. Could the authors confirm the per-type sensitivities and 95% confidence intervals for liver, stomach, pancreas and esophagus, with the lowest being 69%?
4. Are the reported sensitivities averaged over the 10 cross-validation iterations, or taken from one representative iteration?

**On A3**

5. How was the score threshold for >99% specificity set, and was it determined independently of the held-out folds?
6. Were the 7 false positives counted in a single representative iteration or averaged across the 10 iterations?
7. Were any of the 7 false-positive controls later followed up for cancer?

**On A4**

8. Were the localization predictions from the random forest produced out-of-sample (cross-validated), and were the 83% and 63% medians computed across the cancer types in Table S8?
9. How does localization accuracy compare when a patient is positive only by protein markers versus ctDNA?
10. Are the 83% and 63% medians computed across cancer types, and what are the pooled per-patient localization rates among the 626 positives, with or without cross-validation?

**On A5**

11. How many stage I samples were there for each cancer type (table S11), and what are the confidence intervals around the stage I median?
12. Were the stage-wise sensitivities computed from cross-validated scores at the same >99% specificity threshold?

**On A6**

13. How many patients with significant ctDNA lacked an available primary tumor, and were they excluded from the 153?

**On A7**

14. Which US incidence figures and per-type sensitivities were used to compute the 55% estimate, and what is the uncertainty around it?
15. Can the authors provide the weighting calculation as a table?

## 7. Recommendation

**Minor revision** · confidence High

The central numbers are reproduced from the authors' data, so no confirmed major error invalidates a conclusion. The remaining concerns are missing information (no independent validation, the threshold-selection procedure, case-control age imbalance, blinding) and are mostly acknowledged limitations, with some details possibly in the unretrieved supplement. The conclusions are framed as findings in a cohort of known cancers with cross-validated estimates, and the authors state that screening performance is likely lower. These are reporting and design caveats that do not change what the claims can assert, so a minor revision is appropriate.

**What decides the recommendation**

- **A1** (central claim, Verified): No fully independent validation set was used. The authors acknowledge this, and the cross-validated estimates may be optimistic; the claim describes the studied sample and is stated as such. *(minor, no adversarial review)*
- **A3** (central claim, Verified): The article does not state how the operating threshold giving >99% specificity was chosen, and whether it was fixed within the cross-validation folds or selected using the full data. The controls' ages also differ from the cases' (median 55 vs 64), but the folder does not show whether this affects specificity. *(minor, no adversarial review)*
- **A4** (central claim, Verified): Localization applies only to cancer patients already flagged positive (626 of 1005), and the median is over cancer types with unequal sizes. The headline medians therefore do not reflect per-patient accuracy across all cancers, and the paper's own limitations note the lack of an independent test set. *(minor, unconfirmed: put to the authors as a question)*

**Strengths**

- All central figures were recomputed from the authors' tables and agree with the reported values: 7 of 812 controls positive, median sensitivity 70%, ovarian sensitivity 98%, stage I median 43%, localization 83%, and 90% plasma-tumor concordance.
- The authors disclose their main limitations: no independent test set, healthy-only controls, symptomatic cases, and non-representative case mix.
- Data tables and R code are public, and the authors give an incidence-weighted sensitivity (55%) alongside the headline 70%.

**Weaknesses**

- Performance rests on 10x10-fold cross-validation within the same cases and controls. There is no independent validation, so generalization is unknown. The authors acknowledge this, but the headline claims of detection at >99% specificity are still stated without that qualifier.
- Controls are younger (median age 55) than patients (median 64), and no age adjustment is described. It is not clear whether this affects specificity.
- It is not stated whether the operating threshold giving >99% specificity was fixed within the cross-validation folds or chosen using all the data.
- It is not stated whether the localization predictions were obtained independently of the training data. Localization covers only patients already flagged positive.
- Blinding, batch handling of cases versus controls, and exclusion criteria are not described in the main text. The supplementary methods PDF could not be retrieved.
- The authors have financial interests in the technology (equity, patents, advisory roles), which is disclosed and relevant to interpretation.

## Appendices

### Traceability and run

- Quotes proposed by the models across the whole review that were not found verbatim and were dropped: 0
- Provider: anthropic · models: claude-sonnet-5-5
- Calls: 11 · input tokens: 124,393 · cached: 180,478 · output: 10,835
- Cost: $0.3970 · time: 33 s

### Files analysed

| File | SHA-256 |
|---|---|
| paper.pdf | `b8d1d049bd12f2ae…` |
| descargas/github-cristomasetti-CancerSEEKv1/ReadMe.txt | `5e4bb56c8416dcd3…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/ResultSummary.txt | `53ba56eefc4381ae…` |
| descargas/github-cristomasetti-CancerSEEKv1/README.md | `65a00fd2b40bd8c5…` |
| data/supplementary_tables_S1_to_S11.xlsx | `0b1c8bfa268fb7e8…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/tissueRecog_results_ 2018-01-13 .csv | `b3c3c88b98993a00…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/tissueRecog_results_ 2018-01-13 .xlsx | `d9b24dc92f7913a8…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutHGF.csv | `1fe427d08cda25e0…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutOPN.csv | `35a5d10b4ad7baf0…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutMyeloperoxidase.csv | `61bce2996400f862…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutTIMP1.csv | `527e025f85950b8d…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteins.csv | `8dce5e49127c2c41…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutProlactin.csv | `4a31d9281ad0b8ab…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutCEA.csv | `af12c6327d753998…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutCA199.csv | `d3829544b8678da3…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutCA125.csv | `5d4b8fc3e09334d9…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RFDatawithCtdna8proteinswithoutCtdna.csv | `7f4f7e84cbba6e56…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 6.csv | `acd760d8ee71c34b…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 10.csv | `6720ac4d3b972314…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 7.csv | `98cf7f051a98a28f…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 5.csv | `ca317cb1bbbfb570…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 4.csv | `8cb25749973feea7…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 8.csv | `137c1dbacc13d953…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 1.csv | `e63c9291e3ed6fdf…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 2.csv | `06b628f796375578…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 3.csv | `005a72a1a84ffa07…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/RemoveThisPrtoein/_Round 9.csv | `6c2aa3730df1567a…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 6.csv | `579da84c5bb1fa83…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 8.csv | `d61438c94274926f…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 10.csv | `592f1c4870656a58…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 7.csv | `df0967195d273546…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 4.csv | `64da67487f975d6a…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 9.csv | `a96e3f7a96bac46e…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 1.csv | `921f0a8440c9e686…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 2.csv | `41fa4101f1223f5c…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 3.csv | `ec29d75ae2cdff22…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/OnlyThisProtein/_Round 5.csv | `d62e7b866c5a7b6b…` |
| descargas/github-cristomasetti-CancerSEEKv1/MEGA Protein Dataset for Random Forest, December 9, 2017.xlsx | `e597bd527dc8eb52…` |
| descargas/github-cristomasetti-CancerSEEKv1/MEGA Protein Dataset for Logistic Regression, December 9, 2017.xlsx | `bc1340ac3f70c4a9…` |
| descargas/github-cristomasetti-CancerSEEKv1/maxValuesPerSample_20171209_FORJosh.rda | `a352a0a6a100e88d…` |
| descargas/github-cristomasetti-CancerSEEKv1/Results/ForLuda8proteins.rda | `4b5f17f23159820c…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_9_20171209.rda | `fc2d426e978d72fb…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_6_20171209.rda | `cf4920ce8db6e866…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_3_20171209.rda | `6b257b044edaa103…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_1_20171209.rda | `2c2ae4e5ddbe09d7…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_2_20171209.rda | `e53fb9b2cb1ce5b3…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_10_20171209.rda | `501303d92702d0a4…` |
| descargas/github-cristomasetti-CancerSEEKv1/allResults_fromLuMethod_5_20171209.rda | `05e2564e0e5709cd…` |
| descargas/github-cristomasetti-CancerSEEKv1/Analysis_1.sh | `60dc56b059de1172…` |
| descargas/github-cristomasetti-CancerSEEKv1/Analysis_2.R | `735b57f9a39e59a8…` |
| descargas/github-cristomasetti-CancerSEEKv1/Analysis_4.r | `d87aa008e995f908…` |
| descargas/github-cristomasetti-CancerSEEKv1/Analysis_3.R | `50e75f874691ba1b…` |
| descargas/github-cristomasetti-CancerSEEKv1/Analysis_1.R | `3204cec0e8582cbe…` |
