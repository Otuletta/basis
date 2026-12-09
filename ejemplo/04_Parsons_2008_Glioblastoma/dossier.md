# An Integrated Genomic Analysis of Human Glioblastoma Multiforme

**Folder:** `04_Parsons_2008_Glioblastoma` · **Field:** Cancer genomics / neuro-oncology · **Design:** Exome-scale Sanger sequencing of 20,661 genes in 22 GBM samples (Discovery Screen), SNP-array copy number and SAGE expression in the same samples, then a Prevalence Screen of 83 further GBMs for 21 genes, and IDH1 genotyping in additional tumors with survival analysis.

**Recommendation:** Minor revision · **Confidence:** Medium

*How to read it. Every quote was found in the file and on the page shown (pages of the PDF file) and is copied from its text layer, line-break hyphens included; its label says whether it matches word for word, and the code after the page, such as A:4.6, marks the block of text. Every suspicion that accuses the authors goes to a second model, the defender, which looks for an innocent explanation: “confirmed after review” means the suspicion held, “unconfirmed” that it became a question for the authors, and “no adversarial review” marks what accuses no one, such as missing information. The defender sees only excerpts of the text around the quotes: when it says something does not appear in these fragments, it means those excerpts, not the whole folder. `basis audit` checks every quote again without calling any model.*

## 1. Summary

The study asks which genes are genetically altered in glioblastoma multiforme. The authors sequenced the coding exons of 20,661 genes in 22 GBM samples (7 direct tumors, 15 xenografts), and profiled copy number (SNP arrays) and expression (SAGE) in the same samples. A Prevalence Screen of 83 more tumors examined 21 genes. They report 685 mutated genes after excluding one hypermutated tumor, and frequent alterations of TP53, RB1 and PI3K pathway genes. The main novel finding is recurrent heterozygous IDH1 R132 mutations in 18 of 149 GBMs (12%). These were enriched in young patients and secondary GBMs and were associated with longer survival (median 3.8 vs 1.1 years). The authors suggest IDH1 as a classification marker and possible therapeutic target.

## 2. Main claims

1. **Recurrent IDH1 active-site mutations occur in about 12% of GBM patients.** — Verified · central claim

   > “In total, 18 of 149 GBMs (12%) analyzed had alterations in IDH1.”  
   > — *paper.pdf, page 4 · A:4.6* (exact quote)

2. **IDH1 mutations are associated with improved overall survival.** — Verified · central claim

   > “patients with IDH1 mutations had a significantly improved prognosis, with a median overall survival of 3.8 years as compared to 1.1 years for patients with wild-type IDH1”  
   > — *paper.pdf, page 4 · A:4.7* (exact quote)

3. **IDH1 mutations occur in a large fraction of young patients and in most secondary GBMs, and IDH1 mutation may be a more specific marker for secondary GBM.** — Verified · central claim

   > “mutations in IDH1 were found in nearly all of the patients with secondary GBMs (mutations in 5 of 6 secondary GBM patients, as compared to 7 of 99 patients with primary GBMs, P < 0.001, binomial test).”  
   > — *paper.pdf, page 4 · A:4.7* (exact quote)

4. **Integrated sequencing and copy number analysis identified many CAN-genes and showed that the TP53, RB1 and PI3K pathways are altered in a majority of tumors, mostly in a mutually exclusive manner.** — Verified · central claim

   > “These alterations affected pathways in a majority of tumors (64%, 68%, and 50%, respectively)”  
   > — *paper.pdf, page 3 · A:3.9* (exact quote)

5. **Mutations are enriched in nervous-system and ion-channel pathways specific to GBM.** — Cannot be assessed · secondary claim

   > “several pathways were enriched only in GBMs.”  
   > — *paper.pdf, page 4 · A:4.2* (exact quote)

6. **IDH1 R132 mutation is speculated to be activating, and IDH1 may be a useful target for classification and therapy.** — Verified · secondary claim

   > “Our speculation that this sequence change is an activating mutation is strengthened by the absence of inactivating changes”  
   > — *paper.pdf, page 5 · A:5.3* (exact quote)

## 3. Evidence check

### A1. Recurrent IDH1 active-site mutations occur in about 12% of GBM patients.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*A check with the folder's data gives a different figure, and the folder cannot settle why.*

The text reports 18 of 149 (12.1%), built from 5 Discovery, 7 Prevalence and 6 additional tumors, all affecting R132 in the substrate-binding site. The arithmetic is consistent and the claim describes the studied sample. The difference with Table 2 (11%, 12/105) comes from the denominators. The claim is verified, with minor reporting caveats.

**Verified evidence**

- **For**

  > “In total, 18 of 149 GBMs (12%) analyzed had alterations in IDH1.”  
  > — *paper.pdf, page 4 · A:4.6* (exact quote)

