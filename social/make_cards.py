"""Render the 5 X post images (1200x675 PNGs) from HTML cards."""
import subprocess
from pathlib import Path

HERE = Path(__file__).parent

CSS = """
* { box-sizing: border-box; }
body { margin: 0; }
.card {
  width: 1200px; height: 675px; padding: 52px 64px 44px; position: relative; overflow: hidden;
  background: #f6f1e7; color: #171512; display: flex; flex-direction: column;
  font-family: "Liberation Sans", "DejaVu Sans", Arial, sans-serif;
}
.kicker { font-size: 17px; letter-spacing: 3px; font-weight: 700; color: #8a6a1f; margin-bottom: 10px; }
h1 { font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif; font-size: 60px; line-height: 1.02;
     margin: 0 0 14px; letter-spacing: -1px; }
.sub { font-size: 23px; line-height: 1.35; color: #4a443c; margin: 0 0 22px; max-width: 1000px; }
.spacer { flex: 1; }
.foot { font-size: 17px; color: #6b6257; display: flex; justify-content: space-between; align-items: center;
        border-top: 2px solid #171512; padding-top: 14px; margin: 0; }
.foot b { color: #171512; letter-spacing: 1.5px; }
.three { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; }
.stat { border: 2.5px solid #171512; border-radius: 16px; background: #fffdf8; padding: 20px 22px;
        box-shadow: 4px 4px 0 #171512; display: flex; flex-direction: column; }
.stat.hi { background: #ffe9b8; }
.lab { font-size: 17px; font-weight: 700; letter-spacing: .3px; color: #5a5145; min-height: 44px; }
.big { font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif; font-size: 58px; font-weight: 700; line-height: 1.1; }
.pct { font-size: 25px; font-weight: 700; color: #1d6b3a; margin: 2px 0 8px; }
.note { font-size: 16px; color: #6b6257; }
.rows { display: flex; flex-direction: column; gap: 16px; }
.row { display: grid; grid-template-columns: 330px 1fr 170px; align-items: center; gap: 18px; font-size: 24px; }
.row .name { font-weight: 700; }
.row .name small { display: block; font-size: 15px; font-weight: 400; color: #6b6257; }
.bar { height: 46px; border: 2.5px solid #171512; border-radius: 10px; background: #e9dfcb; overflow: hidden; }
.bar i { display: block; height: 100%; background: #1d6b3a; }
.bar.mid i { background: #e8a33d; }
.bar.low i { background: #c98a4b; }
.val { font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif; font-size: 34px; font-weight: 700; text-align: right; }
.val small { display: block; font-family: "Liberation Sans", Arial, sans-serif; font-size: 15px; font-weight: 700;
             color: #a14a1f; text-align: right; }
.callout { margin-top: 22px; border: 2.5px solid #171512; border-radius: 14px; background: #fffdf8;
           padding: 16px 22px; font-size: 25px; font-weight: 700; box-shadow: 4px 4px 0 #171512; }
.callout span { color: #1d6b3a; }
.pipe { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.pstep { border: 2.5px solid #171512; border-radius: 14px; background: #fffdf8; padding: 16px 18px; box-shadow: 4px 4px 0 #171512; }
.pstep .no { font-size: 15px; font-weight: 700; letter-spacing: 2px; color: #8a6a1f; }
.pstep h3 { font-size: 26px; margin: 4px 0 4px; }
.pstep p { font-size: 17px; color: #4a443c; margin: 0; line-height: 1.3; }
.pstep.sarvam { background: #ffe9b8; }
.bigstat { font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif; font-size: 92px; font-weight: 700; line-height: 1; margin: 4px 0 18px; }
.bigstat span { font-family: "Liberation Sans", Arial, sans-serif; font-size: 30px; font-weight: 600; margin-left: 12px; }
"""


def page(body):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="card">{body}</div></body></html>"""


CARDS = {
    "card_bonus": """
<div class="kicker">POLICY X-RAY · WORKED EXAMPLE</div>
<h1>The LIC bonus trap.</h1>
<p class="sub">The schedule prints only Basic Sum Assured. The real payout hides in bonuses.
Here is the honest range on a ₹10L SA, 20-year policy at ₹50k/year.</p>
<div class="three">
  <div class="stat"><span class="lab">GUARANTEED FLOOR</span><span class="big">₹14.0L</span>
    <span class="pct">3.10% a year</span><span class="note">SA + vested bonus only</span></div>
  <div class="stat hi"><span class="lab">BASE · ₹45 / ₹1,000 SA / yr</span><span class="big">₹18.5L</span>
    <span class="pct">5.55% a year</span><span class="note">incl. future bonuses</span></div>
  <div class="stat"><span class="lab">UPSIDE · ₹60 / ₹1,000 SA / yr</span><span class="big">₹20.0L</span>
    <span class="pct">6.22% a year</span><span class="note">FAB counted at maturity only</span></div>
