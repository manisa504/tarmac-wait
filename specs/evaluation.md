# Evaluation plan

This plan was committed before any model saw the test period.

## Periods
| Use | Departure dates |
|---|---|
| Training | 2021-07-01 to 2024-12-31 |
| Choices about the model | 2025-01-01 to 2025-06-30 |
| Test | 2025-07-01 to 2026-09-30 |
| Final month, opened once after everything else is fixed | October 2026 |

The final model for the test is trained on all dates before 2025-07-01. An earlier study used July 2021 to December 2022, so the test period is new.

## Cases
One case is one taxi attempt at one mark. The marks are 30, 45, 60, 75, 90, 105, 120, 135, 150 and 165 minutes after leaving the gate. An attempt has a case at a mark when it has not taken off or returned by then.

## Methods
1. **Airport record.** The past share of takeoffs within each horizon at the same airport and mark.
2. **Queue rule.** Flights ahead divided by the takeoffs in the last 30 minutes, corrected with past data at the same mark. This is the method to beat.
3. **Model.** Gradient boosted trees with all facts about the line.

## Main measure
The Brier score, averaged over takeoff within 15, 30 and 60 minutes. Lower is better. A return to the gate counts as no takeoff.

## Pass rule
The model must lower the main measure by at least 5% against the queue rule, and the 95% interval of the difference must stay below zero. The interval resamples whole dates 1,000 times with seed 20270106. The 5% is a judgment, and no published threshold supports it.

If the model fails, the project publishes the queue rule and says so.

## Also reported
1. The middle error in minutes of the estimated wait, for attempts that ended in a takeoff.
2. The share of flights that took off before the 8 of 10 mark. It should be close to 80%.
3. The same measures by mark, by airport and for the 10% of dates with the most long waits.
4. The number of attempts that ended with a return to the gate.

## Added after the test
The plan asks for the share of flights that took off before the 8 of 10 mark. The first report counted cases for which the model gave no such time. `off_by_most_mark` leaves them out, and `no_most_mark` shows how many there are. The trained methods and all earlier numbers stayed the same.

## Choices made on January to June 2025
All numbers compare the main measure with the queue rule on the choice period.

| Version | Change |
|---|---|
| Facts about the line, 300 small trees | 6.7% lower |
| Facts about the line, 600 larger trees | 7.1% lower |
| Added the flight's own progress, 300 small trees | 6.8% lower |
| Added the airport weather too, 300 small trees | 7.2% lower |

The final model uses all facts and 600 larger trees. This combination was not measured on the choice period.