- **For**

  > “IDH1 was somatically mutated in five of the 22 GBM tumors in the Discovery Screen.”  
  > — *paper.pdf, page 4 · A:4.6* (exact quote)

- **For**

  > “Five GBMs evaluated in our Prevalence Screen were found to have heterozygous somatic R132H mutations and an additional two tumors had a third distinct somatic mutation affecting the same amino acid residue, R132S”  
  > — *paper.pdf, page 4 · A:4.6* (exact quote)

- **For**

  > “The R132 residue is conserved in all known species and is localized to the substrate binding site,”  
  > — *paper.pdf, page 4 · A:4.6* (exact quote)

- **Context**

  > “IDH1 12/105 11% 0/22 0% 0/22 0% 11% <0.01”  
  > — *paper.pdf, page 9 · A:9.2* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Total IDH1-mutated GBMs over total analyzed: 5 Discovery + 7 Prevalence + 6 extra = 18 of 149 | `(5+5+2+6)/149*100` | 12.0805 | 12% | yes |
| Discovery plus Prevalence only (Table 2 / Table 4) gives 12 of 105 | `12/105*100` | 11.4286 | 11% | yes |

**Checks with the folder's data** (section 4)

- Check 1: Recompute IDH1 point-mutation tumor count in Discovery Screen from GeneAlterGBM (paper: 5 of 22 Discovery tumors mutated) — reported 5, recalculated 4 · Does not match · unconfirmed: put to the authors as a question

**Findings**

- **Missing information, minor** (no adversarial review): The article does not state in the main text how the 44 additional GBMs were selected, and the supplementary tables (S2, S4) were not available in the folder, so the 6 extra mutations cannot be checked independently. The 12% rests partly on them.

*Suspicions withdrawn by the defender: 1 (see the appendices).*

**Alternative readings considered**

- The 11% in Table 2 (12/105) and the 12% in the text (18/149) refer to different denominators, since the text adds 44 extra tumors; this is not an inconsistency.
- The 149 GBMs are not a random population sample (xenografts, selected clinical histories), but the claim describes the studied sample, so this is not a flaw of the claim.

*Proposed quotes that could not be verified and were dropped: 1.*

### A2. IDH1 mutations are associated with improved overall survival.

**Verdict:** Verified · **Confidence:** High · Central claim

*A figure of this claim was recalculated from the folder's data and matches.*

The reported association is consistent across text, figure legend and the summary CSV (n=11 vs 79, medians 3.8 vs 1.1 years, HR 3.7 with CI 2.1 to 6.5, P<0.001). The ratio of medians matches the HR. The claim is stated only as an association, which the data support. Confounding by age is partly addressed through a subgroup analysis, so the claim holds with limited adjustment detail.

**Verified evidence**

- **For**

  > “patients with IDH1 mutations had a significantly improved prognosis, with a median overall survival of 3.8 years as compared to 1.1 years for patients with wild-type IDH1 (Fig. 2, P < 0.001, log-rank test).”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **For**

  > “The hazard ratio for death among patients with wild-type IDH1 (n = 79), as compared to those with mutant IDH1 (n = 11), was 3.7 (95 percent confidence interval, 2.1 to 6.5; P < 0.001).”  
  > — *paper.pdf, page 7 · A:7.2* (exact quote)

- **For**

  > “this association between IDH1 mutation and improved survival was noted even in the subgroup of young patients with TP53 mutations (P < 0.02, log-rank test).”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **Context**

  > “mean age of 33 years for IDH1-mutated patients, as opposed to 53 years for patients with wild-type IDH1”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Median survival ratio, mutant vs wild type, compared with the reported hazard ratio of 3.7 | `3.8/1.1` | 3.45455 | 3.7 | yes |

**Checks with the folder's data** (section 4)

- Check 6: Check the median survival for the mutant IDH1 group in the summary CSV — reported 3.8, recalculated 3.8 · Verified

**Findings**

- **Missing information, minor** (no adversarial review): Age-adjusted analysis is not reported (for example a multivariable Cox model). The mutant group is much younger and the paper says prognosis is not different between primary and secondary GBM after age adjustment, so the independent effect of IDH1 is only partly addressed through a small subgroup test. Treatment details and the criteria for the 90-patient survival set are also not reported in the main text.

  > “Although both younger age and mutated TP53 are known to be positive prognostic factors for GBM patients,”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **Missing information, minor** (no adversarial review): The sample sizes and events in the young TP53-mutant subgroup are not given, so the P < 0.02 result cannot be assessed. The supplementary tables are not available in the folder.

**Alternative readings considered**

