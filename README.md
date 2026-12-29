# Tarmac Wait

A flight left the gate 45 minutes ago and has not taken off. How much longer will it wait?

This project rebuilds the departure line at 30 large US airports from public data and estimates the takeoff time of each waiting flight. A web page replays past days, so a visitor can compare each estimate with what happened. It is a research demo and shows no live flights.

## Results
The test covers July 2025 to September 2026. The model had not seen this period, and the pass rule in [specs/evaluation.md](specs/evaluation.md) was committed before the test.

| Method | Error score, lower is better | Middle miss in minutes |
|---|---|---|
| This project | 0.1224 | 5.0 |
| Queue rule: flights ahead divided by recent takeoffs | 0.1324 | 5.2 |
| The airport's past record | 0.1535 | 6.2 |

1. The model's error is 7.5% lower than the queue rule's. The 95% interval runs from 7.2% to 7.9%, and the rule asked for at least 5%.
2. In minutes the two methods are about equal for waits under an hour. For flights that have waited two hours, the model misses by 13.8 minutes and the queue rule by 19.2.
3. Of the flights still waiting at two hours, 45% went back to the gate. The project keeps these flights in the line and in the test.
4. At 165 minutes the model is 1.7% worse than the queue rule.
5. October 2026 was kept apart and opened once, after everything else was fixed. The model's error there was 6.8% lower than the queue rule's. Only 116 flights waited two hours that month, and for them the two methods missed by about the same number of minutes.

## Test in Google Cloud
On December 29, 2026 the project replayed one Denver day through Google Cloud at 60 times real speed. Pub/Sub delivered 4,831 numbered messages to a private Cloud Run service, and Firestore stored each message and estimate.

1. All 2,074 estimates matched the results from the local version in three replays. In the second replay 5% of the messages were sent twice. In the third the service was replaced in the middle of the day.
2. At least 99.9% of the estimates in each replay were stored within 5 seconds. The middle time was about 0.2 seconds.
3. The first attempt failed after about 5 minutes because the sender's sign-in expired. The sender now renews it.

The cloud parts were deleted after the test. [specs/live-test.md](specs/live-test.md) has the plan, the checks and the full results.

## Run it
You need Python 3.11. The 64 monthly files are about 1.8 GB. Save them in `data/raw` as `202107.zip` and so on from https://transtats.bts.gov/PREZIP/.

```
python3 -m venv .venv
.venv/bin/pip install -c constraints.txt -e ".[test]"
.venv/bin/python -m tarmac_wait.attempts
.venv/bin/python -m tarmac_wait.weather
.venv/bin/python -m tarmac_wait.line
.venv/bin/python -m tarmac_wait.evaluate test
.venv/bin/python -m tarmac_wait.publish
.venv/bin/pytest -q
python3 -m http.server 8785 --directory web
```

The weather step uses long pauses, because the source limits the number of requests. It takes about 35 minutes. The evaluation takes about 26 minutes on a laptop with 8 GB of memory.

## Known limits
1. The page gives no advice to turn back. No test shows that turning back gets people there sooner.
2. The source holds no cargo flights, private flights, foreign airlines or small airlines, so the real line is longer.
3. The model does not see runway changes, deicing or air traffic control programs.
4. The public files arrive weeks later. A live version would need the same events as they happen.
5. The clock change in spring and autumn is not handled, so facts near those two nights can be an hour off.

Flight data: US Bureau of Transportation Statistics, Reporting Carrier On-Time Performance. Weather: Iowa Environmental Mesonet.
