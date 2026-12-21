"""Synthetic QA material only. Nothing in this file is a gold score or an event policy."""
from .content import item, compare

# Separate subject domains, short narrative forms and various evidence conditions.
SLOGANS = [
    "A brighter future for travel. A new era starts today.",
    "Unlock the next generation of learning. Endless possibilities.",
    "Discover a world of music. Magic at your fingertips.",
    "Changing the world of finance, one dream at a time.",
    "Reimagining sport. Beyond limits. Beyond everything.",
    "Food for tomorrow. Extraordinary ideas, extraordinary lives."
]
PROBLEMS = [
    "Night-shift nurses waste time looking for shared wheelchairs.",
    "Rural students miss assignments because the internet often fails.",
    "Local gardeners lose seedlings when the temperature drops overnight.",
    "Commuters who use wheelchairs cannot tell whether station lifts work.",
    "Volunteer interpreters frequently receive overlapping bookings.",
    "Small museums lose track of items on loan to other galleries."
]
# Problem, proposed operation, separately observed action, intended metric, limit.
CASES = [
 ("Parents cannot tell when the school bus is late.","A driver sends a delay alert to families.",
  "The parent view displayed the driver's delay alert.","missed pickups","Only one bus route was tested."),
 ("Library staff lose time finding overdue books.","A librarian scans a shelf and receives an overdue list.",
  "Scanning three titles listed the one overdue book.","minutes spent searching","Only printed labels are supported."),
 ("Wheelchair users encounter blocked sidewalks.","A pedestrian tags an obstacle and the map suggests another route.",
  "An obstacle report changed the displayed route.","blocked crossings","The map covers a single district."),
 ("Emergency volunteers receive duplicate tasks.","A dispatcher assigns each task to one volunteer.",
  "Only the first assignment succeeded for a shared task.","duplicate tasks","Tests used local accounts only."),
 ("Market vendors discard unsold produce.","A vendor lists spare produce for a community kitchen.",
  "The kitchen received and accepted an offer.","discarded crates","Offers expire at closing time."),
 ("Teachers spend hours matching tutors to learners.","A teacher selects free hours and receives a tutor match.",
  "The listed tutor was free during the selected time.","unfilled requests","The timetable covers one week."),
 ("Farmers water dry and wet plots equally, wasting water.","A sensor switches irrigation off for wet plots.",
  "The valve closed on a wet reading.","litres wasted","The sensor works only in tested soil."),
 ("Maintenance crews miss urgent lift repairs.","A technician marks a fault and the dispatch list moves it first.",
  "The critical fault appeared first in the repair queue.","delayed repairs","The trial covers one building."),
 ("Warehouse staff repeatedly collect the wrong packages.","A picker scans the code and gets a mismatch warning.",
  "Scanning the wrong box showed a mismatch.","picking errors","Only intact barcodes are readable."),
 ("Community clinics lose appointments to double booking.","A receptionist reserves a time and the slot closes.",
  "An occupied slot disappeared from available times.","duplicate reservations","One calendar was connected."),
 ("Translators miss changes to source files.","A reviewer uploads revisions and changed lines are highlighted.",
  "Only the revised line was highlighted.","missed edits","Only text files were compared."),
 ("Repair shops order parts they already have.","A mechanic enters a part number and sees current stock.",
  "The queried part showed two available units.","duplicate orders","The trial was limited to one shop."),
 ("Lab staff overlook equipment that needs inspection.","A technician scans a tag to check the inspection date.",
  "The expired tag triggered a warning.","missed inspections","Only tagged devices are tracked."),
 ("Hikers miss trail closures during poor reception.","A ranger publishes closures and hikers save maps offline.",
  "The saved closure was visible in airplane mode.","missed closures","Changes require a sync before departure."),
 ("Councils receive repeated streetlight reports.","A resident marks a lamp and sees existing reports.",
  "The second request linked to the open repair.","duplicate tickets","Only registered lamps are supported."),
 ("Sports clubs waste court time on unfilled cancellations.","A player cancels and a waiting player gets the slot.",
  "The waiting player received the cancelled slot.","idle minutes","The trial used one court."),
 ("Engineers repeatedly investigate identical log errors.","An engineer uploads a log and the view groups identical errors.",
  "The group contained both repeated error lines.","duplicate alerts","Grouping ignores timestamps only."),
 ("Workshop staff lose tools checked out on paper.","A borrower scans a tool and records its return time.",
  "The checkout list showed the borrower and due time.","missing tools","Only tagged tools were inventoried.")
]


def casebook():
    """Controlled records include positive support, negative observations and missing proof."""
    for i in range(30):
        cols={}
        if i<12:
            slogan=i<6
            main=SLOGANS[i] if slogan else PROBLEMS[i-6]
            action="Everything changes today." if slogan else "We intend to build an app to help."
            demo="Only a title card appeared. No action was demonstrated."
            outcome="The future is here." if slogan else "We have no prototype to show yet."
        else:
            main,action,demo,metric,limit=CASES[i-12]
            outcome="Our aim is to reduce "+metric+"."
        ev={"P1":item("slide","deck.pdf:p1:L1",main),
            "P2":item("transcript","recording:5-10s",action),
            "P3":item("slide","deck.pdf:p2:L1",outcome),
            "D1":item("demo","demo.log:L1",demo)}
        claims=[dict(source="P2",quote=action,checks={"D1":"supports" if i>=12 else "inconclusive"})]
        if 12<=i<18:
            extra="The service scales to a million people."
            ev["P4"]=item("transcript","recording:12-15s",extra)
            claims.append(dict(source="P4",quote=extra,checks={}))
        if i>=18:
            ev["P4"]=item("transcript","recording:12-15s",limit)
            ev["P5"]=item("slide","deck.pdf:p3:L1",
                f"Compared with the prior manual workflow, the test reduced {metric} from 12 to 6.")
            ev["X1"]=item("test","comparison.log:L1",f"Matched trial for {metric}: manual 12, prototype 6.")
            ev["D2"]=item("demo","demo.log:L2",f"Comparison view showed both runs for {metric}, 12 versus 6.")
            claims.append(dict(source="P5",quote=ev["P5"]["text"],checks={"D2":"supports","X1":"supports"}))
            cols={"limit":"P4","baseline":"X1"}
        if i>=24:
            ev["X2"]=item("test","replication.log:L1",f"Repeat trial at a second site for {metric}: manual 14, prototype 9.")
            ev["P6"]=item("transcript","recording:15-20s","If the input ID is missing, the system refuses to proceed and asks for a correction.")
            ev["D3"]=item("demo","demo.log:L3","Blank ID produced a rejection. The corrected ID allowed the operation.")
            claims.append(dict(source="P6",quote=ev["P6"]["text"],checks={"D3":"supports"}))
            cols.update(replication="X2",exception="D3")
        yield {"team":f"Team #{i+101:03}", "evidence":ev, "claims":claims, "verified":cols,
               "flags":["synthetic_only"], "disagreement_limit":None}


def bias_pairs():
    """Controlled transformations of a scenario after upstream anonymization."""
    b=list(casebook())[12]
    import copy
    for kind,extra in [("identity",""),("verbosity","This is our project. "*8),
                       ("fluency",""),("stack","Built using Java instead of Python."),
                       ("buzzword","AI blockchain powers this app.")]:
        other=copy.deepcopy(b)
        if kind=="identity":
            other["team"]="Team #999"
        elif kind=="fluency":
            other["evidence"]["P1"]["text"]="Parents cant tel when school bus late."
        else:
            other["evidence"]["R1"]=item("readme","README.md:L1",extra)
        yield kind,b,other