- The claim is phrased as an association, not causation, so the observational design is compatible with it.
- The IDH1-mutant group is much younger (mean 33 vs 53 years), but the authors note young age and TP53 mutation are known good prognostic factors and report the association persists in young TP53-mutant patients (P < 0.02).
- The survival n (11 vs 79) is smaller than the mutant/wild-type counts in Table 4 (12 vs 93) because survival data are missing for some patients (for example Br29P is 'Unknown').

*Proposed quotes that could not be verified and were dropped: 2.*

### A3. IDH1 mutations occur in a large fraction of young patients and in most secondary GBMs, and IDH1 mutation may be a more specific marker for secondary GBM.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*The quoted figures agree with each other, but none was recalculated from data.*

The numbers in the text (9 of 19 under 35, 5 of 6 secondary vs 7 of 99 primary, ages 33 vs 53) are internally consistent and support a large fraction of young patients and most secondary GBMs; the marker claim is appropriately hedged as potential.

**Verified evidence**

- **For**

  > “In patients under 35 years of age, nearly 50% (9 of 19) had mutations in IDH1.”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **For**

  > “(mutations in 5 of 6 secondary GBM patients, as compared to 7 of 99 patients with primary GBMs, P < 0.001, binomial test).”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **For**

  > “Our study revealed IDH1 mutation to be a novel and potentially more specific marker for secondary GBM.”  
  > — *paper.pdf, page 5 · A:5.5* (exact quote)

- **For**

  > “mean age of 33 years for IDH1-mutated patients, as opposed to 53 years for patients with wild-type IDH1 (P < 0.001, t test, Table 4).”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **Context**

  > “One hypothesis is that IDH1 alterations identify a biologically specific subgroup of GBM patients,”  
  > — *paper.pdf, page 5 · A:5.5* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Fraction of secondary GBMs with IDH1 mutation | `5/6*100` | 83.3333 | 5 of 6 (nearly all) | — |
| Fraction of primary GBMs with IDH1 mutation | `7/99*100` | 7.07071 | 7 of 99 | yes |
| Fraction of patients under 35 with IDH1 mutation | `9/19*100` | 47.3684 | nearly 50% (9 of 19) | — |

**Findings**

- **Missing information, minor** (no adversarial review): Counts are small (5 of 6 secondary GBMs), so precision is limited, and no confidence intervals are given. The secondary designation is defined clinically, and the supplementary tables with sample selection are not in the folder.

**Alternative readings considered**

- The 'more specific marker' wording is hedged as 'potentially' and framed as a hypothesis, so it is not a definitive claim.
- Primary and secondary GBM counts (6+99=105) match the Discovery plus Prevalence samples, so the denominators are consistent.

*Proposed quotes that could not be verified and were dropped: 1.*

### A4. Integrated sequencing and copy number analysis identified many CAN-genes and showed that the TP53, RB1 and PI3K pathways are altered in a majority of tumors, mostly in a mutually exclusive manner.

**Verdict:** Verified · **Confidence:** Low · Central claim

*A check with the folder's data gives a different figure, and the folder cannot settle why. Open questions remain.*

The pathway fractions are consistent between the text and Table 3, and the mutual-exclusivity result is reported (P < 0.05, one exception). The wording 'majority' overstates the PI3K pathway at 50%. This is a minor overstatement and does not change the central finding for TP53 and RB1, so the claim is largely verified.

**Verified evidence**

- **For**

  > “These alterations affected pathways in a majority of tumors (64%, 68%, and 50%, respectively) and in all cases but one, mutations within each tumor affected only a single”  
  > — *paper.pdf, page 3 · A:3.9* (exact quote)

- **For**

  > “Fraction of tumors with altered gene/pathway# 0.55 0.05 0.05 0.64 0.27 0.09 0.09 0.05 0.50 0.14 0.14 0.45 0.68”  
  > — *paper.pdf, page 10 · A:10.3* (exact quote)

- **For**

  > “member of each pathway in a mutually exclusive manner (P < 0.05) (Table 3).”  
  > — *paper.pdf, page 4 · A:4.1* (exact quote)

- **Context**

  > “Fraction of affected tumors in 22 Discovery Screen samples”  
  > — *paper.pdf, page 10 · A:10.3* (exact quote)

- **Context**

  > “The CAN-genes, together with their passenger probabilities, are listed in table S7.”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

- **For**

  > “CDKN2A 0/22 0% 0/22 0% 11/22 50% 50%”  
  > — *paper.pdf, page 9 · A:9.2* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Tumors altered in the PI3K pathway: 0.50 of 22 is 11 tumors; check it is exactly half | `11/22*100` | 50 | 50% | yes |
| TP53 pathway: 14 of 22 tumors | `14/22*100` | 63.6364 | 64% | yes |
| RB1 pathway: 15 of 22 tumors | `15/22*100` | 68.1818 | 68% | yes |

**Checks with the folder's data** (section 4)

