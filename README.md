# Tarmac Wait

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/hero-still.webp">
  <img src="docs/readme/hero.webp" width="100%" alt="Each dot is one flight in Denver on the morning of March 6, 2026. The dots move right while the flights wait. At 12:01 pm, 94 flights are between the gate and the runway.">
</picture>

A flight left the gate 45 minutes ago and has not taken off. How much longer will it wait? This project rebuilds the departure line at 30 large US airports from public records and estimates the takeoff time of each waiting flight. A web page replays past days, so a visitor can compare each estimate with what happened.

This is a research demo by Manisha Shah. It shows no live flights. No airline, airport or agency endorses it.

**[Replay a day](https://tarmac-wait.vercel.app)** · **[Read the story page](https://manisa504.github.io/tarmac-wait/)** · **[Watch the film, 76 seconds](https://manisa504.github.io/tarmac-wait/#film)**

**Contents:** [Business problem](#the-business-problem) · [Engineering solution](#the-engineering-solution) · [The application](#the-application) · [Results](#results) · [Architecture](#architecture) · [Failure and recovery](#failure-and-recovery) · [Decisions](#design-decisions-and-what-each-one-cost) · [Delivery](#delivery) · [What did not work](#what-did-not-work) · [Limits](#known-limits) · [Run it](#run-it)

## The business problem
**An airline does not know when a waiting flight will take off, and it has to make decisions before it finds out.** The person who follows departures in the airline's operations center needs an estimate for each waiting flight, and needs to know how far to trust it.

These decisions depend on the remaining wait:

| Decision | Why the remaining wait matters |
|---|---|
| What to tell the passengers | US rules require the airline to inform passengers once a tarmac delay exceeds 30 minutes. |
| Whether to protect connections | Staff can rebook passengers or hold a later flight only while there is still time. |
| Whether the crew can finish the trip | A crew may work a limited number of hours, and the wait uses some of them. |
| Whether to bring the flight back | On a domestic flight, passengers must have the chance to get off before the delay exceeds three hours. Safety, security and air traffic control are exceptions. |

The time limits come from [14 CFR 259.4](https://www.law.cornell.edu/cfr/text/14/259.4), and the limit for international flights is four hours. For a departing flight, the rule counts from the moment the main door closes. This project counts from the moment the flight leaves the gate, so its clock is not the legal clock.

**How often it happens.** From July 2025 to September 2026, flights at the 30 airports waited more than 30 minutes 697,908 times. That is about 1 in 8 departures from the gate. In 8,790 cases the wait passed two hours, and 45% of those flights went back to the gate.

### One morning in Denver
On March 6, 2026, it snowed in Denver. United 2154 to Burbank left the gate at 11:30 am. United 1013 to Los Angeles left at 11:31. At 12:01 pm, 94 flights were between the gate and the runway.

United 2154 took off at 1:40 pm. United 1013 was back at the gate at 2:26 pm, after 175 minutes. It left again at 4:27 pm and took off at 5:56 pm.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/two-still.webp">
  <img src="docs/readme/two.webp" width="100%" alt="A chart from 11 am to 3 pm. United 2154 takes off at 1:40 pm and United 1013 is back at the gate at 2:26 pm. Both wait longer than their first estimate.">
</picture>

The yellow bars show the model's first estimates for these two flights. Half of such flights should take off by the start of the bar and 8 of 10 by its end. Both flights waited longer than that. The pair was chosen because the flights left one minute apart for the same region.

### What the estimate adds
An operations center could use simpler ways. The test compared two of them with the model on the same 697,908 waits.

| Way to estimate | What it does | Middle miss after two hours of waiting |
|---|---|---|
| Use the airport's past record | It gives the same answer in snow and in sunshine. | not reported |
| Count the flights ahead and divide by recent takeoffs | It follows the line, but it does not use the weather or the flight's own progress. | 19.2 minutes |
| **This project** | It uses 39 facts about the line, the flight and the weather. | 13.8 minutes |

The model helps most in the long waits, where the decisions above are hardest. For waits under an hour, counting the flights ahead is about as good in minutes. The minutes cover the flights that took off.

No airline uses this demo. The project has not measured money saved or connections kept, and it gives no advice to turn back.

## The engineering solution
A program on one computer learns from past flights and saves a trained model. A cloud service uses this model. The service receives events one by one, keeps the departure line up to date and stores an estimate for each waiting flight.

![Public files become a trained model in the upper row. In the lower row, messages pass through Pub/Sub to a Cloud Run service that stores them in Firestore.](site/diagrams/system.webp)

| Engineering problem | What was built | How it was checked |
|---|---|---|
| The public files hold single flights and no departure line. | [attempts.py](src/tarmac_wait/attempts.py) finds each wait, and [line.py](src/tarmac_wait/line.py) works out who was waiting at each minute. | Tests cover normal flights, returns to the gate and cancelled flights. |
| A model trained on past data can see the future by mistake. | [replay.py](src/tarmac_wait/replay.py) computes the same 39 facts from events in time order. | Tests require equal facts from both programs. Another test changes later events and requires that no earlier fact moves. |
| One number hides how uncertain a wait is. | [model.py](src/tarmac_wait/model.py) gives the chance of takeoff within nine time spans and turns the chances into two times. | The model was tested on 15 later months against two simpler methods. |
| Messages can arrive twice or too early. | [live.py](src/tarmac_wait/live.py) keeps the number of the message it expects next. It skips repeats, and it refuses an early message so that Pub/Sub sends it again. | The service recognized all 242 repeats in the cloud test. |
| The service can be replaced while flights are waiting. | The service stores each message in Firestore before it changes the line. A new instance reads the messages back. | A new instance rebuilt the line from 2,601 messages in 11 seconds. |

**Tools:** Python, pandas and scikit-learn for the data and the model. Pub/Sub, Cloud Run and Firestore for the service. Plain JavaScript for the web page, and GitHub Actions for the tests.

### How one flight gets its estimate
1. **Find each wait.** Airlines report the minutes when a flight leaves the gate and when it takes off. They also report returns to the gate, and these flights stay in the data.
2. **Rebuild the line.** Code works out which flights were waiting at each minute.
3. **Describe the situation.** At 30 minutes, and then every 15 minutes up to 165, it collects 39 facts. They cover the flights ahead, recent takeoffs and landings, the flight's own progress, the schedule and the last weather report.
4. **Estimate.** A tree model gives the chance of takeoff within nine time spans, from 5 minutes to 2 hours.
5. **Give two times.** Half of such flights should take off by the first time, and 8 of 10 by the second.
6. **Check for hindsight.** A second program replays the day event by event and never sees a later event. A test requires the same facts from both programs.

## The application
A visitor picks an airport and a day and moves the clock. The page shows every flight in the line. For each flight that has waited 30 minutes, it shows two takeoff times and the chance of takeoff in the next half hour. A button shows what really happened.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/app-still.webp">
  <img src="docs/readme/app.webp" width="100%" alt="A visitor moves the clock in Denver to 12:01 pm, scrolls to the waiting flights and shows what happened to each one.">
</picture>

| On a phone | The test results |
|---|---|
| <img src="site/media/phone.webp" width="260" alt="Waiting flights in Denver on a phone, with estimates and what happened."> | <img src="site/media/record.webp" width="640" alt="The page with the test results and the comparison of the three methods."> |

A fixed rule chose the 60 saved days. Each airport has the day with the most long waits and a day from the middle of the same ranking.

## Results
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/dots-still.webp">
  <img src="docs/readme/dots.webp" width="100%" alt="One hundred dots. About 4 of 100 flights that had waited 30 minutes went back to the gate, and about 45 of 100 that had waited two hours.">
</picture>

The model learned from July 2021 to June 2025. The test covers July 2025 to September 2026. The pass rule in [specs/evaluation.md](specs/evaluation.md) was committed before the test.

| Method | Error score, lower is better | Middle miss in minutes |
|---|---|---|
| **This project** | 0.1224 | 5.0 |
| Queue rule: flights ahead divided by recent takeoffs | 0.1324 | 5.2 |
| The airport's past record | 0.1535 | 6.2 |

1. The model's error is 7.5% lower than the queue rule's. The 95% interval runs from 7.2% to 7.9%, and the rule asked for at least 5%.
2. In minutes the two methods are about equal for waits under an hour. For flights that have waited two hours, the model misses by 13.8 minutes and the queue rule by 19.2.
3. Of the flights still waiting at two hours, 45% went back to the gate. The scores include these flights.
4. By the second of the two times, 78.1% of the flights had taken off. The target is 80%.
5. At 165 minutes the model is 1.7% worse than the queue rule.
6. October 2026 was kept apart and opened once, after everything else was fixed. The model's error there was 6.8% lower than the queue rule's. Only 116 flights waited two hours that month, and for them the two methods missed by about the same number of minutes.

The error score is the Brier score for takeoff within 15, 30 and 60 minutes. [reports/results.json](reports/results.json) holds every number, and a test compares this page with it.

## Architecture
The [system diagram](#the-engineering-solution) is near the top of this page. All diagrams show the system as it ran on Google Cloud on 2026-12-29 (UTC). All cloud parts were deleted after the test. The web page holds only saved days. The source is [architecture/tarmac-wait.drawio](architecture/tarmac-wait.drawio).

### Who decides what
![Code keeps the line, the model gives chances, and a person decides what to tell the passengers.](site/diagrams/decisions.webp)

### Sequence
![The order of the messages during one minute of the day.](site/diagrams/sequence.webp)

<details><summary><b>Four more diagrams: one flight, data, access and delivery</b></summary>

![What can happen to one waiting flight.](site/diagrams/states.webp)
![The path of the data.](site/diagrams/data.webp)
![A table of who could use each part during the test.](site/diagrams/access.webp)
![The steps from the plan to the deleted cloud parts.](site/diagrams/delivery.webp)
</details>

### Limits on cost and load in the test
| Limit | Value |
|---|---|
| Service | At most one instance with 1 processor and 1 GB of memory |
| Load | One message at a time |
| Use on the test day | 15,230 database writes, 13,023 reads and 1,238 seconds of the service |
| Cost | The use was below Google's free limits. The bill was not checked. |

## Failure and recovery
![Four problems, how each one is noticed, what the code does and what happened.](site/diagrams/failure.webp)

The Denver day went through Google Cloud three times at 60 times real speed, with 4,831 numbered messages each time. [specs/live-test.md](specs/live-test.md) holds the checks, which were written before the run, and the full results.

| Check | What happened |
|---|---|
| Replay the normal day | All 2,074 estimates equal the ones from the local version. |
| Send 242 messages twice | The service recognized every repeat, and all estimates matched. |
| Replace the service in the middle of the day | The new one read 2,601 stored messages and had the line ready in 11 seconds. All estimates matched. |
| Store each estimate within 5 seconds | At least 99.9% were in time in each replay. The middle time was about 0.2 seconds and the longest 5.1 seconds. |
| Delete everything | A listing showed that no part was left. |

## Design decisions and what each one cost
| Decision | Reason | What it cost |
|---|---|---|
| Store each message before it changes the line | A new service can rebuild the line. | One database write for each message |
| Handle one message at a time | The order is always right. | The test does not show how many airports one service can follow. |
| Number the messages in the sender | The service can see repeats and gaps. | An airline feed without numbers would need an extra step. |
| Keep flights that return to the gate | They are the hardest cases. | The scores look worse than without them. |
| Estimate only every 15 minutes | The model learned at these marks. | A change between two marks shows up later. |
| Replay saved days on the web page | It needs no server. | A visitor cannot open other days. |

## Delivery
| Step | Proof |
|---|---|
| Write the question and the pass rule | [specs/spec.md](specs/spec.md) and [specs/evaluation.md](specs/evaluation.md) |
| Build and test locally | [tests/](tests) and [reports/results.json](reports/results.json) |
| Run on Google Cloud after the owner approved it | [live/create.sh](live/create.sh) and [reports/live.json](reports/live.json) |
| Delete the cloud parts | [live/delete.sh](live/delete.sh) and [specs/live-test.md](specs/live-test.md) |
| Tell the story | [site/](site) and [video/](video) |
| Publish a demo of 60 saved days on Vercel | [vercel.json](vercel.json) and [web/data/](web/data) |

## What did not work
1. **The first cloud replay stopped after about 5 minutes.** The sender's Google sign-in had expired. The sender now signs in again and repeats the message. All three replays then ran from the start.
2. **One number was counted wrongly.** The share of flights that took off by the 8 of 10 time included flights for which the model gave no such time. The report now shows both counts.
3. **Empty results broke the web page.** In October 2026, no flight that had waited 165 minutes took off, so one average had no value. The report now writes it as empty, and a test checks this.

## Known limits
1. The project gives no advice to turn back. No test shows that turning back gets people there sooner.
2. The source holds no cargo flights, private flights, foreign airlines or small airlines, so the real line is longer.
3. The model does not see runway changes, deicing or air traffic control programs, and it does not know why a flight waits.
4. The public files arrive weeks later. A live version would need the same events as they happen, and a real feed can be late or incomplete.
5. The cloud test covered one airport and a planned replacement of the service. A sudden crash was not tested.
6. After two hours of waiting, the model can give no 8 of 10 time for 80% of the flights, because the chance of takeoff within the next two hours stays below 80%. The web page then shows "Over 2 hours".
7. The test leaves out 1,662 departures from the gate with no known end, out of about 5.7 million. Of these, 1,224 belong to flights that returned to the gate more than once, so the test has too few of the hardest cases.
8. The clock change in spring and autumn is not handled, so facts near those two nights can be an hour off.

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

The weather step uses long pauses, because the source limits the number of requests. It takes about 35 minutes. The evaluation takes about 26 minutes on a laptop with 8 GB of memory. It trains the model when no trained model is saved. If a main number then differs from the published report, it stops and leaves the report unchanged.

The web page is then at http://127.0.0.1:8785. The tests that need the data take about 40 minutes on the same laptop, and without the data they are skipped. For the page tests you need Node.js 24. Run `npm install` and then `npm test`. To repeat the cloud test, follow [specs/live-test.md](specs/live-test.md). It creates resources in your own Google Cloud project.

| To check this | Open this |
|---|---|
| Waits from the public files | `src/tarmac_wait/attempts.py` |
| Facts about the line | `src/tarmac_wait/line.py` |
| The same facts from a stream of events | `src/tarmac_wait/replay.py` |
| The three methods | `src/tarmac_wait/model.py`, `evaluate.py` |
| The service on Google Cloud | `src/tarmac_wait/live.py`, `live/` |
| Story page, film and moving pictures | `site/`, `video/` |

## Credits
Flight data: US Bureau of Transportation Statistics, Reporting Carrier On-Time Performance. Weather: Iowa Environmental Mesonet. The film uses a stock voice from ElevenLabs. Its three short clips were made with Higgsfield and show no real airport or airline.

## License
Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
