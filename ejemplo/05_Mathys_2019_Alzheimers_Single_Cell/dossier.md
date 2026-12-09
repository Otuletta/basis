# Single-cell transcriptomic analysis of Alzheimer's disease

**Folder:** `05_Mathys_2019_Alzheimers_Single_Cell` · **Field:** Neuroscience / single-cell genomics of Alzheimer's disease · **Design:** Case-control snRNA-seq of prefrontal cortex (BA10) from 48 ROSMAP participants (24 AD-pathology, 24 no-pathology, balanced by sex), with differential expression, trait correlation, sub-clustering and sex-stratified analyses, plus orthogonal validation (RT-qPCR, RNAscope, IHC, bulk RNA-seq, MRI WMH).

**Recommendation:** Minor revision · **Confidence:** Medium

*How to read it. Every quote was found in the file and on the page shown (pages of the PDF file) and is copied from its text layer, line-break hyphens included; its label says whether it matches word for word, and the code after the page, such as A:4.6, marks the block of text. Every suspicion that accuses the authors goes to a second model, the defender, which looks for an innocent explanation: “confirmed after review” means the suspicion held, “unconfirmed” that it became a question for the authors, and “no adversarial review” marks what accuses no one, such as missing information. The defender sees only excerpts of the text around the quotes: when it says something does not appear in these fragments, it means those excerpts, not the whole folder. `basis audit` checks every quote again without calling any model.*

## 1. Summary

The study asks how Alzheimer's disease (AD) pathology alters gene expression in individual brain cell types. The authors generated 80,660 droplet-based single-nucleus RNA-seq profiles from prefrontal cortex (BA10) of 48 ROSMAP participants, 24 with AD pathology and 24 with none, balanced by sex. They compared differential expression by cell type and pathology stage, correlated expression with clinico-pathological traits, sub-clustered cell types, and compared sexes. Validation used RT-qPCR, RNAscope, immunohistochemistry and bulk RNA-seq. Reported results: 1,031 cell-type-specific DEGs; early changes that are cell-type specific, and late shared stress-response upregulation; pathology-associated subpopulations; recurrent perturbation of myelination-related genes; and female overrepresentation in disease-associated subpopulations with sex-different transcriptional responses.

## 2. Main claims

1. **Myelination-related processes are recurrently perturbed across multiple cell types, suggesting a key role in AD pathophysiology.** — Cannot be assessed · central claim

   > “Overall, myelination-related processes were recurrently perturbed in multiple cell types, suggesting that myelination has a key role in Alzheimer’s disease pathophysiology.”  
   > — *paper.pdf, page 1 · A:1.5* (exact quote)

2. **The strongest disease-associated changes arise early in pathology and are cell-type specific, whereas late-stage upregulated genes are shared across cell types and reflect a global stress response.** — Verified · central claim

   > “The strongest disease-associated changes appeared early in pathological progression and were highly cell-type specific, whereas genes upregulated at late stages were common across cell types and primarily involved in the global stress response.”  
   > — *paper.pdf, page 1 · A:1.5* (exact quote)

3. **Transcriptionally distinct subpopulations associated with AD pathology were identified in the major cell types, marked by regulators of myelination, inflammation and neuron survival.** — Verified · central claim

   > “Across six major brain cell types, we identified transcriptionally distinct subpopulations, including those associated with pathology and characterized by regulators of myelination, inflammation, and neuron survival.”  
   > — *paper.pdf, page 1 · A:1.5* (exact quote)

4. **Female cells were overrepresented in disease-associated subpopulations, and transcriptional responses differed substantially between sexes, notably in oligodendrocytes.** — Verified · central claim

   > “Notably, we found that female cells were overrepresented in disease-associated subpopulations, and that transcriptional responses were substantially different between sexes in several cell types, including oligodendrocytes.”  
   > — *paper.pdf, page 1 · A:1.5* (exact quote)

5. **Cell-type-specific DEGs identified by snRNA-seq (1,031 unique) show opposite directionality across cell types (e.g. APOE) that bulk RNA-seq cannot capture.** — Verified · secondary claim

   > “With snRNA-seq, we found that APOE was strongly upregulated in microglia but downregu-lated in astrocytes (FDR-corrected P < 0.01, two-sided Wilcoxon rank-sum test) (Fig. 1g),”  
   > — *paper.pdf, page 2 · A:2.6* (exact quote)

6. **Gene-trait correlation modules link microglial and neuronal responses to AD and cognition genetic risk.** — Verified · secondary claim

   > “These observations provide a link between genetic risk factors and the microglial and neuronal transcriptional responses to pathology, which may partially explain some of the risk conferred by genetic variants.”  
   > — *paper.pdf, page 3 · A:3.8* (exact quote)

7. **White-matter hyperintensity volume is associated with lower cognition in females but not males, consistent with reduced oligodendrocyte transcriptional response in females.** — Cannot be assessed · secondary claim

   > “We found a significant association between the volume of white-matter lesions and lower cognition (cogn_global_lv) in female subjects, but not in males (Extended Data Fig. 10d, e).”  
   > — *paper.pdf, page 5 · A:5.3* (exact quote)

## 3. Evidence check

### A1. Myelination-related processes are recurrently perturbed across multiple cell types, suggesting a key role in AD pathophysiology.

**Verdict:** Cannot be assessed · **Confidence:** Low · Central claim

*Text and table evidence verified, with no recalculation from data. Open questions remain.*

The folder supports that some myelination-related genes (e.g. LINGO1) and an oligodendrocyte module (M9) are altered in AD pathology. However, 'recurrent across multiple cell types' is supported only by a few selected genes, while 95% of DEGs are cell-type specific. 'Key role' is not tested and the authors acknowledge the mechanism is unknown. The folder gives no formal enrichment or functional data that would confirm or refute the claim, so it is not evaluable as stated.

**Verified evidence**

- **For**

  > “Top DEGs included LINGO1, which was upregulated in excitatory neurons and oligodendrocytes and is a negative regulator of neuronal survival, axonal integrity, and oligodendrocyte differentiation and mye-lination26,27;”  
  > — *paper.pdf, page 2 · A:2.7* (exact quote)

- **For**

  > “M9 was positively correlated with pathology in oligodendrocytes and was enriched in oligodendrocyte differentiation and myelination pathways—possibly reflecting an oligodendrocytic response to myelin loss.”  
  > — *paper.pdf, page 3 · A:3.7* (exact quote)

