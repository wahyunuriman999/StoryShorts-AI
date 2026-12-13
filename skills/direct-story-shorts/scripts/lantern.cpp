// Orthographic software renderer. Geometry in metres, Y up, +Z toward audience.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float a) const { return {x * a, y * a, z * a}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
};
float sat(float a) { return clamp(a, 0.f, 1.f); }
float ease(float a) {
  a = sat(a);
  return a * a * (3 - 2 * a);
}
struct RGB {
  unsigned char r, g, b;
};
unsigned char channel(float a) { return (unsigned char)clamp(a, 0.f, 255.f); }
int W, H;
vector<RGB> rgb, bg;
vector<float> depth;
float beat, s, cx, cy, t, mw, mh, lit, sit, shift, phase, travel, pass, drop,
    lift;
string scene, cast, prop, cam, action, mood, voice;
V lamp;
int X(float x) { return W / 2 + int((x - cx) * s); }
int Y(float y) { return H / 2 - int((y - cy) * s); }
constexpr int ink = 0x271d37, hair = 0x30233a, cream = 0xffedbe, red = 0xc13a34,
              gold = 0xffad3d;
void ball(V p, float a, float b, float d, int col, float emit = 0) {
  int u = X(p.x), v = Y(p.y);
  float A = a * s, B = b * s;
  float r = col >> 16, g = (col >> 8) & 255, k = col & 255;
  V l = lamp - p;
  float f = lit * .67f / (1 + 5 * l.dot(l));
  l = l * (1 / sqrtf(.03f + l.dot(l)));
  for (int y = max(0, int(v - B)); y <= min(H - 1, int(v + B)); y++) {
    float j = (v - y) / B;
    float span = A * sqrtf(max(0.f, 1 - j * j));
    for (int x = max(0, int(u - span)); x <= min(W - 1, int(u + span)); x++) {
      float i = (x - u) / A, h = 1 - i * i - j * j;
      if (h <= 0)
        continue;
      float n = sqrtf(h), z = p.z + d * n;
      int q = y * W + x;
      if (depth[q] > z)
        continue;
      depth[q] = z;
      float light =
          .71f + .29f * max(0.f, .73f * j - .52f * i + .45f * n) + emit;
      float edge = 1 - n;
      edge *= edge;
      float warm = f * (.15f + max(0.f, l.dot({i, j, n})));
      float rim = edge * max(0.f, i + j * .5f);
      rgb[q] = {
          channel(r * light + warm * 182 + 98 * rim + 6),
          channel(g * light + warm * 93 + 104 * rim + 3),
          channel(k * light + warm * 23 + 120 * rim + 14 * (1 - .7f * light))};
    }
  }
}
void orb(V p, float a, int c) { ball(p, a, a, a, c); }
// Minimise normal discontinuities across long sleeves and bench beams.
void rod(V a, V b, float r, int c) {
  V v = b - a;
  int n = clamp(int(sqrtf(v.dot(v)) / (r * .26f)), 1, 60);
  for (int j = 0; j <= n; j++)
    orb(a + v * (float(j) / n), r, c);
}
void halo(V p, float a, float strength, int c) {
  float r = c >> 16, g = (c >> 8) & 255, b = c & 255;
  int x = X(p.x), y = Y(p.y);
  float R = s * a;
  for (int j = max(0, int(y - R)); j < min(H, int(y + R)); j++)
    for (int i = max(0, int(x - R)); i < min(W, int(x + R)); i++) {
      float h = max(0.f, 1 - ((j - y) * (j - y) + (i - x) * (i - x)) / (R * R));
      h = h * h * h * strength;
      auto &o = rgb[j * W + i];
      o = {channel(o.r + r * h), channel(o.g + g * h), channel(o.b + b * h)};
    }
}
// A steady signal after release. The base has a recessed push button.
float press() {
  return action == "on"
             ? ease((t - .30f) / 1.64f) * (1 - ease((t - 2.4f) / 1.06f))
             : 0;
}
void lantern() {
  V p = lamp;
  ball(p, .166, .185, .15, lit ? 0xffb437 : 0xaa4931, lit * .25);
  for (int i : {-1, 1}) {
    ball(p + V{0, i * .164f, 0}, .112, .03, .127, 0x793027);
    rod(p + V{i * .095f, .18, .02}, p + V{0, .31, .02}, .013, 0x7b3a26);
  }
  for (int i = -3; i <= 3; i++)
    ball(p + V{0, i * .036f, .015}, .17f - i * i * .004f, .012,
         .145f - i * i * .003f, lit ? 0xffd171 : 0xbc5838, .2 * lit);
  orb(p + V{0, -.202f + .019f * press(), .08}, .036, lit ? gold : 0xdd5642);
  // Keep the tassel visible when the light rests on the bollard.
  float settle = prop == "rail" ? 1.f : drop;
  rod(p + V{.081, -.18, .015},
      p + V{.104f + .04f * sinf(5 * t) * (1 - settle) + .111f * settle,
            -.32f + .155f * settle, .01f + .079f * settle},
      .017, red);
  for (int i : {-1, 1}) {
    ball(p + V{i * .126f, .018, .099}, .006, .076, .006, 0xaa4b20);
    orb(p + V{i * .099f, .141, .086}, .011, 0xffcd64);
  }
  halo(p, .53, .31 * lit, 0xff9324);
}
float wave(float t) { return sinf(t * 6.2831853f); }
float scale(char id) { return id == 'B' ? .83 : id == 'A' ? 1.1 : 1; }
float base(char id) {
  return (cast == "LAB" ? (id == 'L'   ? -.96f
                           : id == 'B' ? .96f
                                       : 0.f)
          : id == 'L'   ? -.575f
          : id == 'B'   ? .575f
                        : 0.f) +
         shift;
}
V rest(char id) {
  float h = scale(id);
  return {base(id) + (id == 'L' ? .32f : -.32f) - press() * .295f,
          (.94f + lift - .26f * sit) * h + .115f * press(), .52};
}
void human(char id) {
  bool girl = id == 'L', dad = id == 'A', talk = voice[0] == id;
  float dir = girl ? 1 : -1, h = scale(id), x = base(id),
        step = (action == "exit" ? 1.2f : travel) * wave(phase + dir * .055f),
        bob = .014f * wave(.34f * t + dir) + .046f * abs(step);
  int skin = dad    ? 0xbf704a
             : girl ? 0xffbc88
                    : 0xeb9865,
      coat = girl  ? 0xcb3d39
             : dad ? 0x245273
                   : 0xffb032,
      trim = girl  ? 0xffb546
             : dad ? 0xdda655
                   : 0x287576;
  float bend = (action == "lean"   ? .09f
                : action == "pass" ? .07f
                                   : 0.f) *
               sinf(t * 3.14159f / beat);
  float accent = sinf(3.14159f * t / beat);
  float response = (talk ? 1.f : .32f) * accent;
  if (action == "on" && girl)
    bend -= .085f * press();
  V hip{x, (.73f - .275f * sit + bob) * h, 0};
  V chest = hip + V{dir * bend, .37f * h, .025f};
  // Shift weight onto one foot, lift and tilt the opposite shoe.
  float gait = action == "exit" ? 1.25f : travel;
  float stride = phase + dir * .055f;
  // Lateral spacing stays positive in the frontal projection.
  for (float side : {-1.f, 1.f}) {
    V thigh = hip + V{.135f * side * h, 0, 0};
    float up = max(0.f, side * cosf(6.283f * stride));
    float lateral = (action == "exit" ? -.066f : .053f);
    V foot{x + h * side * (.16f + lateral * step),
           h * (.101f + .147f * up * gait),
           h * (.38f * sit + .168f * step * side)};
    V knee =
        (foot + thigh) * .5f + V{side * .025f, sit * .15f, .065f + .206f * sit};
    knee.z += .13f * up * gait;
    knee.x += .035f * side * up * gait;
    rod(thigh, knee, .108 * h, 0x343454);
    rod(knee, foot, .085 * h, 0x36344b);
    ball(foot + V{0, -.045f * h, .055}, .135 * h, .056 * h, .19 * h, cream);
    ball(foot + V{0, 0, .061}, .133 * h, .092 * h, .19 * h, 0x512d38);
    for (int k : {-1, 1})
      ball(foot + V{0, .037f * k * h, .245f * h}, .046f * h, .008f * h,
           .008f * h, cream);
  }
  ball((hip + chest) * .5, .32 * h, .426 * h, .26 * h, coat);
  ball(hip + V{0, -.04f, .01}, .326 * h, .112 * h, .258 * h, coat);
  rod(hip + V{0, 0, .25f * h}, chest + V{0, .05f, .25f * h}, .014 * h, trim);
  for (float y : {0.f, .126f, .252f})
    orb(hip + V{.04f, y * h, .26f * h}, .021 * h, cream);
  ball(chest + V{0, .105f * h, .06}, .34 * h, .102 * h, .31 * h, trim);
  if (girl) {
    // Edge stitching and a short loose scarf end.
    V tip = chest + V{-.21f + .056f * wave(t * .6f) * (.34f + travel),
                      -.11f + .04f * wave(t * 1.3f), .284};
    rod(chest + V{-.17, .105, .29}, tip, .05, trim);
    orb(tip, .052, 0xffcf66);
  }
  for (float side : {-1.f, 1.f}) {
    V a = chest + V{side * .27f * h, 0, 0};
    V hand = hip + V{side * .382f * h, .025f + abs(step) * .10f,
                     .1f + step * side * .19f + sit * .28f};
    float reach = 0;
    if (side == dir && !dad) {
      if (prop[0] == id)
        reach = action == "pass"    ? 1 - ease((pass - .6f) * 2.5f)
                : action == "place" ? 1 - ease((t - 3) / 1.1f)
                                    : 1;
      else if (action == "pass")
        reach = ease(pass * 2.5f);
    }
    float gesture = (talk || action == "greet" || action == "listen")
                        ? sinf(t * 3.14159f / beat)
                        : 0;
    if (action == "listen")
      gesture *= side == dir ? 1.65f : 0.f;
    if (talk && action != "greet")
      gesture *= side == dir ? .35f : .72f + .22f * wave(.82f * t);
    if (!talk && action == "lean")
      gesture = accent * .34f;
    hand.y += gesture * (action == "greet" ? .61 : .34);
    if (action == "greet")
      hand.x += .071f * gesture * wave(1.3f * t);
    if (action == "listen")
      hand.x += side * .097f * gesture;
    if (action == "walk" && talk && id == 'B' && mood == "hope" && side == 1)
      hand = hand * (1 - accent) + (chest + V{.44, .26, .32}) * accent;
    hand.z += gesture * .19f;
    hand =
        hand * (1 - reach) +
        (lamp + V{(action == "pass" ? -dir * .055f : 0.f), .31f, .02f}) * reach;
    if (girl && side < 0 && action == "on") {
      float q = press();
      hand = hand * (1 - q) + (lamp + V{-.037, -.252, .105}) * q;
    }
    // Two equal links meet in the plane orthogonal to the wrist target.
    V v = hand - a;
    V pole{side * .64f, -1.f, -.23f};
    V ortho = pole - v * (pole.dot(v) / max(.00001f, v.dot(v)));
    float radius = sqrtf(max(.0006f, .30f * .30f * h * h - .25f * v.dot(v)));
    V elbow = (a + hand) * .5f +
              ortho * (radius / sqrtf(max(.00001f, ortho.dot(ortho))));
    rod(a, elbow, .104 * h, coat);
    rod(elbow, hand, .092 * h, coat);
    orb(hand * .69 + elbow * .31, .10 * h, trim);
    V palm = hand + V{0, 0, .062f * h};
    orb(palm, .097 * h, skin);
    for (int digit = 0; digit < 3; digit++)
      ball(palm + V{.041f * h * side, (-.048f + .04f * digit) * h, .058f * h},
           .047 * h, .025 * h, .031 * h, skin);
    orb(palm + V{-side * .052f * h, .052f * h, .054f * h}, .041 * h, skin);
  }
  // Local face basis with yaw, roll, pupil saccades and separate jaw timing.
  bool sad = mood == "sad" || mood == "worry", smile = mood == "smile",
       shock = mood == "shock";
  float yaw = dir * (.31f + .06f * wave(t * .37f) +
                     (action == "look" ? .19f * sinf(t * 3.14159f / beat) : 0));
  if (action == "shake")
    yaw += .26f * wave(1.2f * t) * sinf(t * 3.14159f / beat);
  if (action == "exit")
    yaw = -.56f;
  if (action == "walk" || action == "run")
    yaw *= .65f;
  if (action == "on" && girl)
    yaw -= press() * .30f;
  if (action == "reply")
    yaw = -dir * .18f;
  if (dad && action == "greet")
    yaw = .36f * wave(.23f * t);
  yaw += response * .08f * wave(.57f * t + dir);
  float roll = dir * (.044f + .048f * wave(.24f * t) + .09f * bend);
  float nod = action == "nod"
                  ? .049f * wave(t * 1.24f) * sinf(t * 3.14159f / beat)
              : talk ? .014f * wave(2 * t)
                     : 0;
  float downward =
      (action == "pass" || action == "place" || action == "on") ? accent : 0;
  nod += response * (.021f * wave(.74f * t) + .013f * wave(1.7f * t)) -
         .05f * downward;
  V head = chest + V{dir * bend, (.56f + nod - .054f * sad) * h, .035f};
  auto at = [&](float a, float b, float c) {
    return head + V{a * cosf(yaw) + c * sinf(yaw) - b * roll, b + a * roll,
                    c * cosf(yaw) - a * sinf(yaw)} *
                      h;
  };
  ball(head, .46 * h, .469 * h, .439 * h, skin);
  ball(at(0, .157, -.084), .489 * h, .39 * h, .459 * h, hair);
  if (girl) {
    orb(at(-.24, .46, -.21), .225 * h, hair);
    orb(at(-.35, .394, -.01), .083 * h, gold);
  }
  for (float side : {-1.f, 1.f}) {
    orb(at(side * .437, -.03, 0), .086 * h, skin);
    ball(at(side * .42, .126, .09), .071 * h, .161 * h, .088 * h, hair);
  }
  for (int j = -2; j <= 2; j++) {
    float a = j * .161f;
    ball(at(a, .326f + .04f * wave(.17f * j), .3f - a * a), .165 * h, .132 * h,
         .14 * h, hair);
  }
  if (!girl) {
    ball(at(0, .434, 0), .508 * h, .234 * h, .5 * h, dad ? 0x22334a : trim);
    ball(at(0, .355, .205), .535 * h, .067 * h, .421 * h, dad ? ink : 0x1b5360);
    orb(at(0, .665, 0), .052 * h, gold);
  }
  float eyeClock = t +
                   (girl  ? .4f
                    : dad ? 1.3f
                          : 1.85f) +
                   .527f * int(beat * 24);
  float open =
      .99f - .95f * ease((abs(wave(eyeClock * .151f)) - .994f) / .006f);
  float glance = dir * (.015f * wave(.4f * t) + .008f);
  for (float side : {-1.f, 1.f}) {
    float a = side * .171f, b = -.029f - (sad ? .032f : 0) - downward * .044f +
                                (action == "reply" ? .047f : 0);
    ball(at(a, b, .406), .075 * h, .105 * h * open, .045 * h, ink);
    if (open > .48f)
      ball(at(a, b - .034f, .438), .046 * h, .042 * h * open, .014 * h,
           0x66342c);
    if (open > .45) {
      orb(at(a - .012 + glance, b + .045, .449), .019 * h, 0xfff4dc);
      orb(at(a + .019 + glance, b - .026, .45), .009 * h, 0xf29858);
    }
    ball(at(side * .257, -.144, .337), .067 * h, .024 * h, .024 * h, 0xe0785e);
    float by = .132f + .052f * shock + .013f * wave(t * .73f) +
               .022f * response * side - .04f * downward;
    rod(at(a - side * .052f, by + (sad ? .043f : .009f), .414),
        at(a + side * .057f, by - .012f, .367), .018 * h, hair);
  }
  orb(at(0, -.115, .431), .033 * h, skin);
  if (dad)
    for (float side : {-1.f, 1.f})
      ball(at(.065f * side, -.18, .418), .078 * h, .024 * h, .029 * h, hair);
  float my = dad ? -.257f : -.218f;
  if (talk && mh > .002) {
    ball(at(0, my, .397), mw * h, mh * h, .029 * h, 0x562137);
    if (mh > .035)
      ball(at(0, my - .022, .422), mw * h * .56, .014 * h, .012 * h, 0xf68773);
  } else if (shock && !talk)
    orb(at(0, my, .396), .031 * h, ink);
  else
    for (float side : {-1.f, 1.f})
      rod(at(0, my, .399),
          at(side * .069,
             my + (smile ? .034f
                   : sad ? -.018f
                         : .009f),
             .391),
          .011 * h, ink);
}
float blink(float a) {
  return (a > .43 && a < .8) || (a > 1.15 && a < 1.52) ||
         (a > 1.96 && a < 3.65);
}
void frame(int index, int seat, int light) {
  travel = action == "walk" ? 1.f : action == "run" ? 1.5f : 0;
  phase = t * (travel > 1 ? 1.78f : 1.09f);
  shift = travel ? .18f * (t - beat * .5f) : 0;
  if (action == "exit") {
    shift = -3.8f * ease(t / 4.5f);
    phase = t * 1.6f;
  }
  sit = action == "sit"     ? ease((t - 1) / 1.65f)
        : action == "stand" ? 1 - ease((t - .7f) / 1.65f)
                            : seat;
  pass = action == "pass" ? ease((t - .62f) / 3.6f) : 0;
  drop = action == "place" ? ease((t - .63f) / 2.39f) : 0;
  lift = (action == "lift" || action == "signal")
             ? .175f * sinf(t * 3.14159f / beat)
             : 0;
  if (action == "walk" || action == "run")
    lift += .045f * abs(wave(phase));
  lit = action == "off"      ? 1 - ease((t - 1) / .18f)
        : action == "on"     ? ease((t - 1.95f) / .09f)
        : action == "signal" ? (blink(t) || t >= 3.65f)
                             : light;
  lamp = rest(prop[0]);
  V rail{.19, .682, .545};
  if (action == "pass")
    lamp = rest('L') * (1 - pass) + rest('B') * pass +
           V{0, .10f * sinf(3.14159f * pass), 0};
  if (action == "place")
    lamp = lamp * (1 - drop) + rail * drop;
  if (prop == "rail")
    lamp = rail;
  if (scene == "kapal")
    lamp = {-1.03, 1.74, -2};
  if (action == "walk" && prop == "B" && mood == "worry")
    lamp.x += .014f * wave(6 * t);
  float zoom = 1 + .053f * ease(t / beat);
  if (index % 3 == 0)
    zoom = 2.053f - zoom;
  cx = 0;
  cy = 1.33;
  s = W / (cast == "LAB" ? 3.62f : 2.95f) * zoom;
  if (!travel && action != "exit")
    cx = .05f * wave(t * .17f);
  if (cam == "hands" || cam == "lamp") {
    s = W / (cam == "lamp" ? 1.11f : 1.68f) * zoom;
    cx = lamp.x;
    cy = lamp.y + (action == "on" ? -.015f : .115f);
    if (action == "pass") {
      s = W / (1.66f - .18f * sinf(3.14159f * t / beat)) * zoom;
      cy += .094f;
    }
    if (action == "still") {
      s = W / (1.27f + .56f * ease(t / beat));
      cy += .28f * ease(t / beat);
    }
    if (action == "signal" && scene == "bengkel") {
      s = W / (1.62f - .39f * ease(t / beat));
      cy += .37f;
    }
  } else if (cam != "wide") {
    char id = cam[0];
    cx = base(id) + (id == 'L' ? .054f : -.054f);
    cy = (1.49f - .275f * sit) * scale(id);
    s = W / (1.39f * scale(id)) * zoom;
  }
  if (action == "reply") {
    // Reverse angle from the pier, looking out over the water.
    cy = 1.31f;
    cx = .094f * wave(t * .18f);
    s = W / (2.53f - .41f * ease(t / beat));
  }
  if (action == "distant") {
    cx = -.6f;
    cy = 1.74f;
    s = W / (2.65f - .81f * ease(t / beat));
  }
  if (scene == "dermaga" && cast == "LB" && cam == "wide")
    cy = 1.56f;
  if (scene == "kapal" && cam == "wide" && action != "distant") {
    cx = -.35f;
    cy = 1.49f;
  }
  // Parallax for travel, held camera at exit.
  float pan = travel ? (t - beat * .5f) * .265f : 0;
  vector<int> cols(W);
  for (int i = 0; i < W; i++)
    cols[i] =
        clamp(int(1200 + 400 * ((i - W * .5f) / s + cx * .81f + pan)), 0, 2399);
  for (int j = 0; j < H; j++) {
    int row = 2400 * clamp(int(1920 - 400 * ((H * .5f - j) / s + cy)), 0, 2799);
    for (int i = 0; i < W; i++)
      rgb[j * W + i] = bg[row + cols[i]];
  }
  fill(depth.begin(), depth.end(), -100.f);
  if (scene == "dermaga" || scene == "kapal") {
    for (int m = 0; m < 6; m++)
      halo({-2.f + m * .74f + .17f * wave(t * .09f + m),
            1.69f + .18f * wave(m * .24f), 0},
           .95, .14, 0xb6c5eb);
  }
  if (scene == "kapal" || action == "reply") {
    // Reverse between the light on the shore and the mast on the water.
    bool reply = action == "reply";
    V source = reply ? V{.06f + .04f * wave(.16f * t),
                         1.395f + .019f * wave(.45f * t), -3.f}
                     : V{-1.03, 1.74, -3};
    if (reply) {
      rod(source + V{0, 0, -.1}, source + V{0, -.34, -.1}, .013f, 0x322438);
      rod(source + V{-.27f, -.40f, -.04f}, source + V{.28f, -.40f, -.04f},
          .105f, 0x1d203a);
      rod(source + V{-.397f, -.329f, .02f}, source + V{.371f, -.329f, .02f},
          .027f, 0x802e35);
      for (int w = -2; w <= 2; w++)
        ball(source + V{w * .079f, -.40f, .082f}, .022, .022, .009, 0xffba65);
      rod(source + V{-.15, -.26, -.02}, source + V{.15, -.26, -.02}, .082,
          0xd88b62);
      for (int w = -2; w <= 2; w++)
        ball(source + V{w * .071f, -.26f, .075}, .025, .033, .01, 0x392336);
      rod(source + V{-.229f, -.189f, .02f}, source + V{.222f, -.189f, .02f},
          .024f, 0x352039);
      rod(source + V{-.187f, -.12f, -.05f}, source + V{-.187f, -.22f, -.05f},
          .035f, 0x251935);
      for (int i = 0; i < 48; i++) {
        float w = .23f * wave(.15f * t + .053f * i);
        ball(source + V{w, -.525f - .018f * i, -.3f}, .072, .004, .002,
             0x756293);
        if (blink(t))
          halo(source + V{w * .31f, -.535f - .017f * i, -.2f}, .066,
               .23f * (1 - i / 48.f), 0xff9824);
      }
      for (int i = 0; i < 2; i++) {
        float u = i ? .88f : -.88f;
        rod({u, -1.1f, .43f}, {u, .447f, .43f}, .11, 0x191335);
        for (float y : {.28f, .34f, .40f})
          ball({u, y, .44}, .125, .035, .127, 0x843e3a);
      }
      for (int i = 0; i <= 50; i++) {
        float u = (i - 25) / 25.f;
        orb({.88f * u, .08f + .25f * u * u, .77}, .017, 0x28162f);
      }
    }
    float k = action == "distant" || reply ? blink(t) : .20f;
    ball(source, .057, .057, .06, k ? 0xffe590 : 0x633934, k * .45);
    halo(source, .49, k * .94, 0xff9f44);
    halo(source, .21, k * .68, 0xffeca4);
  }
  if ((scene == "pasar" && !travel) || scene == "bengkel") {
    rod({-1.18, .37, -.28}, {1.18, .37, -.28}, .106, 0x90442e);
    for (float a : {-1.f, 1.f})
      rod({a, 0, -.29}, {a, .36, -.29}, .071, 0x44263b);
  }
  if (scene == "dermaga" && action != "reply") {
    rod({.19, 0, .43}, {.19, .407, .43}, .125, 0x704042);
    for (float y : {.12f, .18f, .24f})
      ball({.19f, y, .44}, .137, .035, .127, 0xc18c5c);
    ball({.19, .43, .47}, .22, .071, .27, 0xad6845);
  }
  if (action != "reply") {
    for (char id : cast) {
      V p{base(id), -.02, -.6};
      ball(p, .44, .057, .01, 0x271f38);
    }
    for (char id : cast)
      human(id);
    if (scene != "kapal")
      lantern();
  }
  // Apply drifting motes after opaque surfaces.
  for (int i = 0; i < 38; i++) {
    V p{2.1f * wave(.381f * i) + .1f * wave(t * .16f + i),
        fmodf(17.32f * i + t * .124f, 5) - .74f, 1};
    halo(p, .019f + .013f * wave(.7f * i), .35f + .33f * wave(.25f * t + i),
         0xffdb84);
  }
}
int main(int argc, char **argv) {
  if (argc != 4)
    return 2;
  W = atoi(argv[1]);
  H = W * 16 / 9;
  if (W < 90 || W > 2160)
    return 3;
  rgb.resize(W * H);
  depth.resize(W * H);
  bg.resize(2400 * 2800);
  FILE *f = fopen(argv[2], "rb");
  if (!f || fread(bg.data(), 3, bg.size(), f) != bg.size())
    return 4;
  fclose(f);
  int i, seat, light, idx;
  if (!(cin >> scene >> cast >> prop >> cam >> action >> mood >> voice >>
        seat >> light >> idx >> beat))
    return 5;
  if (cast == "-")
    cast = "";
  while (cin >> i >> mw >> mh) {
    t = i / 24.f;
    frame(idx, seat, light);
    if (fwrite(rgb.data(), 3, rgb.size(), stdout) != rgb.size())
      return 6;
  }
}
