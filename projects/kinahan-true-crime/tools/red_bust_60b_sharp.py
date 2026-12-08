"""Sharpens the eye close-ups in "red bust 60 b" (matt, 2026-12-03: "why are they so blurred").

Three blurs stacked up on the close-ups: the constant depth blur (Camera Lens Blur 14) on the face inside every
"<who> eyerelit", the focus pull red_bust_60b.py put on each cut (16 down to 0), and the zoom (4.8-6.2x into a
1920x1080 render). This keeps only the glitch-hit blur spikes in the eye-lit faces, takes the focus pull off, turns
on collapse so each close-up renders from the full-size photo, and eases the zoom to eyes 400, one eye 520, half 340.

    python tools/red_bust_60b_sharp.py
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import red_bust_60b as B

COMP = "red bust 60 b"
SCALE = {"eyes": 400, "mouth": 520, "half": 340}
GLITCH_ONLY = ("var hits=[0.9,2.5]; var d=0.45; var e=0; for(var i=0;i<hits.length;i++){var u=(time-hits[i])/d; "
               "if(u>=0&&u<1) e=Math.max(e,1-u);} seedRandom(Math.floor(time*30),true); var f=random(); "
               "var k=e>0?e*(f>0.35?1:0.1):0; k*40")


def main():
    T = B.T
    st = []
    for w in ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]:
        for s in ("", "_l", "_r"):
            c = f"{w}{s} eyerelit"
            lit = [l["id"] for l in json.loads(T.cli("exec", "comp.info", json.dumps({"comp": c})).stdout)["layers"]
                   if l["type"] == "Composition"][0]
            st += [{"id": "comp.open", "params": {"comp": c}},
                   {"id": "prop.setExpression", "params": {"layer": lit, "path": "effects/#3/blurRadius", "expression": GLITCH_ONLY}}]
    info = json.loads(T.cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    st.append({"id": "comp.open", "params": {"comp": COMP}})
    n = 0
    for l in info["layers"]:
        kind = next((k for k in SCALE if f"_{k}_" in l["name"]), None)
        if not kind:
            continue
        name = l["name"]
        st += [{"id": "prop.setExpression", "params": {"layer": name, "path": "effects/#1/blurRadius", "expression": "0"}},
               {"id": "layer.setSwitch", "params": {"layers": [name], "switch": "collapse", "value": True}},
               {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": T.push(SCALE[kind], 0.08)}}]
        n += 1
    st.append({"id": "file.save", "params": {}})
    T.run(st, "rb60bsharp")
    print(f"24 eye-lit faces without the depth blur; {n} close-ups without the focus pull, collapsed, zoom eased")


if __name__ == "__main__":
    main()