- **Context**

  > “Myelination-related genes were recurrently per-turbed not only in oligodendrocytes and oligodendrocyte precursor cells, but also in cells of most major cell types—possibly”  
  > — *paper.pdf, page 5 · A:5.7* (exact quote)

- **Against**

  > “The mecha-nistic basis of the observed changes during the course of AD progres-sion remains unknown.”  
  > — *paper.pdf, page 6 · A:6.3* (exact quote)

- **Context**

  > “The vast majority of DEGs (95%) were perturbed only in neurons or in a single glial cell type, which indicates that these perturbations are strongly cell-type specific”  
  > — *paper.pdf, page 2 · A:2.7* (exact quote)

**Findings**

- **Documented problem, major** (unconfirmed: put to the authors as a question): The support for 'recurrently perturbed in multiple cell types' rests on a hand-picked set of six top DEGs, each annotated with myelination or axon-regeneration function from the literature. Only LINGO1 is described as shared across two cell types (excitatory neurons and oligodendrocytes), while the authors state that 95% of DEGs are cell-type specific. The text does not report a formal enrichment test of myelination terms across the DEG sets of each cell type. The claim of recurrence across most cell types is therefore stronger than the evidence shown.

  > “The vast majority of DEGs (95%) were perturbed only in neurons or in a single glial cell type,”  
  > — *paper.pdf, page 2 · A:2.7* (exact quote)


  > “Myelination-related genes were recurrently per-turbed not only in oligodendrocytes and oligodendrocyte precursor cells, but also in cells of most major cell types—possibly”  
  > — *paper.pdf, page 5 · A:5.7* (exact quote)

- **Documented problem, major** (unconfirmed: put to the authors as a question): The inference of a 'key role' of myelination in pathophysiology is not tested functionally. The data are post-mortem transcriptomic associations, and the authors say the direction (responsive vs driving) and the mechanism are unknown. The M9 module is interpreted as a possible response to myelin loss, which is not measured. The conclusion goes beyond association.

  > “the responsive versus the driving nature of the transcriptional alterations observed. The mecha-nistic basis of the observed changes during the course of AD progres-sion remains unknown.”  
  > — *paper.pdf, page 6 · A:6.3* (exact quote)


  > “pathways—possibly reflecting an oligodendrocytic response to myelin loss.”  
  > — *paper.pdf, page 3 · A:3.7* (exact quote)

- **Documented problem, minor** (unconfirmed: put to the authors as a question): Validation is thin. The NTNG1 RNAscope result is borderline (P = 0.047) with n = 4 vs 4 individuals, and the CRYAB/QDPR immunohistochemistry was performed once, with no quantification reported. Mixed-model DEG calls were used, but cell-level Wilcoxon tests treat cells as independent.
  - Defender: The legend confirms P = 0.047 with n = 4 vs 4, so the borderline, small-sample validation is documented. However, the finding claims the CRYAB/QDPR immunohistochemistry was done once with no quantification, and that cell-level Wilcoxon tests were used. None of these appear in the fragments shown. The inference that the myelination claim is weakly validated is also an overreach, since NTNG1 is an excitatory neuron gene and is not itself evidence for or against myelination. Only the small-n, borderline P value is supported.

  > “*P = 0.047 (Student’s two-tailed t-test). n = 4 no-pathology and n = 4 AD-pathology individuals; n = 5 or 6 images per individual.”  
  > — *paper.pdf, page 13 · A:13.3* (exact quote)


**Alternative readings considered**

- The claim may be read as descriptive: myelination-related genes appear among top DEGs in several cell types, and 'suggesting' is hedged, not a causal claim.
- The 'recurrent' perturbation may refer to a shared functional theme across different genes, not to the same genes changing in several cell types.

**Defender's review:** The 95% cell-type-specificity figure does not contradict the claim. The authors argue that different myelination-related genes are perturbed in different cell types, not that the same genes are shared. The M9 module is a formal pathway enrichment for myelination, but it is limited to oligodendrocytes. In these fragments, the 'most major cell types' statement rests on a curated list of top DEGs, and no cross-cell-type enrichment test appears. Such a test could still be in Fig. 1h, the supplementary tables or the Extended Data, which these fragments do not show. The 'key role' wording is hedged with 'suggesting', yet it still reaches beyond post-mortem associations whose direction the authors call unknown, so that part remains a modest framing issue.

### A2. The strongest disease-associated changes arise early in pathology and are cell-type specific, whereas late-stage upregulated genes are shared across cell types and reflect a global stress response.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*A figure of this claim was recalculated from the folder's data and matches. Open questions remain.*

The text states and illustrates (Fig. 2) that early-versus-no-pathology changes are large and cell-type specific (96% in neurons or a single glial type), while late-versus-early upregulated genes are shared across cell types and enriched for protein folding and stress terms. The correction only swaps column labels in Supplementary Table 2. The claim is supported as stated, with caveats: it rests on a small shared gene set, and the interpretation is hedged by the authors themselves.

**Verified evidence**

- **For**

  > “Comparison of the early-pathology and no-pathology subgroups revealed that large-scale transcriptional changes occur before indi-viduals develop severe pathological features (Fig. 2b, c).”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

- **For**

  > “with nearly all genes (96%) perturbed either in neurons (excitatory and inhibitory) or in a single glial cell type.”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

- **For**

  > “Comparison of the late-pathology and early-pathology groups revealed common upregulated genes that were shared across cell types (Fig. 2d),”  
  > — *paper.pdf, page 3 · A:3.3* (exact quote)

- **For**

  > “Shared upreg-ulated genes are involved in protein folding (for example, HSP90AA1 and HSPA1A), including molecular chaperones (for example, HSPB1 and CRYAB),”  
  > — *paper.pdf, page 3 · A:3.4* (exact quote)

- **Context**

  > “Gene Ontology terms associated with genes upregulated in the late-pathology group that are common to ≥5 cell types (n = 11 genes, hypergeometric test, FDR correction).”  
  > — *paper.pdf, page 3 · A:3.35* (exact quote)

