# Zippto Night Owl: answers

Queries are in `zippto_queries.sql`, labelled by question number. Data runs to 22 Nov 2026 IST (56 nights since launch).

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders, cleaned | 316,981 |
| 2 | Net GMV since launch (INR) | 1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV, night / day (INR) | 475.08 / 575.30 |
| 5 | On-time, night / day | 80.31% / 66.58% |
| 6 | Contribution margin per order, night / day (INR) | -21.52 / 97.17 |
| 7 | Most negative night margin | Hyderabad (-52.14), then Gurugram (-50.65) |
| 8 | Night repeat rate | 85.72% of 8,968 customers |
| 9 | Refund rate, night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per assigned user, free / control | 0.7467 / 0.6501; lift 14.85% (difference 95% CI 0.067 to 0.126) |

## Cleaning log

| Step | Rows affected | Fix |
|---|---|---|
| Raw rows | 340,249 | |
| UTC timestamps (`legacy_pos`, ending in Z) | 102,224 | Added 5:30 before any night or launch filter |
| City spellings | 102,359 | Trimmed, lower-cased and mapped to 4 cities |
| Duplicates (same `order_id` and `status`) | 3,702 removed | Kept one; 336,547 remain |
| Refund rows | 10,005 | Summed by parent order |
| Cancelled orders (incl. 30 test) | 8,691 | Excluded |
| Delivered test orders | 870 | Excluded |
| Clean delivered orders | 316,981 | |

## Assumptions to state in the report

- Refunds are counted in the period of the original order.
- Question 6 follows the cost sheet: net revenue = 22% of (GMV - discount) + delivery fee. Refunds are not deducted. Deducting the full refunded amount gives night -34.44 and day 86.76.
- Night store cost is INR 2,300 × 16 stores × 56 nights = INR 2,060,800.