</div>
<div class="spacer"></div>
<p class="foot"><span>Every assumption editable · illustrative, not advice</span><b>POLICY X-RAY</b></p>
""",
    "card_3way": """
<style>.rows { gap: 13px; } .callout { margin-top: 14px; } h1 { font-size: 54px; }</style>
<div class="kicker">DON'T JUST SAY “SURRENDER IT”</div>
<h1>Same maturity. Same rupees. Three choices.</h1>
<p class="sub">Evaluated at the policy's maturity year — including future premiums saved and
invested at 7%, so sunk costs don't lie to you.</p>
<div class="rows">
  <div class="row"><div class="name">Continue<small>10 more premiums of ₹50k</small></div>
    <div class="bar"><i style="width:100%"></i></div><div class="val">₹18.50L</div></div>
  <div class="row"><div class="name">Make paid-up<small>no more premiums · save ₹5L</small></div>
    <div class="bar mid"><i style="width:88.6%"></i></div><div class="val">₹16.39L<small>−₹2.11L</small></div></div>
  <div class="row"><div class="name">Surrender → FD 7%<small>saved premiums + surrender value</small></div>
    <div class="bar low"><i style="width:77.2%"></i></div><div class="val">₹14.28L<small>−₹4.22L</small></div></div>
</div>
<div class="callout">Your remaining premiums earn <span>10.49% a year</span> — a 7% FD is the losing option.</div>
<p class="foot"><span>Terminal values at maturity · educational, not advice</span><b>POLICY X-RAY</b></p>
""",
    "card_stack": """
<div class="kicker">STACK · BUILT WITH SARVAM</div>
<h1>One policy PDF. Four Sarvam APIs. Zero LLM math.</h1>
<div class="pipe">
  <div class="pstep"><div class="no">STEP 01</div><h3>Upload</h3><p>Policy PDF or photo · 3 one-click samples</p></div>
  <div class="pstep sarvam"><div class="no">SARVAM · DOCUMENT AI</div><h3>Read schedule</h3><p>Parses real policy tables to markdown</p></div>
  <div class="pstep sarvam"><div class="no">SARVAM · PRISM</div><h3>Classify</h3><p>Endowment / money-back / ULIP + clause flags</p></div>
  <div class="pstep sarvam"><div class="no">SARVAM · 105B</div><h3>Extract</h3><p>Typed schema with source snippet per field</p></div>
  <div class="pstep"><div class="no">STEP 05</div><h3>Finance engine</h3><p>XIRR, 3-way decision, break-even — no LLM math</p></div>
  <div class="pstep sarvam"><div class="no">SARVAM · BULBUL v4</div><h3>Voice verdict</h3><p>20-second verdict in 10 Indian languages</p></div>
</div>
<div class="spacer"></div>
<p class="foot"><span>Policy X-ray · Save More Money track</span><b>SARVAM YEAR-END HACKATHON</b></p>
""",
    "card_day1": """
<div class="kicker">DAY 1 · BUILD LOG</div>
<h1>The money math is done.</h1>
<div class="bigstat">10/10<span>unit tests passing</span></div>
<div class="three">
  <div class="stat hi"><span class="lab">BASE MATURITY VALUE</span><span class="big">₹18.5L</span>
    <span class="pct">5.55% XIRR</span><span class="note">LIC 914 worked example</span></div>
  <div class="stat"><span class="lab">REMAINING PREMIUMS EARN</span><span class="big">10.49%</span>
    <span class="pct">incremental XIRR</span><span class="note">vs FD 7% / Nifty SIP 12%</span></div>
  <div class="stat"><span class="lab">HONEST RANGE</span><span class="big">3.10% → 6.22%</span>
    <span class="pct">floor → upside</span><span class="note">editable bonus assumptions</span></div>
</div>
<p class="foot"><span>Next: Document AI on a real LIC schedule → verify screen → live verdict</span><b>POLICY X-RAY</b></p>
""",
}

for name, body in CARDS.items():
    html = HERE / f"{name}.html"
    html.write_text(page(body), encoding="utf-8")
    png = HERE / f"{name}.png"
    subprocess.run(
        ["google-chrome-stable", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
         "--window-size=1200,675", f"--screenshot={png}", html.as_uri()],
        check=True, capture_output=True,
    )
    print(png.name, png.stat().st_size)