- **Context**

  > “the column labels ‘early.pathology.mean’ and ‘late. pathology.mean’ were inadvertently reversed under the ‘early-pathology vs late-pathology differential expression’ heading”  
  > — *supplements/author_correction.pdf, page 1 · C1:1.6* (exact quote)

- **Context**

  > “Alternatively, it might reflect a disruption of the base-level func-tioning of the proteostasis network—a”  
  > — *paper.pdf, page 5 · A:5.8* (exact quote)

- **For**

  > “Table tabs: Ex | Explanation: differential expression analysis for excitatory neurons. | Sample info: Ex cells pooled from 48 individuals (24 no pathology, 15 early, 9 late) (cells total n=34976, pathology n=17878, no-pathology n=17098, early-pathology n=11920, late-pathology n=5958)”  
  > — *data/supplementary_table_02.xlsx!Summary_table, row 1 · data/supplementary_table_02.xlsx!Summary_table#fila=1* (exact quote)

**Checks with the folder's data** (section 4)

- Check 5: Check the number of late-pathology individuals (the DEG table reports 9 late-pathology). — reported 9, recalculated 9 · Verified

**Findings**

- **Documented problem, minor** (unconfirmed: put to the authors as a question): The 'global stress response' conclusion rests on only 11 genes shared by at least 5 cell types. The authors themselves give two competing interpretations (adaptive response or proteostasis disruption). Late-pathology groups are small subsets of 24 AD individuals, and the late-versus-early comparison is cross-sectional.
  - Defender: The n = 11 is confirmed in the legend, but it refers to the GO enrichment subset; Fig. 2d separately shows how upregulated genes are distributed across cell types, and its values do not appear in these excerpts. The reviewer's claims about the two competing interpretations and the small late-pathology groups are not visible in these excerpts, so they cannot be checked. Whether the 'global stress response' wording overreaches depends on this unseen material, so it remains uncertain.

  > “common to ≥5 cell types (n = 11 genes, hypergeometric test, FDR correction).”  
  > — *paper.pdf, page 3 · A:3.35* (exact quote)

- **Missing information, minor** (no adversarial review): The sizes of the early- and late-pathology groups, and the DEG counts per comparison, are shown only in figure panels that are not readable in the text. 'Strongest' is not defined quantitatively (effect size versus number of DEGs).

**Alternative readings considered**

- 'Strongest' may mean the largest number of DEGs and the cell-type specificity seen in early vs no-pathology, which Fig. 2b and the text support.
- The correction only swaps column labels in Supplementary Table 2 and does not change the reported DEG counts or conclusions.
- 'Reflect a global stress response' can be read as a descriptive GO annotation of 11 shared genes, not a mechanistic claim.

### A3. Transcriptionally distinct subpopulations associated with AD pathology were identified in the major cell types, marked by regulators of myelination, inflammation and neuron survival.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*Text and table evidence verified, with no recalculation from data.*

The paper identifies subpopulations significantly overrepresented in AD-pathology donors (Ex4, In0, Ast1, Oli0, Mic1) with markers tied to myelination, inflammation and survival, supported by hypergeometric tests, donor-robustness checks, IHC and overlap with mouse signatures. The claim is descriptive and consistent with the reported results; limitations are minor.

**Verified evidence**

- **For**

  > “the cellular subpopulations Ex4, In0, Ast1, and Oli0 were asso-ciated with cells that were isolated from subjects with AD-pathology traits—that”  
  > — *paper.pdf, page 4 · A:4.2* (exact quote)

- **For**

  > “AD-pathology-associated Ex4 neurons were marked by LINGO1, RASGEF1B, and SLC26A3,”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **For**

  > “Immunohistochemistry confirmed that cell subsets of the oligodendrocyte lineage (oligodendrocytes and oligodendrocyte pre-cursor cells) express high levels of CRYAB or QDPR in the white mat-ter of AD-pathology individuals”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

- **For**

  > “marker genes of the AD-pathology-associated Mic1 subpopulation, including the MHC-II genes CD74 and HLA-DRB1, significantly overlapped (P ≤ 0.01; one-sided Fisher’s exact test) with mouse disease-associated25”  
  > — *paper.pdf, page 4 · A:4.5* (exact quote)

- **Context**

  > “The identified subpopulations were not exclusively enriched with cells from any single individual”  
  > — *paper.pdf, page 3 · A:3.10* (exact quote)

- **Context**

  > “The AD-pathology-associated subpopulations In0, Opc1, and Mic1 were marked by genes that have roles in protein folding and stability, neuronal and necrotic death, and T cell activation and immunity,”  
  > — *paper.pdf, page 4 · A:4.4* (exact quote)

**Findings**

- **Missing information, minor** (no adversarial review): Subpopulation overrepresentation tests treat cells as units, with donors as the true replicates (24 vs 24). The paper reports donor-level checks and a randomization of 3 female and 3 male donors per category, but no explicit mixed-model test of subpopulation-pathology association is stated.

**Alternative readings considered**

- The phrase 'regulators of myelination, inflammation, and neuron survival' is a functional summary of marker genes across several subpopulations, not a claim that every subpopulation has all three functions.
- Overrepresentation of cells from AD-pathology donors is an association with pathology status, not necessarily a disease-induced cell state.

*Proposed quotes that could not be verified and were dropped: 1.*

### A4. Female cells were overrepresented in disease-associated subpopulations, and transcriptional responses differed substantially between sexes, notably in oligodendrocytes.

**Verdict:** Verified · **Confidence:** Medium · Central claim

*A figure of this claim was recalculated from the folder's data and matches. Open questions remain.*

The paper reports female-enriched disease-associated subpopulations (Ex4, Ast1, Oli0, Mic1) and sex-split gene-trait correlations with contrasting oligodendrocyte shifts, so the claim matches what the authors show. The evidence is descriptive and rests on 12 individuals per sex, and the authors acknowledge this and propose both burden and resilience interpretations. I judge the claim verified as stated, with small-sample caveats.

**Verified evidence**

- **For**

  > “AD-pathology-associated cell subpopulations (Ex4, Ast1, Oli0, and Mic1) were enriched with female cells, whereas no-pathology subpop-ulations (Ex6, Ast0, and Oli1) were enriched with male cells.”  
  > — *paper.pdf, page 4 · A:4.7* (exact quote)