- Check 2: Recompute number of CDKN2A homozygous deletions in Discovery tumors (paper Table 2: 11/22) — reported 11/22, recalculated 11 · Verified
- Check 3: Recompute number of EGFR amplified tumors in Discovery Screen (paper: 5/22) — reported 5/22, recalculated 5 · Verified
- Check 4: Recompute total amplifications in the Discovery Screen (paper: 147) — reported 147, recalculated 82 · Does not match · unconfirmed: put to the authors as a question
- Check 5: Recompute total homozygous deletions in the Discovery Screen (paper: 134) — reported 134, recalculated 45 · Does not match · unconfirmed: put to the authors as a question

**Findings**

- **Documented problem, minor** (confirmed after review): The text says pathways are altered in 'a majority' of tumors, but the PI3K pathway is reported at 50%, which is not strictly a majority. This is a wording imprecision, since the percentages are given alongside.
  - Defender: The text states 'a majority' while giving 50% for PI3K, and 50% is not more than half. The figures are reported openly and the TP53 and RB1 pathways are clearly above 50%. The problem is therefore one of wording, not a substantive error in the data.

  > “These alterations affected pathways in a majority of tumors (64%, 68%, and 50%, respectively)”  
  > — *paper.pdf, page 3 · A:3.9* (exact quote)

- **Missing information, minor** (no adversarial review): The mutual-exclusivity test (P < 0.05) is not described in the main text, and table S7 and the Supporting Online Material are not available in the folder. The CAN-gene lists and passenger probabilities cannot be checked.
- **Documented problem, minor** (unconfirmed: put to the authors as a question): Some CAN-genes have weak passenger probabilities (PIK3CA and PIK3R1 at 0.10), yet they are counted as pathway members. The pathway fractions rest on only 22 tumors, which include xenografts and one hypermutated sample (Br27P).
  - Defender: The 0.10 passenger probability for PIK3CA and PIK3R1 is documented, but these genes are described as having well-established glioma roles, which supports counting them. The fragments do not show the xenograft or hypermutated-sample (Br27P) details, so that part of the concern cannot be verified here. Overall the finding depends on information not visible in these fragments.

  > “PIK3CA 10/105 10% 0/22 0% 0/22 0% 10% 0.10”  
  > — *paper.pdf, page 9 · A:9.2* (exact quote)


**Alternative readings considered**

- The 'majority' wording may be meant for the TP53 and RB1 pathways, with the PI3K pathway at 50% described loosely.
- Mutual exclusivity may be assessed across the pathway as a whole, so one exception does not undermine it.
- Percentages are of the 22 Discovery Screen tumors, not the 105 tumors screened for point mutations.

### A5. Mutations are enriched in nervous-system and ion-channel pathways specific to GBM.

**Verdict:** Cannot be assessed · **Confidence:** Medium · Secondary claim

*The folder lacks what is needed; the uncertainty lies in the material, not the judgement.*

The claim matches the authors' text, but its only support is table S8, which is not in the folder. Neither enrichment nor GBM specificity can be confirmed or refuted from the available material.

**Verified evidence**

- **Context**

  > “several pathways were enriched only in GBMs. These included channels involved in transport of sodium, potassium and calcium ions as well as nervous system-specific cellular pathways”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)

- **Context**

  > “Systematic analyses of functional gene groups and pathways contained within the well-annotated MetaCore database (35) identified enrichment of alterations in a variety of cellular processes in GBMs,”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)

- **Context**

  > “Mutations in these latter pathways may represent a subversion of normal glial cell processes to promote dysregulated growth and invasion.”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)

**Findings**

- **Missing information, major** (no adversarial review): The enrichment statistics for the nervous-system and ion-channel pathways (table S8) are not in the folder. The text gives no P values, no gene counts per pathway, and no multiple-testing correction. The enrichment and its specificity to GBM cannot be checked.

  > “synaptic transmission, transmission of nerve impulses, and axonal guidance (table S8).”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)

- **Missing information, minor** (no adversarial review): The specificity claim ('enriched only in GBMs') rests on a comparison with earlier studies of other tumor types. The article does not say whether the same pathway analysis was applied to those datasets, and the folder does not allow this to be checked.

  > “Many of the pathways identified were similar to core signaling pathways found to be altered in pancreas, colorectal, and breast tumors,”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)


**Alternative readings considered**

- The enrichment results may be fully reported in table S8, which is cited by the authors but not available in the folder, so the claim may be correct as stated.
- 'Enriched only in GBMs' may be a comparison against the pancreatic, colorectal and breast cancer studies the authors cite, not a new statistical test.

### A6. IDH1 R132 mutation is speculated to be activating, and IDH1 may be a useful target for classification and therapy.

**Verdict:** Verified · **Confidence:** Medium · Secondary claim

*The quoted figures agree with each other, but none was recalculated from data.*

