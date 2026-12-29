"""Write architecture/tarmac-wait.drawio and export every page to site/diagrams.

Run: python architecture/build.py            (add --no-export to write only the draw.io file)
"""
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAWIO = "/Applications/draw.io.app/Contents/MacOS/draw.io"
NAME = "Tarmac Wait"
INK, BLUE, GRAY, LINE = "#17202b", "#1560b8", "#566272", "#8794a5"
ICON = {"messages": "cloud_pubsub", "service": "cloud_run", "store": "cloud_firestore", "registry": "container_registry", "identity": "cloud_iam", "logs": "logging", "computer": "laptop"}
FILL = {"plain": "#ffffff", "bad": "#fde8e4", "ask": "#fdf0d2", "good": "#e3f4e6", "soft": "#eaf2fd", "gray": "#eef1f5"}


class Page:
    def __init__(self, id, tab, title, note, w, h):
        self.id, self.tab, self.w, self.h, self.cells, self.n = id, tab, w, h, [], 0
        self.text(40, 14, w - 80, 34, f"{NAME}: {title}", 22, INK, True)
        self.text(40, 46, w - 80, 22, note, 13, GRAY)

    def cell(self, value, style, x, y, w, h, id=None):
        self.n += 1
        id = id or f"c{self.n}"
        self.cells.append(f'<mxCell id="{id}" value="{escape(value, quote=True)}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return id

    def text(self, x, y, w, h, value, size=12, color=INK, bold=False, align="left"):
        self.cell(value, f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontFamily=Helvetica;fontSize={size};fontColor={color};fontStyle={int(bold)};", x, y, w, h)

    def zone(self, x, y, w, h, value, color=BLUE):
        self.cell(value, f"rounded=1;arcSize=2;html=1;fillColor=none;strokeColor={color};dashed=1;strokeWidth=1.4;verticalAlign=top;align=left;spacingLeft=10;spacingTop=3;fontSize=13;fontStyle=1;fontFamily=Helvetica;fontColor={color};", x, y, w, h)

    def box(self, id, x, y, value, icon=None, w=164, h=None, fill="plain", dashed=False):
        h = h or (104 if icon else 64)
        self.cell(value, f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL[fill]};strokeColor={LINE};strokeWidth=1.2;verticalAlign={'bottom' if icon else 'middle'};spacingBottom={7 if icon else 0};spacingLeft=6;spacingRight=6;fontSize=12;fontFamily=Helvetica;fontColor={INK};dashed={int(dashed)};", x, y, w, h, id)
        if icon:
            self.cell("", f"html=1;fillColor=#4a7fe8;strokeColor=none;shape=mxgraph.gcp2.{ICON[icon]};", x + w / 2 - 19, y + 13, 38, 34)

    def edge(self, a, b, value="", out=None, into=None, dashed=False, points=()):
        side = {"r": (1, .5), "l": (0, .5), "t": (.5, 0), "b": (.5, 1)}
        s = f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor={INK};strokeWidth=1.4;endArrow=block;endFill=1;fontSize=12;fontFamily=Helvetica;fontColor={INK};labelBackgroundColor=#ffffff;dashed={int(dashed)};"
        for k, name in ((out, "exit"), (into, "entry")):
            if k:
                px, py = side[k] if isinstance(k, str) else k
                s += f"{name}X={px};{name}Y={py};{name}Dx=0;{name}Dy=0;"
        self.n += 1
        via = '<Array as="points">' + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in points) + "</Array>" if points else ""
        self.cells.append(f'<mxCell id="e{self.n}" value="{escape(value, quote=True)}" style="{s}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry">{via}</mxGeometry></mxCell>')

    def arrow(self, x1, y1, x2, y2, value="", dashed=False):
        self.n += 1
        self.cells.append(f'<mxCell id="e{self.n}" value="{escape(value, quote=True)}" style="html=1;strokeColor={INK};strokeWidth=1.4;endArrow=block;endFill=1;fontSize=12;fontFamily=Helvetica;fontColor={INK};labelBackgroundColor=#ffffff;verticalAlign=bottom;dashed={int(dashed)};" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')

    def xml(self):
        return (f'<diagram id="{self.id}" name="{self.tab}"><mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" background="#ffffff"><root>'
                f'<mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(self.cells)}</root></mxGraphModel></diagram>')


def system():
    p = Page("system", "System", "the system as tested on Google Cloud", "It ran on 2026-12-29 (UTC) in us-central1. The cloud parts were created by live/create.sh and deleted after the test by live/delete.sh.", 1500, 800)
    p.zone(40, 84, 1420, 176, "On the developer's computer: from public files to a tested model", GRAY)
    for k, (id, text) in enumerate((("files", "<b>Public files</b><br>64 months of flights and the weather reports"), ("attempts", "<b>Taxi attempts</b><br>gate to takeoff, or back to the gate"), ("facts", "<b>Facts about the line</b><br>every 15 minutes from minute 30"), ("model", "<b>Three methods</b><br>compared on 15 months the model had not seen"), ("page", "<b>Web page</b><br>replays 60 past days from saved files"))):
        p.box(id, 60 + k * 286, 132, text, w=236, h=96, fill="gray" if k == 0 else "soft")
        if k:
            p.edge(("files", "attempts", "facts", "model", "page")[k - 1], id, out="r", into="l")
    p.zone(320, 300, 880, 460, "Google Cloud, closed to the public")
    p.box("sender", 40, 400, "Sender: one Denver day at 60 times real speed", "computer", w=170)
    p.box("topic", 365, 400, "Pub/Sub keeps the numbered messages in order", "messages", w=210)
    p.box("service", 700, 400, "Cloud Run keeps the line and estimates the waits", "service", w=230)
    p.box("store", 700, 624, "Firestore holds every message and estimate", "store", w=230)
    p.box("registry", 990, 400, "Artifact Registry holds the container", "registry", w=180)
    p.box("logs", 990, 624, "Cloud Logging shows repeats and restarts", "logs", w=180)
    p.box("check", 40, 624, "Compare with the local result", "computer", w=170)
    p.edge("sender", "topic", "4,831 messages", "r", "l")
    p.edge("topic", "service", "one at a time", "r", "l")
    p.edge("service", "store", "store first", (.2, 1), (.2, 0))
    p.edge("store", "service", "read after a restart", (.75, 0), (.75, 1))
    p.edge("registry", "service", "image", "l", "r")
    p.edge("service", "logs", "", (1, .85), (.5, 0), points=[(965, 488), (965, 540), (1080, 540)])
    p.edge("store", "check", "2,074 estimates", "l", "r")
    p.edge("model", "service", "trained model", (.2, 1), (.7, 0), points=[(965, 280), (861, 280)])
    p.zone(1240, 300, 220, 460, "Limits in the test", GRAY)
    for k, text in enumerate(("1 processor and 1 GB of memory", "At most one instance", "One message at a time", "A message is tried again for up to one hour")):
        p.box(f"l{k}", 1260, 340 + k * 102, text, w=180, h=78)
    return p


def decisions():
    p = Page("decisions", "Decisions", "who decides what", "The system gives no advice to turn back, because no test shows that turning back gets people there sooner.", 1400, 520)
    lanes = (("Python code", 84), ("Tree model", 220), ("Person who follows departures", 356))
    for name, y in lanes:
        p.zone(40, y, 1320, 124, name, BLUE if name == "Python code" else GRAY)
    y = [y + 40 for _, y in lanes]
    p.box("a", 60, y[0], "Is this the next message?", fill="soft", w=180)
    p.box("b", 300, y[0], "Which flights have waited 30, 45, 60 or more minutes?", fill="soft", w=230)
    p.box("c", 590, y[0], "Count the line from past events only", fill="soft", w=200)
    p.box("d", 850, y[1], "Chance of takeoff within nine time spans", fill="good", w=210)
    p.box("e", 1120, y[0], "Turn the chances into two takeoff times", fill="soft", w=210)
    p.box("f", 1120, y[2], "Decide what to tell the crew and passengers", fill="gray", w=210)
    p.edge("a", "b", "yes", "r", "l")
    p.edge("b", "c", out="r", into="l")
    p.edge("c", "d", "39 facts", "r", "t")
    p.edge("d", "e", "chances", "r", (.2, 1))
    p.edge("e", "f", "estimate", (.7, 1), (.7, 0))
    return p


def sequence():
    p = Page("sequence", "Sequence", "one minute of the day", "Half of the estimates were stored within about 0.2 seconds of the clock message. The slowest one took 5.1 seconds.", 1400, 800)
    names = ["Sender", "Pub/Sub", "Cloud Run", "Tree model", "Firestore"]
    X = {n: 140 + k * 280 for k, n in enumerate(names)}
    for n, x in X.items():
        p.box(f"h{x}", x - 85, 86, n, w=170, h=40, fill="soft")
        p.cell("", f"line;direction=south;html=1;strokeColor={LINE};dashed=1;", x - 5, 126, 10, 640)
    steps = [("Sender", "Pub/Sub", "1. flight 1013 left the gate at 11:31"), ("Pub/Sub", "Cloud Run", "2. deliver message with its number"), ("Cloud Run", "Firestore", "3. store the message"), ("Cloud Run", "Pub/Sub", "4. done, send the next one"),
             ("Sender", "Pub/Sub", "5. the clock shows 12:01"), ("Pub/Sub", "Cloud Run", "6. deliver the clock message"), (None, None, "7. Find the flights that have now waited 30, 45, 60 or more minutes."),
             ("Cloud Run", "Tree model", "8. facts for each of them"), ("Tree model", "Cloud Run", "9. chances of takeoff"), ("Cloud Run", "Firestore", "10. store the clock message with its estimates")]
    y = 166
    for a, b, text in steps:
        if a:
            p.arrow(X[a], y, X[b], y, text)
        else:
            p.box(f"n{y}", X["Cloud Run"] - 235, y - 24, text, w=470, h=38, fill="ask")
        y += 62
    return p


def states():
    p = Page("states", "States", "what can happen to one waiting flight", "A flight that returns to the gate and leaves again starts a new attempt.", 1400, 500)
    p.box("a", 60, 220, "<b>Left the gate</b><br>the flight joins the line", w=200, h=72, fill="soft")
    p.box("b", 420, 220, "<b>Waiting</b><br>an estimate every 15 minutes from minute 30 to 165", w=240, h=72, fill="ask")
    p.edge("a", "b", "", "r", "l")
    for id, y, t, fill in (("c", 110, "<b>Took off</b><br>it leaves the line and counts as a takeoff", "good"), ("d", 222, "<b>Went back to the gate</b><br>it leaves the line and counts as no takeoff", "bad"), ("e", 334, "<b>End not known</b><br>it leaves the line after 5 hours and is not scored", "gray")):
        p.box(id, 960, y, t, w=330, h=68, fill=fill)
    p.edge("b", "c", "takeoff time in the record", (1, .2), "l", points=[(740, 234), (740, 144)])
    p.edge("b", "d", "return in the record", "r", "l")
    p.edge("b", "e", "no usable time", (1, .8), "l", points=[(740, 278), (740, 368)])
    p.edge("d", "a", "leaves the gate again", (.5, 1), "b", points=[(1125, 312), (1340, 312), (1340, 440), (160, 440)])
    return p


def data():
    p = Page("data", "Data", "where the data goes", "Raw files and the trained model stay out of the repository. The scripts can make them again.", 1400, 560)
    p.zone(40, 84, 640, 440, "On the computer", GRAY)
    p.zone(710, 84, 310, 440, "In the repository")
    p.zone(1050, 84, 310, 440, "On the web page")
    p.box("raw", 70, 140, "<b>Flight files</b><br>64 months, about 1.8 GB", w=210, fill="gray")
    p.box("sky", 70, 280, "<b>Weather reports</b><br>used when at least 10 minutes old", w=210, fill="gray")
    p.box("tab", 400, 140, "<b>Taxi attempts</b><br>one row for each time a flight left the gate", w=240, fill="soft")
    p.box("fac", 400, 280, "<b>Cases</b><br>39 facts per flight and mark", w=240, fill="soft")
    p.box("mod", 400, 420, "<b>Trained methods</b><br>the tree model and two simple rules", w=240, fill="soft")
    p.box("rep", 750, 420, "<b>Results</b><br>source of every number in the README", w=230, fill="good")
    p.box("liv", 750, 280, "<b>Cloud test record</b><br>three replays and one failed attempt", w=230, fill="good")
    p.box("day", 1090, 420, "<b>Test results</b><br>by airport and minutes waited", w=230, fill="soft")
    p.box("web", 1090, 140, "<b>60 replay days</b><br>two for each of 30 airports", w=230, fill="soft")
    p.edge("raw", "tab", "clean", "r", "l")
    p.edge("sky", "fac", "", "r", "l")
    p.edge("tab", "fac", out="b", into="t")
    p.edge("fac", "mod", out="b", into="t")
    p.edge("mod", "rep", "test", "r", "l")
    p.edge("rep", "day", out="r", into="l")
    p.edge("mod", "liv", "", (1, .2), "l", points=[(695, 433), (695, 312)])
    p.edge("tab", "web", "replay the day event by event", "r", "l")
    return p


def failure():
    p = Page("failure", "Failure", "four problems and what happens", "The first, third and fourth problem happened on Google Cloud. The second one has an automatic test.", 1400, 700)
    rows = [("A message arrives twice", "Its number is lower than the next expected number", "The service confirms it and changes nothing", "242 repeats were recognized and all 2,074 estimates matched"),
            ("A message is missing", "Its number is higher than the next expected number", "The service refuses it, and Pub/Sub sends it again", "In the automatic test, both messages are then accepted in order"),
            ("The service is replaced in the middle of the day", "The new instance starts with an empty line", "It reads the stored messages and builds the line again", "2,601 messages were read, and the line was ready after 11 seconds"),
            ("The sender's sign-in expires", "Pub/Sub answers with error 401", "The sender signs in again and repeats the message", "The first attempt stopped here. The fix came after it")]
    for x, t in ((60, "Problem"), (400, "How it is noticed"), (740, "What the code does"), (1080, "Result")):
        p.text(x, 82, 260, 24, t, 14, BLUE, True)
    for k, row in enumerate(rows):
        for j, (t, fill) in enumerate(zip(row, ("bad", "plain", "ask", "good"))):
            p.box(f"r{k}{j}", 60 + j * 340, 116 + k * 142, t, w=260, h=94, fill=fill)
            if j:
                p.edge(f"r{k}{j - 1}", f"r{k}{j}", out="r", into="l")
    return p


def access():
    p = Page("access", "Access", "who could do what during the test", "Taken from live/create.sh. All of these rights ended when the parts were deleted.", 1400, 460)
    cols, X, W = ["Who", "Send messages", "Call the service", "Read and write the database", "Container image"], [50, 350, 610, 870, 1130], [290, 250, 250, 250, 210]
    rows = [("The service's own account", "no", "no", "only this database", "no"), ("The delivery account of Pub/Sub", "no", "yes", "no", "no"), ("A visitor without permission", "refused", "refused (403)", "refused", "refused"), ("The project owner", "yes", "yes", "yes", "yes")]
    for x, w, c in zip(X, W, cols):
        p.cell(c, f"html=1;whiteSpace=wrap;fillColor={BLUE};strokeColor=#ffffff;fontColor=#ffffff;fontStyle=1;fontSize=13;fontFamily=Helvetica;", x, 90, w + 10, 44)
    for k, r in enumerate(rows):
        for j, (x, w, t) in enumerate(zip(X, W, r)):
            color = FILL["soft"] if j == 0 else FILL["gray"] if t == "no" else FILL["bad"] if t.startswith("refused") else FILL["good"]
            p.cell(t, f"html=1;whiteSpace=wrap;fillColor={color};strokeColor=#ffffff;fontColor={INK};fontStyle={int(j == 0)};fontSize=13;fontFamily=Helvetica;", x, 134 + k * 64, w + 10, 64)
    p.text(50, 400, 1290, 40, "Only the call to the service was tried without permission. The other refusals follow from the settings.", 13, GRAY)
    return p


def delivery():
    p = Page("delivery", "Delivery", "from idea to a tested system", "Every finished step has a report or a test in the repository. Dashed steps are not done.", 1400, 420)
    steps = [("Plan", "pass rule written before the test", 0), ("Local build", "line, model, page and tests", 0), ("Test", "15 months, then one closed month", 0), ("Google Cloud", "three replays of one day", 0), ("Clean up", "all parts deleted and checked", 0), ("Publish", "GitHub, story page and a public demo", 1)]
    for k, (a, b, later) in enumerate(steps):
        p.box(f"d{k}", 40 + k * 226, 130, f"<b>{a}</b><br>{b}", w=186, h=96, fill="plain" if later else "good", dashed=bool(later))
        if k:
            p.edge(f"d{k - 1}", f"d{k}", out="r", into="l", dashed=bool(later))
    p.box("back", 492, 300, "The first cloud attempt stopped after about 5 minutes because a sign-in expired. The sender was corrected, and all three replays ran from the start.", w=640, h=60, fill="ask")
    p.edge("d3", "back", "found on Google Cloud", "b", (.4984, 0))
    return p


PAGES = [system, decisions, sequence, states, data, failure, access, delivery]


def main():
    pages = [f() for f in PAGES]
    source = ROOT / "architecture/tarmac-wait.drawio"
    source.write_text(f'<mxfile host="app.diagrams.net" type="device" pages="{len(pages)}">{"".join(p.xml() for p in pages)}</mxfile>\n')
    if "--no-export" in sys.argv:
        return
    from PIL import Image
    out = ROOT / "site/diagrams"
    out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp())
    for k, p in enumerate(pages, 1):
        png = folder / f"{p.id}.png"
        subprocess.run([DRAWIO, "--export", "--format", "png", "--scale", "2", "--border", "20", "--page-index", str(k), "--output", str(png), str(source)], check=True, capture_output=True)
        Image.open(png).convert("RGB").save(out / f"{p.id}.webp", quality=88, method=6)
    shutil.rmtree(folder)


if __name__ == "__main__":
    main()