- **For**

  > “In males, increased pathology correlated with a global transcriptional activa-tion in oligodendrocytes, as reflected in positive correlation shifts (median correlations, 0.203 (neurofibrillary tangle burden (NFT)); 0.165 (tangles); 0.108 (amyloid); and 0.101 (plaques))”  
  > — *paper.pdf, page 5 · A:5.2* (exact quote)

- **For**

  > “global shifts in transcription in oligodendrocytes were not observed in females; instead, correlations with pathological traits and with cognition remained centred around zero”  
  > — *paper.pdf, page 5 · A:5.2* (exact quote)

- **Context**

  > “(n = 24 female individuals and n = 24 male individuals).”  
  > — *paper.pdf, page 5 · A:5.13* (exact quote)

- **Context**

  > “Alternatively, our findings may be viewed as indicating greater resilience in the female individuals in our study;”  
  > — *paper.pdf, page 6 · A:6.2* (exact quote)

- **Context**

  > “further single-cell-level analyses of larger sample size and additional experimental follow-up studies will be needed to fully understand the relationship between transcriptional and pathological differences between sexes.”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

- **For**

  > “(medians 86.7 (AD-pathology) and 87.1 (no-pathology))”  
  > — *paper.pdf, page 7 · A:7.3* (exact quote)

**Checks with the folder's data** (section 4)

- Check 4: Check the balance of sexes among the 48 individuals (reported 12 each). — reported 12, recalculated 24 · Does not match · dismissed by the defender
- Check 6: Check the median age at death of the AD-pathology group (reported 86.7), treating '90+' as 90. — reported 86.7, recalculated 86.7 · Verified

**Findings**

- **Documented problem, minor** (unconfirmed: put to the authors as a question): The sex differences are described qualitatively as median correlation shifts across about 17,926 genes per cell type, computed from only 12 individuals per sex. The text does not report a formal test of the sex-by-pathology difference in the main body (bootstrap estimates are deferred to Supplementary Table 8). 'Substantially different' therefore rests on descriptive effect sizes with small n.
  - Defender: The reviewer says there is no formal test, but the text states that bootstrap estimates support the sex differences and sit in Supplementary Table 8. These fragments do not show whether those estimates include intervals or exclude zero, so adequacy cannot be judged. The main text does give large descriptive contrasts (for example oligodendrocytes, 0.203 in males versus -0.04 in females). The n=12 per sex point is a reasonable concern, but it is acknowledged and the support is not shown to be inadequate.

  > “Estimations of median sex differences (bootstrap-estimated) that support these observations are provided in Supplementary Table 8.”  
  > — *paper.pdf, page 5 · A:5.2* (exact quote)

- **Missing information, minor** (no adversarial review): The paper does not state how the 24 pathology individuals divide by sex across early and late pathology. The article does not report whether the sex-split correlations are adjusted for the other covariates, such as age, in each sex. The WMH support comes from a separate MRI cohort rather than the snRNA-seq donors, so it only indirectly bears on the transcriptional claim.

**Alternative readings considered**

- The sex differences are descriptive contrasts of correlation distributions and subcluster enrichments in this sample, not necessarily claimed as formally tested interactions.
- The authors state that the female overrepresentation was not due to dominance by individual donors or to more severe pathology in females, and that results were robust to a randomization of 3 females and 3 males per category.
- The authors themselves flag the need for larger samples and follow-up, and offer both a burden and a resilience reading.

### A5. Cell-type-specific DEGs identified by snRNA-seq (1,031 unique) show opposite directionality across cell types (e.g. APOE) that bulk RNA-seq cannot capture.

**Verdict:** Verified · **Confidence:** Medium · Secondary claim

*A figure of this claim was recalculated from the folder's data and matches. Open questions remain.*

The paper reports 1,031 unique DEGs and APOE up in microglia and down in astrocytes, with significance from both Wilcoxon and mixed-model tests. The assertion that bulk RNA-seq cannot capture opposite directionality follows logically from tissue averaging. The astrocyte APOE effect is weaker (P=0.05) by the mixed model, which is a minor caveat.

**Verified evidence**

- **For**

  > “With snRNA-seq, we found that APOE was strongly upregulated in microglia but downregu-lated in astrocytes (FDR-corrected P < 0.01, two-sided Wilcoxon rank-sum test) (Fig. 1g),”  
  > — *paper.pdf, page 2 · A:2.6* (exact quote)

- **For**

  > “identified 1,031 unique differentially expressed genes (DEGs) that implicated all major cell types (Fig. 1a, b, Supplementary Table 2).”  
  > — *paper.pdf, page 2 · A:2.5* (exact quote)

- **Context**

  > “Bulk RNA-seq data also cannot capture DEGs with opposite directionality in different cell types.”  
  > — *paper.pdf, page 2 · A:2.6* (exact quote)

- **Context**

  > “z-score, Poisson mixed model; ***P = 0.001, *P = 0.05, corresponding P value calculated from two-sided, standard normal distribution).”  
  > — *paper.pdf, page 2 · A:2.40* (exact quote)

**Checks with the folder's data** (section 4)

- Check 1: Recount the unique DEGs across cell types that pass both models (reported 1,031). — reported 1,031, recalculated 1031 · Verified
- Check 2: Recompute the fraction of excitatory-neuron DEGs that are downregulated (reported 75%). — reported 75%, recalculated 74.7 · Verified
- Check 3: Recompute the fraction of inhibitory-neuron DEGs that are downregulated (reported 95%). — reported 95%, recalculated 94.4 · Does not match · dismissed by the defender

**Findings**

- **Documented problem, minor** (unconfirmed: put to the authors as a question): The text attributes the APOE result to an FDR-corrected P<0.01 Wilcoxon test, while the Fig. 1g legend reports P=0.001 for one cell type and P=0.05 for the other from the Poisson mixed model. The astrocyte effect is therefore only modestly significant (P=0.05) by the model that accounts for individual of origin.
  - Defender: The Fig. 1g legend does report P=0.05 for one of the two cell types from the mixed model, so the astrocyte effect is modest. However, the finding assumes the text attributes the APOE result to the Wilcoxon test alone. The Fig. 1b legend shows DEGs must also pass the mixed-model FDR<0.05, so the two reports are not in conflict. The core claim, opposite directionality across cell types, is not weakened by this. What remains is that the modest significance for astrocytes is worth stating clearly. The fragments do not show the exact text sentence on APOE, so I cannot fully confirm how it is attributed.

  > “z-score, Poisson mixed model; ***P = 0.001, *P = 0.05, corresponding P value calculated from two-sided, standard normal distribution).”  
  > — *paper.pdf, page 2 · A:2.40* (exact quote)

