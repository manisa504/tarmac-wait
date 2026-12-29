# Google Cloud test

Status: run and deleted on December 29, 2026. The plan and the checks below were committed before the run. The results are at the end.

## Question
Does the stream version give the same estimates when real messages arrive over a network, when messages repeat and when the service restarts?

## The day
Denver, March 6, 2026, replayed 60 times faster than real time. The operating day has 845 departures and 2,074 estimates. With the seven hours before it, the replay has 2,945 events and takes 31 minutes. One clock message per minute brings the total to about 4,800 messages.

## Parts
1. A program on the Mac sends the events and the clock messages in order, with a number on each message.
2. Pub/Sub holds the messages and delivers them in order.
3. A private Cloud Run service updates the line and makes the estimates. It has 1 vCPU, 1 GiB of memory and at most one instance.
4. Firestore stores each event and each estimate, so a new instance can rebuild the line.
5. Artifact Registry holds the container image.

The service accepts calls from Pub/Sub only. No part is open to the public.

## Checks, fixed before the run
1. A clean replay stores all 2,074 estimates, and each chance is within 0.001 of the local result.
2. A replay in which 5% of the messages are sent twice gives the same estimates.
3. A replay in which the service is replaced in the middle of the day gives the same estimates.
4. At least 95% of the estimates are stored within 5 seconds of the clock message that asked for them.
5. After the deletion, a listing shows that no part is left.

A failed check is reported and stays in the record, even when a later run passes.

## Limits of this test
The events are past events from the public record. The test does not show that an airline or airport feed would be complete or on time.

## Results
| Check | Clean replay | 5% sent twice | Service replaced |
|---|---|---|---|
| Messages stored | 4,831 of 4,831 | 4,831 of 4,831 | 4,831 of 4,831 |
| Estimates stored | 2,074 of 2,074 | 2,074 of 2,074 | 2,074 of 2,074 |
| Largest difference from the local result | below 0.000001 | below 0.000001 | below 0.000001 |
| Stored within 5 seconds | 100% | 99.95% | 100% |
| Middle time to store | 0.22 s | 0.24 s | 0.23 s |
| Longest time to store | 2.8 s | 5.1 s | 1.7 s |

1. Checks 1 to 4 passed.
2. The sender repeated 242 messages, and the service log shows 242 recognised repeats.
3. The replacement began about 18 minutes into the third replay. The new instance read 2,601 stored messages and had the line ready 11 seconds after it started. Cloud Run kept the old instance until the new one was ready. The test therefore covers a planned replacement. It does not cover a sudden crash.
4. Check 5 passed. After the deletion, the listings showed no service, topic, subscription, image repository, database or service account from this test. The Firestore API stays switched on. Google added two permission entries for its own Firebase and Firestore service accounts when the API was switched on, and those entries remain.
5. Each replay also stored 14 estimates that the comparison leaves out. They belong to flights from before the operating day or flights without a known end.

## Failed attempt
The first clean replay stopped after about 5 minutes. The sender's Google sign-in had expired, and Pub/Sub refused the next message with error 401. The sender now signs in again and repeats the message. A test covers this. All three replays were then run from the start.

## Usage
Google's monitoring shows 15,230 Firestore writes, 13,023 Firestore reads and 1,238 billable seconds of Cloud Run for the day, including the failed attempt. These numbers are below the free limits. The bill was not checked.

The numbers are in [reports/live.json](../reports/live.json).