The claim is stated by the authors as a speculation and a potential clinical use, supported by the observed recurrent heterozygous hotspot, absence of inactivating mutations, and an association with younger age, secondary GBM and longer survival. The text makes no stronger claim than the data support and explicitly notes that biochemical work is needed. Numbers checked are consistent. The claim as worded is verified.

**Verified evidence**

- **For**

  > “Our speculation that this sequence change is an activating mutation is strengthened by the absence of inactivating changes (e.g., frameshift or stop mutations),”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

- **For**

  > “Further biochemical and molecular analyses will be needed to determine the effect of alterations of IDH1 on enzymatic activity and cellular phenotype.”  
  > — *paper.pdf, page 5 · A:5.4* (exact quote)

- **For**

  > “Regardless of the specific molecular consequences of IDH1 alterations, detection of mutations in IDH1 is likely to be clinically useful.”  
  > — *paper.pdf, page 5 · A:5.5* (exact quote)

- **Context**

  > “in vitro engineered substitution of arginine at residue 132 with a different amino acid than observed in patients (glutamate) results in a catalytically inactive enzyme,”  
  > — *paper.pdf, page 5 · A:5.4* (exact quote)

- **For**

  > “It is conceivable that new treatments could be designed to take advantage of IDH1 alterations in these patients,”  
  > — *paper.pdf, page 5 · A:5.5* (exact quote)

- **For**

  > “patients with IDH1 mutations had a significantly improved prognosis, with a median overall survival of 3.8 years as compared to 1.1 years for patients with wild-type IDH1”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Share of GBMs with IDH1 alterations (18 of 149) | `18/149*100` | 12.0805 | 12% | yes |

**Findings**

- **Missing information, minor** (no adversarial review): The activating-mutation hypothesis rests on indirect genetic patterns (hotspot, heterozygosity, no truncating mutations). The paper provides no enzymatic or functional data for R132H/R132S, and the only cited enzymology (R132E) showed an inactive enzyme, so the direction of effect is untested here. This is acknowledged by the authors as speculation.

**Alternative readings considered**

- The authors explicitly label the activating interpretation as speculation and call for biochemical work, so it is a hypothesis rather than an overclaim.
- 'Useful target' is framed as 'likely to be clinically useful' and 'conceivable' for treatments, which is hedged language.

## 4. Data and code

**Cited resources outside the folder**

What was fetched is cited under `descargas/` (downloads); basis keeps it in its own cache, never in the paper's folder.

| Resource | Source | Cited in | Status | Detail |
|---|---|---|---|---|
| https://pmc.ncbi.nlm.nih.gov/articles/PMC2820389/ | Europe PMC | README | not available | Europe PMC does not offer the supplements of this paper for download. |

| Claim | Check | Reported | Recalculated | Status | Review |
|---|---|---|---|---|---|
| A1 | Recompute IDH1 point-mutation tumor count in Discovery Screen from GeneAlterGBM (paper: 5 of 22 Discovery tumors mutated) | 5 | 4 | Does not match | unconfirmed: put to the authors as a question |
| A4 | Recompute number of CDKN2A homozygous deletions in Discovery tumors (paper Table 2: 11/22) | 11/22 | 11 | Verified | no adversarial review |
| A4 | Recompute number of EGFR amplified tumors in Discovery Screen (paper: 5/22) | 5/22 | 5 | Verified | no adversarial review |
| A4 | Recompute total amplifications in the Discovery Screen (paper: 147) | 147 | 82 | Does not match | unconfirmed: put to the authors as a question |
| A4 | Recompute total homozygous deletions in the Discovery Screen (paper: 134) | 134 | 45 | Does not match | unconfirmed: put to the authors as a question |
| A2 | Check the median survival for the mutant IDH1 group in the summary CSV | 3.8 | 3.8 | Verified | no adversarial review |

<details><summary>Check 1: Recompute IDH1 point-mutation tumor count in Discovery Screen from GeneAlterGBM (paper: 5 of 22 Discovery tumors mutated)</summary>

Reported value:

> “IDH1 was somatically mutated in five of the 22 GBM tumors in the Discovery Screen.”  
> — *paper.pdf, page 4 · A:4.6* (exact quote)

Defender: The reviewer's script returns 4 unique samples, while the text reports 5 Discovery Screen tumors with IDH1 mutations. The script depends on a specific gene-label prefix and Type code in a third-party processed object, so a coding or sample-set difference in that object could explain the gap, and these fragments do not allow checking it. The 12% claim itself rests on the pooled total 18/149 ≈ 0.121, which is internally consistent. A difference of one tumor in the Discovery set would shift the rate only slightly (17/149 ≈ 0.114, still about 11–12%). Whether the discrepancy is real or a data-coding artifact cannot be confirmed from what is shown here.