- **Missing information, minor** (no adversarial review): The bulk RNA-seq APOE result is not shown, so the claim that bulk data fail to capture the opposite directionality is not verified directly for APOE. The Supplementary Table 2 values needed to check the APOE statistics were not available for inspection here.

**Alternative readings considered**

- The statement that bulk RNA-seq cannot capture opposite directionality is a logical property of tissue-level averaging, not an empirical result, so it is not expected to be tested directly.
- The Fig. 1g significance thresholds (P=0.001 and P=0.05) are Poisson mixed-model values, while the text cites FDR<0.01 for the Wilcoxon test; these are probably different tests reported together.

### A6. Gene-trait correlation modules link microglial and neuronal responses to AD and cognition genetic risk.

**Verdict:** Verified · **Confidence:** Low · Secondary claim

*Text and table evidence verified, with no recalculation from data. Open questions remain.*

The text and Extended Data Fig. 6g support that M6/M7 (microglia, positively correlated with pathology) overlap AD GWAS genes and M3 (neuronal, negatively correlated) overlaps cognition genes. The claim is hedged and describes an enrichment, which the figure confirms; the evidence is modest, with few risk genes and manually curated modules.

**Verified evidence**

- **For**

  > “M6 and M7 overlapped with genes that are AD risk factors, including APOE, TREM2, MEF2C, PICALM, and the major histocompatibility complex (MHC) class II genes HLA-DRB1 and HLA-DRB5;”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

- **For**

  > “M3 overlapped with genes that are associated with cognition39 and the expression of which is negatively correlated with pathology in neurons”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

- **Context**

  > “The P values have been adjusted for multiple hypothesis testing; −log10(Bonferroni-corrected P values) are shown.”  
  > — *paper.pdf, page 15 · A:15.19* (exact quote)

- **Context**

  > “AD GWAS-risk genes (top; n = 28 genes), as well as genes associated with general cognitive function (bottom; n = 709 genes).”  
  > — *paper.pdf, page 15 · A:15.19* (exact quote)

- **Context**

  > “which may partially explain some of the risk conferred by genetic variants.”  
  > — *paper.pdf, page 3 · A:3.8* (exact quote)

**Findings**

- **Documented problem, minor** (unconfirmed: put to the authors as a question): The evidence is a gene-set overlap with small numbers: the figure shows only M6 and M7 overlapping AD risk genes and only M3 overlapping cognition genes, with -log10(adjusted P) of roughly 2.0 to 2.4. This supports an enrichment, not a mechanistic link between genetic risk and cell-type responses. Wording is mostly hedged.
  - Defender: The legend describes an overlap test with Bonferroni-corrected P values, which matches the reviewer's description of an enrichment. The reviewer's point that this is enrichment, not mechanism, is a reasonable reading, but 'link' is not clearly a mechanistic claim. The fragments do not show the exact figure values or the full claim text, so the reviewer's wording concern cannot be settled. The enrichment itself appears to be supported as described.

  > “AD GWAS-risk genes (top; n = 28 genes), as well as genes associated with general cognitive function (bottom; n = 709 genes).”  
  > — *paper.pdf, page 15 · A:15.19* (exact quote)

- **Missing information, minor** (no adversarial review): The number of overlapping genes per module and the exact adjusted P values are not stated in the main text. The genetic-risk module (M3) is large (1,472 genes), so overlap with 709 cognition genes is hard to judge without the expected overlap. The module definition (image segmentation plus manual curation) is subjective.

**Alternative readings considered**

- The claim is hedged ('provide a link', 'may partially explain'), so it can be read as a statement of enrichment overlap rather than mechanism.
- Bonferroni-adjusted values are reported, so the modest -log10(P) values of about 2 to 2.4 may still be significant after correction.

### A7. White-matter hyperintensity volume is associated with lower cognition in females but not males, consistent with reduced oligodendrocyte transcriptional response in females.

**Verdict:** Cannot be assessed · **Confidence:** Medium · Secondary claim

*The quoted figures agree with each other, but none was recalculated from data.*

The female association (Wilcoxon p = 1e-08, bootstrap CI excluding zero) is reported, but the male null (p = 0.11, small n) does not show a sex difference without an interaction test. The oligodendrocyte interpretation comes from different participants and is only suggestive, so the combined claim is not fully testable from the folder.

**Verified evidence**

- **For**

  > “We found a significant association between the volume of white-matter lesions and lower cognition (cogn_global_lv) in female subjects, but not in males (Extended Data Fig. 10d, e).”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

- **Context**

  > “high-cognition (n = 252 female and n = 63 male individuals) and low-cognition (n = 147 female and n = 43 male individuals) groups.”  
  > — *paper.pdf, page 20 · A:20.3* (exact quote)

- **For**

  > “The positive effect-size points and confidence interval estimates do not overlap the zero line in the female group, which provides statistical evidence of an increment in WMH (wmh.icv) in the low-cognition group”  
  > — *paper.pdf, page 20 · A:20.3* (exact quote)

- **Context**

  > “(resampling n = 40 observations per group 1,000 times)”  
  > — *paper.pdf, page 9 · A:9.7* (exact quote)

- **Context**

  > “These observations are consistent with a scenario of reduced transcriptional response, particularly in oligodendrocytes, in females with AD pathol-ogy.”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

- **Context**

  > “further single-cell-level analyses of larger sample size and additional experimental follow-up studies will be needed to fully understand the relationship between transcriptional and pathological differences between sexes.”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

**Recalculations**

| What | Expression | Result | Reported | Matches? |
|---|---|---|---|---|
| Female sample: low- plus high-cognition groups equal reported total | `252+147` | 399 | 399 | yes |
| Male sample: low- plus high-cognition groups equal reported total | `63+43` | 106 | 106 | yes |
| Total WMH sample | `399+106` | 505 | 505 | yes |

**Findings**

