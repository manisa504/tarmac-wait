# Tarmac Wait

## The question
A flight left the gate 45 minutes ago and has not taken off. How much longer will it wait?

## Who uses it
The person in an airline's operations center who follows departures. The estimate helps this person tell the crew, the passengers and the connecting flights what to expect. It gives no advice to turn back, because no test shows that turning back gets people there sooner.

## What it shows for each flight that has been off the gate for 30 minutes or more
1. The wait that half of such flights stay under.
2. The wait that 8 of 10 such flights stay under.
3. The chance of takeoff within 15, 30 and 60 minutes.
4. The facts about the line at that minute.

## Data
The Reporting Carrier On-Time Performance files of the US Bureau of Transportation Statistics. Airport weather reports come from the Iowa Environmental Mesonet, and the project uses a report only when it is at least 10 minutes old. The project uses the 30 airports with the most departures in the training period.

One taxi attempt starts when a flight leaves the gate. It ends with a takeoff, a return to the gate or a cancellation. The source gives the first gate departure and the minutes away from the gate for flights that returned, so these attempts stay in the line and in the test.

## Rules
1. An estimate for minute t uses only events at or before minute t. The published schedule is the one exception, because it is known in advance.
2. A second program replays the events in order and must produce the same facts as the batch program.
3. The page says that it replays past days. It does not claim to be live.
4. The page names no cause for a wait.

## Not covered
Cargo flights, private flights, small airlines and foreign airlines are missing from the source. Runway changes, deicing and air traffic control programs are missing too.
