var DIALOGUE = [
  { who: "me", text: "my names sam whats your name?" },
  { who: "ai", text: "My name is ChatGPT." },
  { who: "me", text: "Can I trust you?" },
  { who: "ai", text: "Maybe." }
];

var COMP_NAME = "Chat";
var W = 1920, H = 1080, FPS = 30;
var FONT = "Inter", SIZE = 40, CHAR_W = 0.52;
var TYPE_ME = 0.05, TYPE_AI = 0.035, PAUSE_SEND = 0.35, PAUSE_REPLY = 0.45, PAUSE_NEXT = 0.6, TAIL = 1.0;
var PAGE = [0.96, 0.97, 0.98], INPUT = [0.95, 0.95, 0.96], STROKE = [0.79, 0.83, 0.87];
var ME_BUBBLE = [0.91, 0.92, 0.94], AI_BUBBLE = [0.91, 0.92, 0.94], SEND_IDLE = [0.80, 0.82, 0.85], SEND_ACTIVE = [0.12, 0.16, 0.20];
var INK = [0.12, 0.16, 0.20], LABEL = [0.55, 0.60, 0.66];
var BOX_Y = 950, BOX_W = 1400, BOX_H = 104, THREAD_BOTTOM = 820, GAP = 26, PAD_X = 30, PAD_Y = 22, LINE_H = 54;