- **Documented problem, minor** (confirmed after review): The claim that WMH is associated with lower cognition in females 'but not in males' rests on separate within-sex tests, one significant and one not. No formal sex-by-cognition interaction test is shown, so the absence of an association in males and the sex difference are not demonstrated.

  > “(n = 106) individuals and high-cognition (n = 252 female and n = 63 male individuals) and low-cognition (n = 147 female and n = 43 male individuals) groups.”  
  > — *paper.pdf, page 20 · A:20.3* (exact quote)


  > “which provides statistical evidence of an increment in WMH (wmh.icv) in the low-cognition group relative to the high-cognition group in females but not in males.”  
  > — *paper.pdf, page 20 · A:20.3* (exact quote)


  > “further single-cell-level analyses of larger sample size and additional experimental follow-up studies will be needed to fully understand the relationship between transcriptional and pathological differences between sexes.”  
  > — *paper.pdf, page 5 · A:5.3* (exact quote)

- **Missing information, minor** (no adversarial review): The bootstrap resamples only n = 40 observations per group, not the full groups, so the CIs reflect that choice. No adjustment for age, intracranial volume beyond normalization, or dementia status is reported, and the WMH-cognition sex difference is not tested formally. Cognition is dichotomized at z = 0.

**Alternative readings considered**

- The females-versus-males contrast may reflect the much smaller male group (106 vs 399) and lower power, not absence of an association; the authors word it as significant in one sex and not in the other.
- The WMH link to oligodendrocyte response is presented only as 'consistent with', which is a hedged interpretation, not a claim of demonstrated mechanism.

**Defender's review:** The equal-n bootstrap (40 per group) partly offsets the power argument, and the oligodendrocyte link is already hedged as 'consistent with', so those parts of the finding are weaker than stated. The specific p-values cited (1e-08 vs 0.11) do not appear in these fragments. The core point still stands: the 'not in males' conclusion rests on separate within-sex tests, a significant one and a non-significant one, with no sex-by-cognition interaction test shown. That is a wording and reporting overreach in a secondary analysis.

## 4. Data and code

**Cited resources outside the folder**

What was fetched is cited under `descargas/` (downloads); basis keeps it in its own cache, never in the paper's folder.

| Resource | Source | Cited in | Status | Detail |
|---|---|---|---|---|
| https://pmc.ncbi.nlm.nih.gov/articles/PMC6865822/ | Europe PMC | README | not available | Europe PMC does not offer the supplements of this paper for download. |
| https://doi.org/10.7303/syn18485175 | Synapse | README | restricted access | Synapse requires an account and acceptance of its terms of use. |
| https://doi.org/10.7303/syn3157322 | Synapse | README | restricted access | Synapse requires an account and acceptance of its terms of use. |

| Claim | Check | Reported | Recalculated | Status | Review |
|---|---|---|---|---|---|
| A5 | Recount the unique DEGs across cell types that pass both models (reported 1,031). | 1,031 | 1031 | Verified | no adversarial review |
| A5 | Recompute the fraction of excitatory-neuron DEGs that are downregulated (reported 75%). | 75% | 74.7 | Verified | no adversarial review |
| A5 | Recompute the fraction of inhibitory-neuron DEGs that are downregulated (reported 95%). | 95% | 94.4 | Does not match | dismissed by the defender |
| A4 | Check the balance of sexes among the 48 individuals (reported 12 each). | 12 | 24 | Does not match | dismissed by the defender |
| A2 | Check the number of late-pathology individuals (the DEG table reports 9 late-pathology). | 9 | 9 | Verified | no adversarial review |
| A4 | Check the median age at death of the AD-pathology group (reported 86.7), treating '90+' as 90. | 86.7 | 86.7 | Verified | no adversarial review |

<details><summary>Check 1: Recount the unique DEGs across cell types that pass both models (reported 1,031).</summary>

Reported value:

> “identified 1,031 unique differentially expressed genes (DEGs)”  
> — *paper.pdf, page 2 · A:2.5* (exact quote)

```python
import json
import pandas as pd
s=set()
for h in ['Ex','In','Ast','Oli','Opc','Mic']:
    d=tabla('data/supplementary_table_02.xlsx!'+h)
    m=d['DEGs.Ind.Mix.models'].astype(str).str.lower().isin(['true','1','1.0'])
    s|=set(d.loc[m,'col_1'])
print(json.dumps({'valor':len(s)}))
```

</details>

<details><summary>Check 2: Recompute the fraction of excitatory-neuron DEGs that are downregulated (reported 75%).</summary>

Reported value:

> “repression—75% of DEGs in excitatory and 95% in inhibitory neurons were downregulated—”  
> — *paper.pdf, page 2 · A:2.5* (exact quote)

```python
import json
import pandas as pd
d=tabla('data/supplementary_table_02.xlsx!Ex')
m=d['DEGs.Ind.Mix.models'].astype(str).str.lower().isin(['true','1','1.0'])
x=d[m]
print(json.dumps({'valor':round(100*float((x['MixedModel.z']<0).mean()),1)}))
```

</details>

<details><summary>Check 3: Recompute the fraction of inhibitory-neuron DEGs that are downregulated (reported 95%).</summary>

Reported value:

> “repression—75% of DEGs in excitatory and 95% in inhibitory neurons were downregulated—”  
> — *paper.pdf, page 2 · A:2.5* (exact quote)

Note: The difference is smaller than one unit of the last published digit: it may come from rounding or from a slightly different version of the data.

Defender: The recalculated 94.4% versus the reported 95% is a sub-one-point discrepancy. It is plausibly explained by rounding conventions or a slightly different DEG definition or direction metric. Nothing in it weakens the qualitative claim that inhibitory-neuron DEGs are overwhelmingly downregulated. The finding does not bear on the core of claim 5, which concerns opposite directionality of APOE across cell types, so the claim stands as verified with respect to this finding.

```python
import json
import pandas as pd
d=tabla('data/supplementary_table_02.xlsx!In')
m=d['DEGs.Ind.Mix.models'].astype(str).str.lower().isin(['true','1','1.0'])
x=d[m]
print(json.dumps({'valor':round(100*float((x['MixedModel.z']<0).mean()),1)}))
```

</details>

<details><summary>Check 4: Check the balance of sexes among the 48 individuals (reported 12 each).</summary>

Reported value:

> “Individuals were balanced between sexes (12 each),”  
> — *paper.pdf, page 7 · A:7.3* (exact quote)

