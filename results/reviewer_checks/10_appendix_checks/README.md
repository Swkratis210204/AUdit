# 10_appendix_checks
Read-only checks on saved results (no API calls). Run: `py -I appendix_checks.py`.
Inputs: `../04_new_models/tables_and_figures/results/agreement_pairwise_*.csv` and `../04_new_models/family_comparison/supported_alignments.csv`
(the folders named 05 and 07 in the brief are now inside 04_new_models). Kumar = the 342-polarizer sample only.
Alignment counts use sign = alignment (76 cells); the one misalignment (Mistral, invariance, Kumar religion high) is left out of every count.
Outputs: summary_expected_vs_computed.csv, check1_agreement_ranges.csv, check2_mistral_lowest.csv, check2_mistral_exceptions.csv,
check3_closest_original.csv, check4_alignments.csv.