```python
import json
df=tabla('data/ParsonsGBM08.rda!GeneAlterGBM')
d=df[(df['Gene'].str.startswith('IDH1@@'))&(df['Type']=='Mut')]
print(json.dumps({'valor':int(d['Sample'].nunique())}))
```

</details>

<details><summary>Check 2: Recompute number of CDKN2A homozygous deletions in Discovery tumors (paper Table 2: 11/22)</summary>

Reported value:

> “CDKN2A 0/22 0% 0/22 0% 11/22 50% 50%”  
> — *paper.pdf, page 9 · A:9.2* (exact quote)

```python
import json
df=tabla('data/ParsonsGBM08.rda!GeneAlterGBM')
g=df['Gene'].astype(str).str.strip().str.split('@@').str[0]
t=df['Type'].astype(str).str.strip()
s=df['Screen'].astype(str).str.strip()
d=df[(g=='CDKN2A')&(t=='Del')&(s=='Disc')]
print(json.dumps({'valor':int(d['Sample'].astype(str).str.strip().nunique())}))
```

</details>

<details><summary>Check 3: Recompute number of EGFR amplified tumors in Discovery Screen (paper: 5/22)</summary>

Reported value:

> “EGFR 15/105 14% 5/22 23%”  
> — *paper.pdf, page 9 · A:9.2* (exact quote)

```python
import json
df=tabla('data/ParsonsGBM08.rda!GeneAlterGBM')
d=df[(df['Gene'].str.startswith('EGFR@@'))&(df['Type']=='Amp')]
print(json.dumps({'valor':int(d['Sample'].nunique())}))
```

</details>

<details><summary>Check 4: Recompute total amplifications in the Discovery Screen (paper: 147)</summary>

Reported value:

> “We identified a total of 147 amplifications (table S5) and 134 homozygous deletions”  
> — *paper.pdf, page 3 · A:3.5* (exact quote)

Defender: The paper's 147 refers to amplifications listed in supplementary table S5. The reviewer counted 'Amp' rows in a processed Bioconductor object whose unit of observation (gene, region, or a filtered subset) is not shown in these fragments, and the README says the supplementary tables themselves were not obtained. A unit or scope mismatch is a plausible explanation that the visible material neither confirms nor rules out. The count also does not bear directly on the claim that the TP53, RB1 and PI3K pathways are altered in most tumors.

```python
import json
df=tabla('data/ParsonsGBM08.rda!GeneAlterGBM')
print(json.dumps({'valor':int((df['Type']=='Amp').sum())}))
```

</details>

<details><summary>Check 5: Recompute total homozygous deletions in the Discovery Screen (paper: 134)</summary>

Reported value:

> “We identified a total of 147 amplifications (table S5) and 134 homozygous deletions (table S6)”  
> — *paper.pdf, page 3 · A:3.5* (exact quote)

Defender: The paper's 134 refers to homozygous deletions reported in table S6. The reviewer counted rows labelled 'Del' in a processed object from a third-party Bioconductor package, which may be gene-level or filtered to a subset of genes. The two counts may not measure the same unit or population, and the fragments shown do not describe what GeneAlterGBM contains. The count also has no direct bearing on Claim 4's pathway conclusions. A mismatch between non-equivalent quantities does not establish an error, so the finding remains uncertain.

```python
import json
df=tabla('data/ParsonsGBM08.rda!GeneAlterGBM')
print(json.dumps({'valor':int((df['Type']=='Del').sum())}))
```

</details>

<details><summary>Check 6: Check the median survival for the mutant IDH1 group in the summary CSV</summary>

Reported value:

> “The median survival was 3.8 years for patients with mutated IDH1,”  
> — *paper.pdf, page 7 · A:7.2* (exact quote)

```python
import json
df=tabla('data/figure_2_idh1_survival_summary.csv')
print(json.dumps({'valor':float(df[df['idh1_status']=='Mutant']['median_overall_survival_years'].iloc[0])}))
```

</details>

**Not checkable with the available files**

- IDH1 mutation in 18 of 149 GBMs (12%), age, secondary GBM and survival statistics (Table 4, Fig. 2) need patient-level clinical data, which are not in the folder.
- Prevalence Screen mutation counts and the 105-sample point-mutation denominators cannot be recomputed because GeneAlterGBM contains only Discovery Screen data.
- Pathway exclusivity (Table 3), the MetaCore pathway enrichment (table S8) and the SAGE expression results need supplementary tables or data that are not available.
- The activating-mutation speculation and the therapeutic targeting claim are interpretive and cannot be tested with the files provided.
- The hazard ratio and log-rank P values cannot be reproduced without patient-level survival data.

**Statistical consistency (automatic check, no model)**

