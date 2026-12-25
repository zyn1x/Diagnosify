# Research data

Fansi Tchango et al., [DDXPlus](https://doi.org/10.6084/m9.figshare.20043374.v15), [paper](https://arxiv.org/abs/2205.09148), [author repository](https://github.com/mila-iqia/ddxplus). The release README states CC-BY. The Figshare API license fields were null, so no specific license version is asserted. Retain attribution and describe changes. No data redistribution here.

Place release_{train,validate,test}_patients.zip, release_conditions.json and release_evidences.json in dataset/. Run `python -m ml_training.dataset`. The local archives matched v15 publisher MD5s. The evidence JSON matched by content. Local condition keys use English and coded evidence IDs. The downloaded v15 file uses French keys and descriptive evidence names. All 49 pairs of English condition name and ICD-10 field matched. Read cond-name-eng, never rely on the dictionary keys or infer clinical mappings from a label. The parser verified all patient labels, tokens and initial evidence against the supplied catalogues.

|Split|Records|18+|Adult labels|Min–max adult class count|Repeated adult features within split|Rows matching earlier splits|
|---|---:|---:|---:|---:|---:|---:|
Train|1,025,602|837,465|47|550–50,376|23,225|0|
Validate|132,448|108,372|47|73–6,723|173|3,481|
Test|134,529|109,938|47|71–6,754|206|4,077|

Signatures use age, sex and sorted unique evidence tokens, excluding targets. No adult rows had an empty differential field. There is no patient identifier. Matching observations need not represent identical individuals. Exclude later duplicates before fitting or evaluation. Use PATHOLOGY as a single multiclass target. Differential weights are separate synthetic supervision, neither input features nor evidence of multiple concurrent diagnoses. Missing tokens indicate unreported evidence.

The simulator emphasizes acute presentations with restricted disease coverage. No vital signs, scanned reports or arbitrary free text enter this schema. Clinical validity cannot be inferred from internal performance.

[PhysioNet MIMIC-IV](https://physionet.org/content/mimiciv/) and [MIMIC-IV-ED](https://physionet.org/content/mimic-iv-ed/) are future separate studies requiring credentialed access, required training and an applicable data use agreement. Do not upload them to providers. Use subject-level partitioning and censor post-decision variables. No such data were accessed.

## Educational references

Two adapted entries credit the National Cancer Institute [biopsy](https://www.cancer.gov/publications/dictionaries/cancer-terms/def/biopsy) and [benign](https://www.cancer.gov/publications/dictionaries/cancer-terms/def/benign) definitions under its [text reuse terms](https://www.cancer.gov/policies/copyright-reuse). The condition summary points to [MedlinePlus](https://medlineplus.gov/ency/article/000201.htm) and the I20.0 code is cross-referenced against [AAPC](https://www.aapc.com/codes/icd-10-codes/I20.0). Optional [MedlinePlus Connect](https://medlineplus.gov/medlineplus-connect/web-service/) supplies additional links only. Directory entries are public homepages [Tata 1mg](https://www.1mg.com/), [PharmEasy](https://pharmeasy.in/) and [Apollo Pharmacy](https://www.apollopharmacy.in/). No affiliation, price, inventory, prescription or medical endorsement is implied.

## Separate NHAMCS experiment

See [the 2016-2022 survey integration and training guide](NHAMCS.md) and [held-out results](NHAMCS_EVALUATION.md). This model has a distinct input contract and output vocabulary.
