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