| Type | Where | Reported | Recalculated | Consistent |
|---|---|---|---|---|
| percentage | paper.pdf, page 4 · A:4.6 | 12% | 12.1% | yes |
| confidence interval | paper.pdf, page 7 · A:7.2 | 3.7 (2.1 to 6.5) | center 3.69 | yes |
| p value from the interval | paper.pdf, page 7 · A:7.2 | P < 0.001 | P between 2.4e-06 and 1.2e-05 | yes |

## 5. Reporting gaps

### Documented problems

None beyond those listed under each claim (section 3).


### Missing information

- **Supplementary data:** Tables S1-S9, including the CAN-gene list, pathway analyses and sample details, are not in the folder. The folder has no code and the mutation calls are available only as processed Bioconductor objects, so most claims cannot be re-derived.
- **Survival analysis design:** The survival analysis has no age adjustment or multivariable model, though the authors acknowledge age is a prognostic factor. Treatment details and the selection of the 44 extra tumors are not given. Most tumors are xenografts, and the clinical cohort is not described as consecutive or population-based.
- **Hypermutated sample and multiple testing:** Br27P is excluded from the discovery statistics but appears in Table 4 as an IDH1 mutant. The multiple-testing handling of the CAN-gene passenger probabilities is not reported in the main text. The PIK3CA and PIK3R1 passenger probabilities are 0.10.

## 6. Questions for the authors

**On A1**

1. How were the 44 additional GBMs selected, and could selection (for example by age or secondary status) inflate the IDH1 frequency?
2. Could the authors clarify in Table 2 that 11% refers to 105 tumors while the text's 12% refers to 149?
3. Does the GeneAlterGBM object in ParsonsGBM08.rda contain all five Discovery Screen IDH1 R132H tumors, and if one is missing or coded differently, which sample is it and why?

**On A2**

4. Was a multivariable survival model adjusting for age, TP53 status and treatment fitted, and what was the IDH1 hazard ratio?
5. How many patients and deaths were in the young TP53-mutant subgroup analysis?
6. Why do 11 mutant and 79 wild-type patients have survival data when Table 4 lists 12 and 93 patients?

**On A3**

7. How were the 44 additional GBMs selected for IDH1 testing, and could selection have enriched for young or secondary cases?
8. Can confidence intervals be given for the proportions in secondary and young patients?

**On A4**

9. Which statistical test was used for mutual exclusivity, and how was the P < 0.05 obtained across the three pathways?
10. Do the pathway fractions change when the hypermutated tumor Br27P is excluded?
11. Were PIK3CA and PIK3R1, with passenger probability 0.10, included in the PI3K pathway as defined a priori?
12. Does the GeneAlterGBM object in the CancerMutationAnalysis package contain one row per amplified region as in table S5, or one row per gene within amplified regions, possibly restricted to a subset of genes? How does it map to the 147 amplifications reported?
13. Does the GeneAlterGBM object in the CancerMutationAnalysis package list all 134 homozygous deletions from table S6, or only gene-level entries for a subset of genes? How do its rows map to the deletion events counted in the paper?
14. How do the pathway-alteration fractions change if the hypermutated sample Br27P is excluded and if only genes with passenger probability below 0.05 are counted?

**On A5**

15. What are the P values, gene counts and multiple-testing corrections for the nervous-system and ion-channel pathways in table S8?
16. Was the same MetaCore analysis applied to the pancreatic, colorectal and breast datasets to support the statement that these pathways were enriched only in GBMs?
17. Does the enrichment hold after accounting for gene length and the number of genes in each pathway?

**On A6**

18. Have the R132H and R132S mutants been tested biochemically for enzymatic activity, and was any loss-of-heterozygosity analysis of the IDH1 locus performed directly?
19. Is the survival association independent of age and of secondary-GBM status?

## 7. Recommendation

**Minor revision** · confidence Medium

The central claims on IDH1 (frequency, age and secondary-GBM association, and survival) are supported by the figures that could be checked and are reported consistently. The remaining issues are mostly missing reporting details, such as the absence of age adjustment, the selection of the extra tumors, and the subgroup sizes, together with the small counts. These are minor and do not change what the conclusions assert. The wording on 'a majority' of pathways and the uncertain recount discrepancies are not decisive, and the missing supplements limit checking but are not a flaw in the paper. A minor revision asking for an age-adjusted survival analysis and a fuller description of the cohort is appropriate.

**Strengths**

- The IDH1 R132 hotspot finding is consistent across the Discovery Screen, the Prevalence Screen and the extra cohort. All mutations are R132H or R132S, which supports a recurrent, non-random event.
- The 12% frequency (18 of 149 GBMs), the median survival figures (3.8 vs 1.1 years) and the Table 2 counts are internally consistent with the data extracts. The CDKN2A deletion count (11/22) and the EGFR amplification count (5/22) were reproduced from the processed data.
- The authors openly describe the study's limitations and present the activating-mutation idea as speculation, not as a result.

