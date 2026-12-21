"""Offline evidence export. No identity reveal, scripts, network, action links, or external assets."""
from html import escape
from pathlib import Path
from engine.aggregation import require,team_id
from engine.content import screen
from .clearance import _verify_source_run


def safe(value):
    return escape(str(value),quote=True)


def table(headers,rows):
    head="".join("<th>"+safe(x)+"</th>" for x in headers)
    body="".join("<tr>"+"".join("<td>"+safe(cell)+"</td>" for cell in row)+"</tr>" for row in rows)
    return "<div><table><thead><tr>"+head+"</tr></thead><tbody>"+body+"</tbody></table></div>"


STYLE="""
body{margin:0;background:#f1f5f6;color:#183349;font:16px/1.5 system-ui,sans-serif}
main{max-width:1030px;margin:32px auto;padding:32px;background:white;border-top:6px solid #087567}
h1{font-size:2.25em;letter-spacing:-.04em;margin:.35em 0}
h2{font-size:1.3em;margin-top:28px} p,td{overflow-wrap:anywhere}
small,strong{color:#0c625b}small{font-weight:700;letter-spacing:.08em;text-transform:uppercase}
div{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.93em;text-align:left}
th,td{padding:10px 12px;border-bottom:1px solid #dbe5e7;vertical-align:top}
th{background:#16364d;color:white}tr:nth-child(even){background:#f4f8f8}
td:first-child{font-weight:650}aside{background:#eff8f6;padding:12px 18px;border-left:4px solid #088175}
footer{margin-top:35px;font:12px/1.7 monospace;overflow-wrap:anywhere}
@media(max-width:680px){main{margin:0;padding:16px}th,td{padding:6px}h1{font-size:1.7em}}
@media print{main{padding:0;margin:0}tr,h2{break-inside:avoid}h2{break-after:avoid}th{color:black}div{overflow:visible}}
"""


def page(title,team,body,footer):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'">'
            '<title>'+safe(title)+" · "+safe(team)+'</title><style>'+STYLE+'</style></head><body><main>'
            '<small>Kairos &nbsp; / &nbsp; '+safe(team)+'</small><h1>'+safe(title)+'</h1>'+
            body+'<footer>'+safe(footer)+'</footer></main></body></html>')


def export_cards(run,destination):
    source=Path(run)
    summary,lock,scores,registry=_verify_source_run(source)
    team=scores["idea"]["team"]
    team_id(team)
    flags={f for row in scores.values() for f in row.get("flags",[])}
    require(bool(registry) and not screen(registry) and not any(
        "injection" in f.lower() or "quarantined"==f for f in flags),
        "Missing or quarantined evidence. Use the protected review procedure.")
    synthetic="synthetic_only" in flags
    notice="<aside><strong>Synthetic exercise.</strong> No event decision.</aside>" if synthetic else ""
    body=notice+"<p>Review the original evidence before recording a rating. Use the source locations to check the deck, recording and logs.</p>"
    for name,kinds in [("Submission",{"readme","slide","transcript"}),
                       ("Independent observations",{"demo","test","code"}),
                       ("Related projects",{"reference"})]:
        selected=[(k,v["where"],v["text"]) for k,v in registry.items() if v["kind"] in kinds]
        if selected:
            body+="<h2>"+name+"</h2>"+table(["ID","Source","Text"],selected)
    body+="<h2>Manual scoring sheet</h2><p>Use the published event rubric. Enter a level from 1 to 5 with evidence. Leave unavailable areas for review.</p>"
    body+=table(["Area","Level","Source ID or timestamp","Reason"],[(x,"","","") for x in
               ("Idea and impact","Pitch content","Live delivery")])
    manual=page("Blind evidence packet",team,body,"Manual fallback  /  Keep judge records separate.")
    body=notice+"<p>Open after independent review. These are advisory results. A hold excludes the score from the published result.</p>"
    for area,title in [("idea","Idea and impact"),("pitch","Pitch content")]:
        r=scores[area]
        body+=("<h2>"+title+"</h2><aside><strong>"+safe(r["status"].upper())+"</strong> &nbsp; Median "+
              safe(r.get("score"))+" &nbsp; · &nbsp; Model gap "+safe(r.get("model_gap"))+"</aside>")
        body+="<p>"+safe(r.get("justification","Insufficient evidence for a score."))+"</p>"
        body+="<p><strong>Review flags</strong> &nbsp; "+safe(", ".join(r.get("flags",[])))+"</p>"
        if r.get("runs"):
            body+=table(["Model","Run","Level","Sources"],[(x["model"],x["run"],x["score"],", ".join(x["citations"])) for x in r["runs"]])
        body+="<h2>Evidence for "+title.lower()+"</h2>"
        body+=table(["ID","Source","Text"],[(k,registry[k]["where"],registry[k]["text"]) for k in r.get("citations",[])])
    review=page("Score review",team,body,"Freeze "+summary["freeze"]+"  /  Audit head "+summary["head"])
    destination.mkdir(exist_ok=False,parents=True)
    for key,html in (("blind-evidence",manual),("score-review",review)):
        (destination/(key+".html")).write_text(html,encoding="utf8")
    return team
