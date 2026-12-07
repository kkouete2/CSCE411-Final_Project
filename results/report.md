| mode | cases | accuracy | exact_match | recall_error | false_alarm_clean | false_alarm_benign |
| --- | --- | --- | --- | --- | --- | --- |
| strict | 39 | 0.7435897435897436 | 0.6923076923076923 | 1.0 | 0.25 | 1.0 |
| lenient | 39 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |

| injection | mode | cases | accuracy | exact_match | recall_error | false_alarm_clean | false_alarm_benign |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none | strict | 4 | 0.75 | 0.75 | 0.0 | 0.25 | 0.0 |
| none | lenient | 4 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| drop_junction | strict | 4 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| drop_junction | lenient | 4 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| wrong_side_fk | strict | 4 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| wrong_side_fk | lenient | 4 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| bad_fk_target | strict | 14 | 1.0 | 0.8571428571428571 | 1.0 | 0.0 | 0.0 |
| bad_fk_target | lenient | 14 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| junction_duplicate_pairs | strict | 3 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| junction_duplicate_pairs | lenient | 3 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| junction_surrogate_key | strict | 3 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| junction_surrogate_key | lenient | 3 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| fk_alternate_key | strict | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| fk_alternate_key | lenient | 2 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| needless_unique | strict | 4 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| needless_unique | lenient | 4 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| drop_unique | strict | 1 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| drop_unique | lenient | 1 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