Defender: The paper describes two groups of 24 individuals (24 + 24 = 48) and says they are balanced by sex at '12 each'. Read in context, that means 12 males and 12 females per group, so the cohort has 2 × 12 = 24 females, which matches the reviewer's count exactly. The recalculation confirms the reported design rather than revealing a discrepancy. It also has no bearing on the claim about female overrepresentation among disease-associated cells.

```python
import json
d=tabla('data/supplementary_table_03.xlsx!TableT3_Toupdate')
print(json.dumps({'valor':int((d['msex']=='female').sum())}))
```

</details>

<details><summary>Check 5: Check the number of late-pathology individuals (the DEG table reports 9 late-pathology).</summary>

Reported value:

> “Table tabs: Ex | Explanation: differential expression analysis for excitatory neurons. | Sample info: Ex cells pooled from 48 individuals (24 no pathology, 15 early, 9 late) (cells total n=34976, pathology n=17878, no-pathology n=17098, early-pathology n=11920, late-pathology n=5958)”  
> — *data/supplementary_table_02.xlsx!Summary_table, row 1 · data/supplementary_table_02.xlsx!Summary_table#fila=1* (exact quote)

```python
import json
d=tabla('data/supplementary_table_03.xlsx!TableT3_Toupdate')
print(json.dumps({'valor':int((d['pathology.group']=='late-pathology').sum())}))
```

</details>

<details><summary>Check 6: Check the median age at death of the AD-pathology group (reported 86.7), treating '90+' as 90.</summary>

Reported value:

> “(medians 86.7 (AD-pathology) and 87.1 (no-pathology))”  
> — *paper.pdf, page 7 · A:7.3* (exact quote)

```python
import json
import pandas as pd
d=tabla('data/supplementary_table_01.xlsx!S1')
a=pd.to_numeric(d['age_death'].astype(str).str.replace('90+','90',regex=False),errors='coerce')
m=d['pathologic diagnosis of AD']=='YES'
print(json.dumps({'valor':round(float(a[m].median()),1)}))
```

</details>

**Not checkable with the available files**

- Raw snRNA-seq counts are restricted (Synapse) and no code is provided, so clustering, subpopulation enrichment (claim 3), sex-split correlation shifts (claim 4) and the 80,660/75,060/70,634 cell counts cannot be recomputed.
- The white-matter hyperintensity MRI data (claim 7) are not in the folder, so the association with cognition cannot be checked.
- The SOM gene-trait modules (claim 6) need the per-cell correlation matrices, which are not available; only module gene lists are provided.
- Myelination perturbation across cell types (claim 1) rests on literature interpretation, so it cannot be verified numerically.

## 5. Reporting gaps

### Documented problems

None beyond those listed under each claim (section 3).


### Missing information

- **Cell counts:** The text gives 80,660 nuclei initially, 75,060 after QC and 70,634 after doublet and low-quality removal. The 20 pre-clusters exclude two low-quality ones (360 and 791 cells). The step-by-step accounting of which nuclei enter each analysis is incomplete.
- **Sample size and power:** There was no power calculation; n=24 per group (12 per sex per group) gives modest power for sex-stratified and stage-stratified analyses. The early and late pathology subgroup sizes are not given in the text.
- **Replication and validation:** IHC experiments for CRYAB, QDPR and MHC-II were each performed once. RNAscope used 4 vs 4 individuals and RT-qPCR 8 vs 8; one of six qPCR genes was not significant. No independent replication cohort is described.
- **Data and code availability:** Raw snRNA-seq data are under controlled access (Synapse/RADC, data use agreement) and could not be accessed here. Code is available only on reasonable request, and no code is in the folder, so the analyses cannot be rerun.
- **Randomization and blinding:** Participants were allocated by amyloid level; blinding is stated only for RNAscope quantification. Batch design for library preparation across groups is not described, which matters for confounding of group with processing.
- **Confounding and analysis level:** Cell-level Wilcoxon tests are used for filtering alongside a Poisson mixed model; sub-cluster overrepresentation uses cells as units. The sex-stratified correlations use 12 individuals per sex, and the WMH data come from a different, in vivo imaged sample.

## 6. Questions for the authors

**On A1**

1. Was a formal enrichment of myelination-related GO terms tested in the DEG lists of each cell type, and with what FDR?
2. How many of the myelination-related DEGs are shared across cell types, beyond LINGO1?
3. Does the M9 enrichment survive adjustment for sex, age and post-mortem interval at the individual level?
4. What functional or orthogonal evidence supports a causal role of myelination, as opposed to a secondary response?
5. Did you test myelination-related GO terms for enrichment among the DEGs of each cell type (including astrocytes, microglia and OPCs), and how were the six highlighted top DEGs selected?
6. Was the CRYAB/QDPR immunohistochemistry replicated and quantified across individuals, and which test supports the multi-cell-type myelination claim, the mixed model or the cell-level Wilcoxon test?

**On A2**

7. How many individuals are in the early- and late-pathology groups, and how robust are the late-versus-early DEGs to this group size?
8. How is 'strongest' defined: by DEG number, effect size or z-score?
9. Does the shared stress signature persist after adjusting for post-mortem interval and RNA quality?
10. What fraction of late-stage upregulated genes is shared by at least 5 cell types according to Fig. 2d, and how many individuals are in the late-pathology group?

**On A3**

11. Were subpopulation-pathology associations tested with donor as a random effect rather than cells as independent units?
12. Were the CRYAB, QDPR and MHC-II immunohistochemistry findings quantified or replicated across several donors?

**On A4**

13. Can the authors provide formal tests (with P values or CIs) of the sex difference in median correlations per cell type, and state whether they survive multiple-testing correction?
14. How are early- and late-pathology individuals distributed across the sexes, and do the sex-split analyses control for this?
15. Do the oligodendrocyte sex differences persist after adjusting for age, post-mortem interval and education within each sex?
16. Do the bootstrap estimates in Supplementary Table 8 give confidence intervals for the sex differences, and do they exclude zero for oligodendrocytes and neurons, given about 12 individuals per sex?

**On A5**

17. What are the exact FDR and mixed-model P values for APOE in astrocytes and microglia in Supplementary Table 2?
18. What is the APOE direction and significance in the bulk RNA-seq analysis (n=484)?
19. Is the APOE astrocyte result at P=0.05 in Fig. 1g also below the mixed-model FDR<0.05 threshold used to define DEGs, and which test does the main-text P<0.01 refer to?

