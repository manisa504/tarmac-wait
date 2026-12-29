# Google Cloud test: plan

Status: planned. Nothing has been created.

## Question
Does the stream version give the same estimates when real messages arrive over a network, when messages repeat and when the service restarts?

## The day
Denver, March 6, 2026, replayed 60 times faster than real time. One replay takes 24 minutes. The operating day has 845 departures and 2,074 estimates. With the seven hours before it, the replay has 2,945 events. One clock message per minute brings the total to about 4,800 messages.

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