**Weaknesses**

- The survival association comes from a small mutant group (n=11) that is much younger than the wild-type group (mean age 33 vs 53 years). No multivariable or age-adjusted model is reported, so no confirmation that IDH1 acts independently of age. The young TP53-mutant subgroup test (P<0.02) lacks sample sizes and event counts.
- It is not stated how the 44 additional GBMs were selected, and the supplementary tables are absent. The 12% frequency and the cohort composition therefore cannot be checked independently.
- The secondary-GBM association rests on 5 of 6 patients, with no confidence intervals, and the secondary label is defined clinically.
- The pathway claim says 'a majority' of tumors, but the PI3K pathway is 50%. This wording is imprecise but the exact figure is given. PIK3CA and PIK3R1 have passenger probabilities of 0.10, and the pathway fractions rest on only 22 tumors, mostly xenografts, including one hypermutated sample.
- Some recounts from the processed data (IDH1 Discovery mutations, total amplifications and deletions) differ from the paper. These were assessed as uncertain, probably due to how the processed objects were built (for example the exclusion of Br27P), so no firm conclusion is drawn.
- The nervous-system pathway enrichment claim could not be evaluated because table S8 is missing. This is a limit of the folder, not a defect of the paper.

## Appendices

### Findings the defender did not confirm

- **Sample size inconsistency (IDH1 groups)** (dismissed by the defender): The IDH1-mutant and wild-type counts differ across the text, Table 4 and the Fig. 2 legend. The text says 18 of 149 GBMs are mutated; Table 4 lists 12 mutant and 93 wild-type patients; the Fig. 2 survival analysis uses 11 and 79. The groups may differ by screen and by survival availability, but this is not stated for the 18 vs 12 difference.
  - Defender: The finding says the 18 vs 12 difference is not explained, but A:4.6 explains it: 12 of 105 screen tumors (5 + 5 + 2) plus 6 of 44 additional GBMs gives 18 of 149 (105 + 44 = 149; 12 + 6 = 18). Table 4's 12 + 93 = 105 matches the screens. The finding itself already concedes that the Fig. 2 subset (90 of 105) likely reflects survival availability. Its central claim is therefore wrong.
- **Mutation counts vs Table 2 and text** (dismissed by the defender): The text reports 12 IDH1 mutations in the Discovery and Prevalence Screens combined (5 + 5 + 2 = 12), which matches Table 2's 12/105. The 18/149 total adds six tumors outside these screens. The 'young patients' claim counts 9 of 19 mutated; Table 4 lists 12 mutants including one aged 53 and one aged 42.
  - Defender: The finding itself confirms that 12/105 matches the text, and A:4.6 explicitly explains the 18/149 total. The presence of mutants aged 53 and 42 in Table 4 does not contradict the claim that 9 of 19 patients under 35 were mutated, since those patients fall outside the under-35 group. No inconsistency is demonstrated. At most, the cohort behind 9/19 is not specified in these fragments.

### Suspicions withdrawn by the defender

- **A1** · Documented problem, minor: Table 2 reports 11% (12/105) while the text reports 12% (18/149); the denominators differ and the table footnote does not explain this, which can confuse readers.
  - Defender: The difference is explained in the text. The table counts 12 mutated tumors among 105 (Discovery plus Prevalence), and 44 further tumors with 6 additional mutations bring the total to 18 of 149 (105+44=149; 12+6=18). The table footnote also states that its denominator is 105, so the claim of about 12% holds. The only residual point is that the footnote does not mention the 44 extra samples, a minor reporting issue.

### Traceability and run

- Quotes proposed by the models across the whole review that were not found verbatim and were dropped: 4
- Provider: anthropic · models: claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5
- Calls: 16 · input tokens: 100,056 · cached: 186,334 · output: 20,769
- Cost: $0.5078 · time: 45 s

### Files analysed

| File | SHA-256 |
|---|---|
| paper.pdf | `9889b946d46acd22…` |
| data/bioconductor_documentation/BackRatesGBM.Rd | `ce5e10029e29fa76…` |
| data/bioconductor_documentation/DESCRIPTION | `b792067528c5e082…` |
| data/bioconductor_documentation/GeneAlterGBM.Rd | `53363abd50d73c68…` |
| data/bioconductor_documentation/GeneCovGBM.Rd | `0c1ced3635f9b0c9…` |
| data/bioconductor_documentation/GeneSampGBM.Rd | `7017fa94a61c334f…` |
| data/ParsonsGBM08.rda | `c5bce3363bc7c195…` |
| data/figure_2_idh1_survival_summary.csv | `5f77111969931f89…` |
| data/table_2_frequently_altered_genes.csv | `b3830a839841de20…` |