**On A6**

20. How many genes overlap in each module-GWAS comparison, and what are the exact adjusted P values?
21. How sensitive are the overlaps to the manual curation of SOM territories?
22. Does the main text describe the module–risk gene overlap strictly as enrichment, or does it imply a mechanistic connection between genetic risk and cell-type responses?

**On A7**

23. Was a sex-by-cognition interaction on WMH tested, and what was the result?
24. Were the Wilcoxon and bootstrap analyses adjusted for age, education or dementia status?
25. Why were 40 observations per group resampled in the bootstrap, and how do CIs change with full group sizes?
26. Do any of the 48 snRNA-seq donors have MRI data, allowing a direct link between WMH and oligodendrocyte response?

## 7. Recommendation

**Minor revision** · confidence Medium

The core results, namely early cell-type-specific changes, late shared stress genes, AD-associated subpopulations and overrepresentation of female cells, are verified and the numeric checks largely agree. The main concern is that the myelination conclusion in the abstract is stronger than a handful of selected genes supports, and the sex-difference claim lacks a formal test in the main text. These are interpretive and reporting limits that need hedging, not demonstrated errors. Because A1 is not evaluable from the available materials, it does not by itself justify a major revision, and so minor revision fits.

**What decides the recommendation**

- **A1** (central claim, Cannot be assessed): The support for 'recurrently perturbed in multiple cell types' rests on a hand-picked set of six top DEGs, each annotated with myelination or axon-regeneration function from the literature. Only LINGO1 is described as shared across two cell types (excitatory neurons and oligodendrocytes), while the authors state that 95% of DEGs are cell-type specific. The text does not report a formal enrichment test of myelination terms across the DEG sets of each cell type. The claim of recurrence across most cell types is therefore stronger than the evidence shown. *(major, unconfirmed: put to the authors as a question)*
- **A4** (central claim, Verified): The sex differences are described qualitatively as median correlation shifts across about 17,926 genes per cell type, computed from only 12 individuals per sex. The text does not report a formal test of the sex-by-pathology difference in the main body (bootstrap estimates are deferred to Supplementary Table 8). 'Substantially different' therefore rests on descriptive effect sizes with small n. *(minor, unconfirmed: put to the authors as a question)*

**Strengths**

- Most central claims (A2, A3, A4) are verified: early-stage changes are cell-type specific, late-stage upregulated genes are shared, AD-associated subpopulations exist, and female cells are overrepresented in them.
- Several data checks agree with the reported figures: 1,031 unique DEGs, 75% of excitatory DEGs downregulated, 9 late-pathology individuals, and a median age of 86.7 in the AD-pathology group.
- Differential expression combines a cell-level Wilcoxon test with a Poisson mixed model that accounts for individual of origin. Several orthogonal validations are included (RT-qPCR, RNAscope, IHC, bulk RNA-seq), along with a donor-level randomization check for subpopulations.
- The authors openly state the limits of the work: cause versus response is unresolved, the sample is small, and further studies are needed.

**Weaknesses**

- The headline claim that myelination is recurrently perturbed across cell types and plays a key role (A1) rests on six hand-picked top DEGs. Only LINGO1 is shared across two cell types, and 95% of DEGs are cell-type specific. No formal enrichment test is reported, and the mechanism is untested. It is not evaluable from the folder, so this is a doubt, not a demonstrated defect.
- Sex-specific transcriptional differences (A4) rest on descriptive median-correlation shifts from 12 individuals per sex. The main text does not report a formal sex-by-pathology test, and it is unclear whether the sex-split correlations were adjusted for covariates such as age.
- The WMH sex difference (A7) comes from a separate MRI cohort and rests on within-sex tests. No sex interaction test is shown.
- Two data checks (inhibitory-neuron downregulated fraction and sex balance) showed discrepancies that were dismissed on review, so they are not counted against the paper. The 'global stress response' interpretation rests on only 11 shared genes.
- Validation is thin: CRYAB, QDPR and MHC-II IHC were each done once, RNAscope used 4 vs 4 individuals with P = 0.047, and one of six qPCR genes was not significant. Raw data are controlled-access and no code is provided, so full reproducibility cannot be checked.

## Appendices

### Corrections included in the folder

- Affects only the column labels in Supplementary Table 2 (worksheets Ex, In, Ast, Oli, Opc, Mic; columns Y and Z). It matters when reading the direction of late vs early changes in claims about stage-specific and shared late upregulation, but the main text is unchanged. The other corrections concern funding (Cure Alzheimer's Fund, grant U01MH119509) and affect no claim.

  > “the column labels ‘early.pathology.mean’ and ‘late. pathology.mean’ were inadvertently reversed under the ‘early-pathology vs late-pathology differential expression’ heading”  
  > — *supplements/author_correction.pdf, page 1 · C1:1.6* (exact quote)

### Traceability and run

- Quotes proposed by the models across the whole review that were not found verbatim and were dropped: 3
- Provider: anthropic · models: claude-opus-5-5, claude-sonnet-5-5
- Calls: 19 · input tokens: 207,961 · cached: 492,758 · output: 23,337
- Cost: $0.8405 · time: 54 s

### Files analysed

| File | SHA-256 |
|---|---|
| paper.pdf | `4090871ab3e76cfb…` |
| supplements/author_correction.pdf | `5e89d638e77055f5…` |
| supplements/reporting_summary.pdf | `f8cdc904c393930c…` |
| supplements/supplementary_information.pdf | `af536de5b0e2c211…` |
| data/supplementary_table_01.xlsx | `43df2c7e50fcdf4e…` |
| data/supplementary_table_02.xlsx | `1c29bcbd09acabe4…` |
| data/supplementary_table_03.xlsx | `96462c75dbd00458…` |
| data/supplementary_table_04.xlsx | `39b588cad62aea4f…` |
| data/supplementary_table_05.xlsx | `334645e1dd4a7862…` |
| data/supplementary_table_06.xlsx | `0ba77d8f51279e21…` |
| data/supplementary_table_07.xlsx | `7e17f88295e2e8ef…` |
| data/supplementary_table_08.xls | `c8c0092c54b5a130…` |