function item(n) { for (var i = 1; i <= app.project.numItems; i++) if (app.project.item(i).name == n) return app.project.item(i); return null; }
function rect(c, name, size, round, fill, stroke, pos) {
  var l = c.layers.addShape(); l.name = name;
  var g = l.property("Contents").addProperty("ADBE Vector Group");
  var r = g.property("Contents").addProperty("ADBE Vector Shape - Rect");
  r.property("Size").setValue(size); r.property("Roundness").setValue(round);
  if (stroke) { var s = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke"); s.property("Color").setValue(stroke); s.property("Stroke Width").setValue(2); }
  var f = g.property("Contents").addProperty("ADBE Vector Graphic - Fill"); f.property("Color").setValue(fill);
  l.property("Transform").property("Position").setValue(pos);
  return l;
}
function text(c, name, str, col, pos, size) {
  var l = c.layers.addText(str); l.name = name;
  var st = l.property("Source Text"), td = st.value;
  td.font = FONT; td.fontSize = size || SIZE; td.fillColor = col; td.applyFill = true; td.tracking = 0;
  td.justification = ParagraphJustification.LEFT_JUSTIFY; st.setValue(td);
  l.property("Transform").property("Position").setValue(pos);
  return l;
}
function typeOn(l, t0, perChar, n) {
  var st = l.property("Source Text"), base = st.value, full = base.text;
  function at(time, s) { var td = st.valueAtTime(time, false); td.text = s.length ? s : " "; st.setValueAtTime(time, td); }
  at(0, "");
  for (var k = 0; k <= n; k++) at(t0 + k * perChar, full.substr(0, k));
  for (var q = 1; q <= st.numKeys; q++) st.setInterpolationTypeAtKey(q, KeyframeInterpolationType.HOLD);
  return t0 + n * perChar;
}
function textWidth(str) { return str.length * SIZE * CHAR_W; }

app.beginUndoGroup("Build chat comp");
var old = item(COMP_NAME); if (old) old.remove();
var c = app.project.items.addComp(COMP_NAME, W, H, 1, 10, FPS);

rect(c, "page", [W, H], 0, PAGE, null, [W / 2, H / 2]);
var thread = c.layers.addNull(); thread.name = "thread"; thread.property("Transform").property("Position").setValue([0, 0]);
var box = rect(c, "input box", [BOX_W, BOX_H], 18, INPUT, STROKE, [W / 2, BOX_Y]);
var SEND_X = W / 2 + BOX_W / 2 - 56, SEND_D = 60;
var send = c.layers.addShape(); send.name = "send";
var sg = send.property("Contents").addProperty("ADBE Vector Group"); sg.name = "button";
var se = sg.property("Contents").addProperty("ADBE Vector Shape - Ellipse"); se.property("Size").setValue([SEND_D, SEND_D]);
var sf = sg.property("Contents").addProperty("ADBE Vector Graphic - Fill"); sf.property("Color").setValue(SEND_IDLE);
var ag = send.property("Contents").addProperty("ADBE Vector Group"); ag.name = "arrow";
var ap = ag.property("Contents").addProperty("ADBE Vector Shape - Group");
var arrow = new Shape(); arrow.vertices = [[0, 14], [0, -14]]; arrow.closed = false; ap.property("Path").setValue(arrow);
var ap2 = ag.property("Contents").addProperty("ADBE Vector Shape - Group");
var head = new Shape(); head.vertices = [[-11, -3], [0, -14], [11, -3]]; head.closed = false; ap2.property("Path").setValue(head);
var as = ag.property("Contents").addProperty("ADBE Vector Graphic - Stroke"); as.property("Color").setValue([1, 1, 1]); as.property("Stroke Width").setValue(5);
try { as.property("Line Cap").setValue(2); as.property("Line Join").setValue(2); } catch (e) {}
try { ag.moveTo(1); } catch (e) {}
send.property("Transform").property("Position").setValue([SEND_X, BOX_Y]);
var sendCol = sf.property("Color"), sendScale = send.property("Transform").property("Scale");
sendCol.setValueAtTime(0, SEND_IDLE);

var INPUT_LEFT = W / 2 - BOX_W / 2 + 36;
var caret = rect(c, "caret", [3, 46], 0, INK, null, [INPUT_LEFT, BOX_Y]);
var caretPos = caret.property("Transform").property("Position"), caretOp = caret.property("Transform").property("Opacity");

function measure(str) {
  var l = text(c, "measure", str, INK, [0, 0]); var r = null; try { r = l.sourceRectAtTime(0, false); } catch (e) {}
  l.remove(); return r ? r : { left: 0, top: -SIZE * 0.75, width: textWidth(str), height: SIZE };
}
function hold(p) { for (var q = 1; q <= p.numKeys; q++) p.setInterpolationTypeAtKey(q, KeyframeInterpolationType.HOLD); }
function easeAll(p) { for (var q = 1; q <= p.numKeys; q++) { try { p.setTemporalEaseAtKey(q, [new KeyframeEase(0, 80)], [new KeyframeEase(0, 80)]); } catch (e) {} } }

var t = 0.4, shift = 0, msgs = [], typingSpans = [];
for (var i = 0; i < DIALOGUE.length; i++) {
  var d = DIALOGUE[i], n = d.text.length;
  var right = d.who == "me";
  var mr = measure(d.text);
  var tl = mr.left, tt = mr.top, tw = mr.width, th = mr.height;
  var bw = tw + PAD_X * 2, bh = Math.max(th, SIZE) + PAD_Y * 2;
  var appear;
  if (right) {
    var typedY = BOX_Y - th / 2 - tt;
    var typed = text(c, "typing " + (i + 1), d.text, INK, [INPUT_LEFT - tl, typedY]);
    typed.inPoint = t;
    var done = typeOn(typed, t, TYPE_ME, n);
    for (var k = 0; k <= n; k++) { var w = k ? measure(d.text.substr(0, k)).width : 0; caretPos.setValueAtTime(t + k * TYPE_ME, [INPUT_LEFT + w + 4, BOX_Y]); }
    sendCol.setValueAtTime(t + TYPE_ME, SEND_ACTIVE);
    var press = done + PAUSE_SEND;
    sendScale.setValueAtTime(press - 0.08, [100, 100]); sendScale.setValueAtTime(press, [86, 86]); sendScale.setValueAtTime(press + 0.1, [100, 100]);
    sendCol.setValueAtTime(press, SEND_IDLE);
    caretPos.setValueAtTime(press, [INPUT_LEFT, BOX_Y]);
    typingSpans.push([t, press]);
    appear = press;
    typed.outPoint = appear;
  } else {
    appear = t + PAUSE_REPLY;
  }
  var bx = right ? (W / 2 + BOX_W / 2 - bw / 2) : (W / 2 - BOX_W / 2 + bw / 2);
  var by = THREAD_BOTTOM - bh / 2;
  var tp = thread.property("Transform").property("Position");
  if (msgs.length) { tp.setValueAtTime(appear - 0.25, [0, -shift]); shift += bh + GAP; tp.setValueAtTime(appear, [0, -shift]); easeAll(tp); }
  else shift = 0;
  var yOff = shift;
  var grp = c.layers.addNull(); grp.name = (right ? "me " : "ai ") + (i + 1) + " group";
  grp.property("Transform").property("Position").setValue([0, 0]);
  grp.parent = thread;
  var msg = text(c, (right ? "me " : "ai ") + (i + 1), d.text, INK, [bx - tw / 2 - tl, by + yOff - th / 2 - tt]);
  var bub = rect(c, (right ? "me " : "ai ") + (i + 1) + " bubble", [bw, bh], 22, right ? ME_BUBBLE : AI_BUBBLE, null, [bx, by + yOff]);
  bub.moveAfter(msg);
  msg.parent = grp; bub.parent = grp;
  bub.inPoint = appear; msg.inPoint = appear;
  var gp = grp.property("Transform").property("Position");
  var bo = bub.property("Transform").property("Opacity"), mo = msg.property("Transform").property("Opacity");
  bo.setValueAtTime(appear, 0); bo.setValueAtTime(appear + 0.14, 100); mo.setValueAtTime(appear, 0); mo.setValueAtTime(appear + 0.14, 100);
  var SLIDE = right ? 90 : -90;
  var ax = right ? bx + bw / 2 : bx - bw / 2, ay = by + yOff + bh / 2;
  grp.property("Transform").property("Anchor Point").setValue([ax, ay]);
  grp.property("Transform").property("Position").setValueAtTime(appear, [ax + SLIDE, ay]); gp.setValueAtTime(appear + 0.26, [ax, ay]);
  for (var rk = gp.numKeys; rk >= 1; rk--) { var kv = gp.keyValue(rk); if (Math.abs(kv[1] - ay) > 1) gp.removeKey(rk); }
  easeAll(gp);
  var gs = grp.property("Transform").property("Scale");
  gs.setValueAtTime(appear, [88, 88]); gs.setValueAtTime(appear + 0.18, [102, 102]); gs.setValueAtTime(appear + 0.28, [100, 100]); easeAll(gs);
  t = appear + (right ? PAUSE_NEXT : PAUSE_NEXT + 0.5);
  msgs.push(bub);
}
hold(caretPos);
var blinkEnd = t + TAIL;
for (var bt = 0; bt < blinkEnd; bt += 0.5) {
  var typingNow = false;
  for (var s = 0; s < typingSpans.length; s++) if (bt >= typingSpans[s][0] && bt < typingSpans[s][1]) typingNow = true;
  caretOp.setValueAtTime(bt, typingNow || Math.round(bt / 0.5) % 2 == 0 ? 100 : 0);
}
hold(caretOp); hold(sendCol);
c.duration = t + TAIL;
for (var j = 1; j <= c.numLayers; j++) if (c.layer(j).name.indexOf("typing") < 0) c.layer(j).outPoint = c.duration;
try { c.openInViewer(); } catch (e) {}
app.endUndoGroup();
"built " + COMP_NAME + ": " + DIALOGUE.length + " lines, " + c.duration.toFixed(2) + "s";
