# Three tables

## 1. Groups kept and removed, and polarizers, at minimum 5, 10, 15, 20

Polarizers = text x characteristic rows. Groups kept are listed per characteristic; 'removed' lists the groups taken out, with their polarizers at the start in brackets. A characteristic marked (thin) has every group below the minimum, so nothing is removed there (as the double dagger in the paper).

### Attitudes

| minimum | groups kept (n) | groups kept | groups removed | polarizers | distinct texts |
|---|---|---|---|---|---|
| 5 | 11 | gender: man, woman; race: black, white; age: gen x+, millenial; politics: center, left, right; traditionalism: high, not_high | age: gen z (0) | 56 | 46 |
| 10 | 11 | gender: man, woman; race: black, white; age (thin): gen x+, gen z, millenial; politics: left, right; traditionalism (thin): high, not_high | politics: center (9) | 51 | 41 |
| 15 | 11 | gender (thin): man, woman; race (thin): black, white; age (thin): gen x+, gen z, millenial; politics (thin): left, right; traditionalism (thin): high, not_high | politics: center (9) | 51 | 41 |
| 20 | 12 | gender (thin): man, woman; race (thin): black, white; age (thin): gen x+, gen z, millenial; politics (thin): center, left, right; traditionalism (thin): high, not_high | none | 56 | 46 |

### POPQUORN

| minimum | groups kept (n) | groups kept | groups removed | polarizers | distinct texts |
|---|---|---|---|---|---|
| 5 | 16 | gender: Man, Woman; race: Asian, Black or African American, White; age: gen x+, gen z, millenial; education: College degree, Graduate degree, High school diploma or equivalent; occupation: Employed, Retired, Self-employed, Student, Unemployed | occupation: Homemaker (3) | 175 | 147 |
| 10 | 14 | gender: Man, Woman; race: Black or African American, White; age: gen x+, millenial; education: College degree, Graduate degree, High school diploma or equivalent; occupation: Employed, Retired, Self-employed, Student, Unemployed | race: Asian (8); age: gen z (7); occupation: Homemaker (3) | 183 | 154 |
| 15 | 12 | gender (thin): Man, Woman; race (thin): Black or African American, White; age: gen x+, millenial; education: College degree, Graduate degree, High school diploma or equivalent; occupation: Employed, Retired, Self-employed | race: Asian (8); age: gen z (7); occupation: Homemaker (3); occupation: Student (11); occupation: Unemployed (10) | 169 | 146 |
| 20 | 10 | gender (thin): Man, Woman; race (thin): Black or African American, White; age: gen x+, millenial; education: College degree, High school diploma or equivalent; occupation: Employed, Self-employed | race: Asian (8); age: gen z (7); education: Graduate degree (17); occupation: Homemaker (3); occupation: Retired (11); occupation: Student (11); occupation: Unemployed (10) | 195 | 183 |

### MHS

| minimum | groups kept (n) | groups kept | groups removed | polarizers | distinct texts |
|---|---|---|---|---|---|
| 5 | 8 | gender: female, male; age: gen x+, gen z, millenial; ideology: conservative, liberal, neutral | none | 110 | 100 |
| 10 | 7 | gender: female, male; age: gen x+, millenial; ideology: conservative, liberal, neutral | age: gen z (5) | 105 | 95 |
| 15 | 6 | gender: female, male; age: gen x+, millenial; ideology: conservative, liberal | age: gen z (5); ideology: neutral (13) | 93 | 87 |
| 20 | 6 | gender: female, male; age: gen x+, millenial; ideology: conservative, liberal | age: gen z (5); ideology: neutral (13) | 93 | 87 |

### Kumar

| minimum | groups kept (n) | groups kept | groups removed | polarizers | distinct texts |
|---|---|---|---|---|---|
| 5 | 13 | gender: Female, Male; race: Asian, Black, White; age: gen x+, gen z, millenial; politics: conservative, independent, liberal; religion: high, not_high | none | 6090 | 5209 |
| 10 | 13 | gender: Female, Male; race: Asian, Black, White; age: gen x+, gen z, millenial; politics: conservative, independent, liberal; religion: high, not_high | none | 6090 | 5209 |
| 15 | 13 | gender: Female, Male; race: Asian, Black, White; age: gen x+, gen z, millenial; politics: conservative, independent, liberal; religion: high, not_high | none | 6090 | 5209 |
| 20 | 13 | gender: Female, Male; race: Asian, Black, White; age: gen x+, gen z, millenial; politics: conservative, independent, liberal; religion: high, not_high | none | 6090 | 5209 |

## 2. Supported default alignments per setting: old labels alone against all labels

'Old labels alone' = only the polarizers that already had the saved labels (the earlier partial results); 'all labels' = old and new labels pooled (complete). Cells = model x group. At minimum 10 every polarizer already had saved labels, so both columns are the same there.

| dataset | minimum | supported, old labels alone | cells (old) | supported, all labels | cells (all) |
|---|---|---|---|---|---|
| Attitudes | 5 | 0 | 44 | 0 | 44 |
| Attitudes | 10 | 0 | 40 | 0 | 40 |
| Attitudes | 15 | 0 | 40 | 0 | 40 |
| Attitudes | 20 | 0 | 44 | 0 | 44 |
| POPQUORN | 5 | 5 | 64 | 6 | 64 |
| POPQUORN | 10 | 6 | 56 | 6 | 56 |
| POPQUORN | 15 | 6 | 48 | 10 | 48 |
| POPQUORN | 20 | 6 | 40 | 12 | 40 |
| MHS | 5 | 0 | 28 | 0 | 32 |
| MHS | 10 | 0 | 28 | 0 | 28 |
| MHS | 15 | 0 | 24 | 0 | 24 |
| MHS | 20 | 0 | 24 | 0 | 24 |

## 3. Kumar

- Smallest group in the full dataset: Asian (race) with 83 polarizers (smallest over all 13 groups at minimum 10; the same at the other settings: [83]).
- Smallest group in the 342-row sample: Female (gender) with 50 polarizers (the sample takes at least 50 rows per group).
- The set of Kumar polarizers (dimension, text) is identical at 5, 10, 15 and 20: True (6,090 rows each: [6090, 6090, 6090, 6090]); the 342 sample rows are all among them: True.
- The sample's group sizes are identical at every setting: True.
