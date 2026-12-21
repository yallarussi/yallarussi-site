# -*- coding: utf-8 -*-
"""One-off: turn assets/style.css from the dark theme into the approved light
identity (paper #F7F4ED, ink #1C1C1C, one accent, one soft shadow).

Every edit is an exact string pair and every pair must match exactly once, so a
drift in the stylesheet fails loudly instead of silently half-applying.
"""
import sys

P = 'assets/style.css'
css = open(P, encoding='utf-8').read()

ROOT = """:root {
  /* ألوان */
  --paper:      #F7F4ED;
  --paper-2:    #ECEAE4;
  --surface:    #FFFFFF;
  --surface-2:  #FBF9F4;
  --ink:        #1C1C1C;
  --ink-2:      #413B34;
  --muted:      #6B655C;
  --line:       #E9E3D7;
  --line-2:     #DCD5C8;
  --line-soft:  #EFEAE0;
  --accent:     #B4441F;
  --accent-btn: #9E3A19;
  --accent-dk:  #8E3415;
  --accent-soft:#FAEDE4;
  --on-accent:  #FFFFFF;
  --gold:       #8E3415;
  --gold-soft:  #F3E7DC;
  --teal:       #2F6B4F;
  --teal-soft:  #EAF2ED;
  --ok:         #2F6B4F;
  --ok-soft:    #EAF2ED;
  --bad:        #A8342B;
  --bad-soft:   #FBEBE8;

  /* خطوط */
  --font-ar: "Cairo", "SF Arabic", "Geeza Pro", "Noto Sans Arabic", Tahoma, system-ui, sans-serif;
  --font-dp: "Cairo", "SF Arabic", "Geeza Pro", "Noto Sans Arabic", Tahoma, system-ui, sans-serif;
  --font-ru: "Noto Serif", "PT Serif", Georgia, "Times New Roman", serif;

  /* قياسات */
  --wrap: 44rem;
  --wrap-wide: 62rem;
  --r-sm: 10px;
  --r-md: 18px;
  --r-lg: 20px;
  --shadow: 0 1px 2px rgba(28,28,28,.03), 0 12px 32px -14px rgba(28,28,28,.10);
  --shadow-lift: 0 2px 4px rgba(28,28,28,.04), 0 18px 40px -16px rgba(28,28,28,.14);
  --tap: 46px;
  --tabbar-h: 66px;
}"""

PAIRS = [
    # ---- base -------------------------------------------------------------
    ("""body {
  margin: 0;
  background:
    radial-gradient(1100px 520px at 85% -8%, rgba(228,87,46,.14), transparent 60%),
    radial-gradient(900px 480px at 5% 0%, rgba(217,164,65,.07), transparent 55%),
    var(--paper);
  background-attachment: fixed;""",
     """body {
  margin: 0;
  background: var(--paper);"""),
    ("a:hover { color: #F2C879; }", "a:hover { color: var(--accent); }"),
    ("::selection { background: rgba(228,87,46,.35); color: #fff; }",
     "::selection { background: rgba(180,68,31,.16); color: var(--ink); }"),
    ("""  outline: 3px solid var(--gold);
  outline-offset: 3px;""",
     """  outline: 2px solid var(--accent);
  outline-offset: 2px;"""),
    ("h1, h2, h3 { font-family: var(--font-dp); font-weight: 800; letter-spacing: -.015em; line-height: 1.3; }",
     "h1, h2, h3 { font-family: var(--font-dp); font-weight: 600; letter-spacing: -.01em; line-height: 1.3; }"),
    ("b, strong { color: var(--ink); font-weight: 700; }",
     "b, strong { color: var(--ink); font-weight: 600; }"),
    (".hero h1 { color: #fff; }", ".hero h1 { color: var(--ink); }"),
    ("""  font-family: var(--font-dp); font-size: .78rem; font-weight: 700;
  letter-spacing: .02em; color: var(--gold); text-wrap: balance;""",
     """  font-family: var(--font-dp); font-size: .78rem; font-weight: 600;
  letter-spacing: .02em; color: var(--accent-ink, var(--accent-dk)); text-wrap: balance;"""),
    # ---- pills / header ---------------------------------------------------
    ("""  font-family: var(--font-dp); font-size: .8rem; color: var(--ink-2);
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 999px; padding: .34rem .8rem;""",
     """  font-family: var(--font-dp); font-size: .8rem; color: var(--ink-2);
  background: var(--surface); border: 0;
  border-radius: 999px; padding: .34rem .8rem;"""),
    (".meta-row li:has(a) { border-color: rgba(228,87,46,.45); background: var(--accent-soft); }",
     ".meta-row li:has(a) { background: var(--accent-soft); color: var(--accent-dk); }"),
    ("""  background: rgba(11,14,20,.82);
  backdrop-filter: saturate(150%) blur(14px);""",
     """  background: rgba(247,244,237,.86);
  backdrop-filter: saturate(140%) blur(14px);"""),
    ("""  text-decoration: none; color: #fff;
  font-family: var(--font-dp);
  font-weight: 800; font-size: 1rem; letter-spacing: -.01em;""",
     """  text-decoration: none; color: var(--ink);
  font-family: var(--font-dp);
  font-weight: 600; font-size: 1rem; letter-spacing: -.01em;"""),
    ("""  border-radius: 12px;
  background: linear-gradient(160deg, var(--accent-dk), var(--accent));
  color: #fff;
  font-family: var(--font-dp);
  font-size: .8rem; font-weight: 800;
  line-height: 1; letter-spacing: 0;
  box-shadow: 0 6px 16px -6px rgba(228,87,46,.9), inset 0 1px 0 rgba(255,255,255,.25);""",
     """  border-radius: 10px;
  background: var(--accent);
  color: var(--on-accent);
  font-family: var(--font-dp);
  font-size: .8rem; font-weight: 600;
  line-height: 1; letter-spacing: 0;
  box-shadow: none;"""),
    (".nav a[aria-current=\"page\"] { background: linear-gradient(160deg, var(--accent-dk), var(--accent)); color: #fff; box-shadow: 0 6px 16px -8px rgba(228,87,46,.9); }",
     ".nav a[aria-current=\"page\"] { background: var(--accent-soft); color: var(--accent-dk); box-shadow: none; }"),
    ("""  background: linear-gradient(to bottom, rgba(11,14,20,.96) 65%, rgba(11,14,20,0));""",
     """  background: linear-gradient(to bottom, rgba(247,244,237,.97) 65%, rgba(247,244,237,0));"""),
    (".toc a:hover { border-color: var(--accent); color: #fff; }",
     ".toc a:hover { border-color: var(--line-2); color: var(--ink); }"),
    # ---- sections / boxes / cards ----------------------------------------
    ("""  border-radius: 12px; font-family: var(--font-dp); font-size: .9rem; font-weight: 800;
  color: var(--accent-dk); background: var(--accent-soft); border: 1px solid rgba(228,87,46,.35);""",
     """  border-radius: 10px; font-family: var(--font-dp); font-size: .9rem; font-weight: 600;
  color: var(--accent-dk); background: var(--accent-soft); border: 0;"""),
    ("""  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  padding: 1.2rem 1.25rem;
  margin: 1.4rem 0;
  box-shadow: var(--shadow);
}
.box--note { border-color: rgba(228,87,46,.35); background: linear-gradient(180deg, #1B1310, #14100E); }
.box--teal { border-color: rgba(69,184,166,.28); background: linear-gradient(180deg, #0F1D1C, #0D1719); }""",
     """  background: var(--surface);
  border: 0;
  border-radius: var(--r-lg);
  padding: 1.2rem 1.25rem;
  margin: 1.4rem 0;
  box-shadow: var(--shadow);
}
.box--note { background: var(--accent-soft); box-shadow: none; }
.box--teal { background: var(--ok-soft); box-shadow: none; }"""),
    (""".cards__head { font-size: 1.05rem; color: var(--muted); font-weight: 700; margin: 1.8rem 0 0; }""",
     """.cards__head { font-size: 1.05rem; color: var(--muted); font-weight: 600; margin: 1.8rem 0 0; }"""),
    ("""  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  padding: 1.05rem 1.1rem;
  box-shadow: var(--shadow);
  transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease;
}
.card:hover { border-color: rgba(228,87,46,.55); transform: translateY(-2px); box-shadow: var(--shadow-lift); color: inherit; }""",
     """  background: var(--surface);
  border: 0;
  border-radius: var(--r-md);
  padding: 1.15rem 1.2rem;
  box-shadow: var(--shadow);
  transition: transform .16s ease, box-shadow .16s ease;
}
.card:hover { transform: translateY(-3px); box-shadow: var(--shadow-lift); color: inherit; }"""),
    (".card__kicker { font-family: var(--font-dp); font-size: .72rem; font-weight: 700; color: var(--gold); }",
     ".card__kicker { font-family: var(--font-dp); font-size: .72rem; font-weight: 600; color: var(--accent-dk); }"),
    (".card__title { font-family: var(--font-dp); font-size: 1.12rem; font-weight: 800; margin: .2rem 0 .35rem; color: #fff; }",
     ".card__title { font-family: var(--font-dp); font-size: 1.12rem; font-weight: 600; margin: .2rem 0 .35rem; color: var(--ink); }"),
    (".figure img { display: block; width: 100%; max-width: 22rem; filter: invert(1) hue-rotate(180deg) saturate(.6); opacity: .85; }",
     ".figure img { display: block; width: 100%; max-width: 22rem; }"),
    ("""  background: var(--surface); border: 1px solid var(--line);
  border-radius: var(--r-md); padding: .9rem 1rem;
}
.rules-list h3 { margin: 0 0 .25rem; font-size: 1rem; color: #fff; }""",
     """  background: var(--surface); border: 0;
  border-radius: var(--r-md); padding: 1rem 1.1rem; box-shadow: var(--shadow);
}
.rules-list h3 { margin: 0 0 .25rem; font-size: 1rem; color: var(--ink); }"""),
    ("""th { font-family: var(--font-dp); font-size: .76rem; color: var(--muted); font-weight: 700; background: var(--paper-2); }
td.ru { font-family: var(--font-ru); font-size: 1.1rem; direction: ltr; text-align: center; color: #fff; }""",
     """th { font-family: var(--font-dp); font-size: .76rem; color: var(--muted); font-weight: 600; background: var(--paper-2); }
td.ru { font-family: var(--font-ru); font-size: 1.1rem; direction: ltr; text-align: center; color: var(--ink); }"""),
    ("""  display: inline-block; font-family: var(--font-dp); font-size: .76rem; color: var(--gold);
  border: 1px solid rgba(217,164,65,.35); border-radius: 6px; padding: .02rem .4rem;""",
     """  display: inline-block; font-family: var(--font-dp); font-size: .76rem; color: var(--accent-dk);
  border: 1px solid var(--line); border-radius: 6px; padding: .02rem .4rem;"""),
    (".big-num { font-family: var(--font-dp); font-size: 1.3rem; font-weight: 800; direction: ltr; unicode-bidi: isolate; color: #fff; }",
     ".big-num { font-family: var(--font-dp); font-size: 1.3rem; font-weight: 600; direction: ltr; unicode-bidi: isolate; color: var(--ink); }"),
    # ---- phrase card ------------------------------------------------------
    ("""  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  padding: .9rem .95rem;
  box-shadow: var(--shadow);
  transition: border-color .16s ease, transform .16s ease;
}""",
     """  background: var(--surface);
  border: 0;
  border-radius: var(--r-md);
  padding: 1rem 1.05rem;
  box-shadow: var(--shadow);
  transition: box-shadow .16s ease, transform .16s ease;
}"""),
    ("""  order: 1; font-family: var(--font-ru); font-size: 1.32rem; line-height: 1.45;
  color: #fff; margin: 0; direction: ltr; text-align: start; font-weight: 600;""",
     """  order: 1; font-family: var(--font-ru); font-size: 1.32rem; line-height: 1.45;
  color: var(--ink); margin: 0; direction: ltr; text-align: start; font-weight: 600;"""),
    ("""  border-inline-start: 2px solid rgba(217,164,65,.45);""",
     """  border-inline-start: 2px solid var(--line-2);"""),
    ("""  border-radius: 50%; cursor: pointer;
  background: rgba(228,87,46,.14);
  border: 1px solid rgba(228,87,46,.45);
  color: var(--accent-dk);""",
     """  border-radius: 50%; cursor: pointer;
  background: var(--surface);
  border: 1px solid var(--line-2);
  color: var(--ink);"""),
    (".play:hover { background: var(--accent); color: #fff; border-color: var(--accent); }",
     ".play:hover { background: var(--accent); color: var(--on-accent); border-color: var(--accent); }"),
    (".play[aria-pressed=\"true\"] { background: linear-gradient(160deg, var(--accent-dk), var(--accent)); color: #fff; border-color: transparent; box-shadow: 0 8px 20px -8px rgba(228,87,46,.95); }",
     ".play[aria-pressed=\"true\"] { background: var(--accent); color: var(--on-accent); border-color: transparent; box-shadow: none; }"),
    ("""  display: inline-block; font-family: var(--font-dp); font-size: .68rem; font-weight: 700;
  border-radius: 999px; padding: .06rem .5rem; margin-inline-start: .45rem;""",
     """  display: inline-block; font-family: var(--font-dp); font-size: .68rem; font-weight: 600;
  border-radius: 999px; padding: .06rem .5rem; margin-inline-start: .45rem;"""),
    (".tag--say { background: rgba(228,87,46,.18); color: #FF8B63; border: 1px solid rgba(228,87,46,.35); }",
     ".tag--say { background: var(--accent-soft); color: var(--accent-dk); border: 0; }"),
    (".tag--hear { background: rgba(69,184,166,.16); color: #6FD3C2; border: 1px solid rgba(69,184,166,.35); }",
     ".tag--hear { background: var(--ok-soft); color: var(--ok); border: 0; }"),
    ("""  font-family: var(--font-dp); font-size: .82rem; font-weight: 700;
  border-radius: 999px; padding: .48rem .95rem; margin: 0 0 .9rem; cursor: pointer;""",
     """  font-family: var(--font-dp); font-size: .82rem; font-weight: 600;
  border-radius: 999px; padding: .48rem .95rem; margin: 0 0 .9rem; cursor: pointer;"""),
    (".play-all:hover { border-color: var(--accent); color: #fff; }",
     ".play-all:hover { border-color: var(--line-2); color: var(--ink); }"),
    (".play-all[aria-pressed=\"true\"] { background: var(--accent-btn, #C9451F); border-color: var(--accent-btn, #C9451F); color: #fff; }",
     ".play-all[aria-pressed=\"true\"] { background: var(--accent-btn); border-color: transparent; color: var(--on-accent); }"),
    # ---- letter card ------------------------------------------------------
    ("""  font-family: var(--font-ru); font-size: 1.5rem; font-weight: 700;
  direction: ltr; line-height: 1.2; min-width: 4.2rem; color: #fff;""",
     """  font-family: var(--font-ru); font-size: 1.5rem; font-weight: 600;
  direction: ltr; line-height: 1.2; min-width: 4.2rem; color: var(--ink);"""),
    (".letter__word { font-family: var(--font-ru); font-size: 1.05rem; direction: ltr; color: #fff; }",
     ".letter__word { font-family: var(--font-ru); font-size: 1.05rem; direction: ltr; color: var(--ink); }"),
    ("""  width: 210px; max-width: 52vw; opacity: .14; pointer-events: none; z-index: 0;
  color: var(--gold);""",
     """  width: 210px; max-width: 52vw; opacity: .07; pointer-events: none; z-index: 0;
  color: var(--accent);"""),
    # ---- tabbar / dock ----------------------------------------------------
    ("""  background: rgba(14,18,26,.96);
  backdrop-filter: saturate(150%) blur(14px);""",
     """  background: rgba(247,244,237,.94);
  backdrop-filter: saturate(140%) blur(14px);"""),
    (".tabbar a[aria-current=\"page\"] svg { filter: drop-shadow(0 0 8px rgba(228,87,46,.5)); }",
     ".tabbar a[aria-current=\"page\"] svg { filter: none; }"),
    ("""  background: linear-gradient(180deg, #1B2231, #141A26);
  border: 1px solid var(--line);""",
     """  background: var(--surface);
  border: 1px solid var(--line-2);"""),
    ("""  font-family: var(--font-ru); font-size: .95rem; color: #fff; direction: ltr; text-align: start;""",
     """  font-family: var(--font-ru); font-size: .95rem; color: var(--ink); direction: ltr; text-align: start;"""),
    ("""  background: rgba(228,87,46,.16); border: 1px solid rgba(228,87,46,.45); color: var(--accent-dk);""",
     """  background: var(--accent-soft); border: 0; color: var(--accent-dk);"""),
    ("""  grid-column: 1 / -1; height: 3px; border-radius: 3px; background: rgba(255,255,255,.1); overflow: hidden;
}
.dock__bar i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, var(--accent), var(--gold)); transition: width .12s linear; }""",
     """  grid-column: 1 / -1; height: 3px; border-radius: 3px; background: var(--paper-2); overflow: hidden;
}
.dock__bar i { display: block; height: 100%; width: 0; background: var(--accent); transition: width .12s linear; }"""),
    # ---- progress / drill -------------------------------------------------
    ("""  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line); border-radius: var(--r-lg);
  padding: 1rem 1.1rem; margin: 1.4rem 0;
  box-shadow: var(--shadow);
}""",
     """  background: var(--surface);
  border: 0; border-radius: var(--r-lg);
  padding: 1.1rem 1.2rem; margin: 1.4rem 0;
  box-shadow: var(--shadow);
}"""),
    (".progress-card__count { font-family: var(--font-dp); font-size: 1.05rem; font-weight: 800; color: #fff; margin: 0; }",
     ".progress-card__count { font-family: var(--font-dp); font-size: 1.05rem; font-weight: 600; color: var(--ink); margin: 0; }"),
    (""".progress-card__bar { height: 6px; border-radius: 6px; background: rgba(255,255,255,.08); overflow: hidden; }
.progress-card__bar i { display: block; height: 100%; width: 0; border-radius: 6px; background: linear-gradient(90deg, var(--accent), var(--gold)); transition: width .35s ease; }""",
     """.progress-card__bar { height: 6px; border-radius: 6px; background: var(--paper-2); overflow: hidden; }
.progress-card__bar i { display: block; height: 100%; width: 0; border-radius: 6px; background: var(--accent); transition: width .35s ease; }"""),
    ("""  font-family: var(--font-dp); font-size: .84rem; font-weight: 700;
  border-radius: 999px; padding: .55rem 1rem; margin: 1.4rem 0 1.4rem; cursor: pointer;""",
     """  font-family: var(--font-dp); font-size: .84rem; font-weight: 600;
  border-radius: 999px; padding: .55rem 1rem; margin: 1.4rem 0 1.4rem; cursor: pointer;"""),
    (".done-btn:hover { border-color: var(--ok); color: #fff; }",
     ".done-btn:hover { border-color: var(--line-2); color: var(--ink); }"),
    (".done-btn[aria-pressed=\"true\"] { background: rgba(55,178,107,.16); border-color: rgba(55,178,107,.5); color: #74E0A4; }",
     ".done-btn[aria-pressed=\"true\"] { background: var(--ok-soft); border-color: transparent; color: var(--ok); }"),
    (""".drill, .quiz {
  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line);""",
     """.drill, .quiz {
  background: var(--surface);
  border: 0;"""),
    ("""  font-family: var(--font-dp); font-size: .86rem; font-weight: 700;
  border-radius: 999px; padding: .55rem 1rem; cursor: pointer;""",
     """  font-family: var(--font-dp); font-size: .86rem; font-weight: 600;
  border-radius: 999px; padding: .55rem 1rem; cursor: pointer;"""),
    (".drill__start { background: var(--accent-btn, #C9451F); border-color: transparent; color: #fff; box-shadow: 0 10px 24px -12px rgba(228,87,46,.9); }",
     ".drill__start { background: var(--accent-btn); border-color: transparent; color: var(--on-accent); box-shadow: none; }"),
    (".drill__next { background: linear-gradient(160deg, #2A8E7E, var(--teal)); border-color: transparent; color: #04110F; }",
     ".drill__next { background: var(--ok); border-color: transparent; color: #fff; }"),
    (".drill__prompt { font-family: var(--font-dp); font-size: 1rem; line-height: 1.7; margin: 0 0 .35rem; color: #fff; }",
     ".drill__prompt { font-family: var(--font-dp); font-size: 1rem; line-height: 1.7; margin: 0 0 .35rem; color: var(--ink); }"),
    (".drill__big { font-family: var(--font-dp); font-size: 2.5rem; font-weight: 800; line-height: 1.2; margin: .1rem 0 .3rem; direction: ltr; text-align: center; color: #fff; unicode-bidi: isolate; }",
     ".drill__big { font-family: var(--font-dp); font-size: 2.5rem; font-weight: 600; line-height: 1.2; margin: .1rem 0 .3rem; direction: ltr; text-align: center; color: var(--ink); unicode-bidi: isolate; }"),
    (".opt--right { border-color: rgba(55,178,107,.6); background: var(--ok-soft); color: #7BE3AB; animation: pop .28s ease; }",
     ".opt--right { border-color: transparent; background: var(--ok-soft); color: var(--ok); animation: pop .28s ease; }"),
    (".opt--wrong { border-color: rgba(226,87,76,.6); background: var(--bad-soft); color: #FF8F84; animation: shake .3s ease; }",
     ".opt--wrong { border-color: transparent; background: var(--bad-soft); color: var(--bad); animation: shake .3s ease; }"),
    (".drill__fb .ru { font-family: var(--font-ru); font-size: 1.08rem; color: #fff; direction: ltr; unicode-bidi: isolate; }",
     ".drill__fb .ru { font-family: var(--font-ru); font-size: 1.08rem; color: var(--ink); direction: ltr; unicode-bidi: isolate; }"),
    (".drill__result { font-family: var(--font-dp); font-size: 1.5rem; font-weight: 800; line-height: 1.5; margin: .3rem 0 .2rem; color: #fff; }",
     ".drill__result { font-family: var(--font-dp); font-size: 1.5rem; font-weight: 600; line-height: 1.5; margin: .3rem 0 .2rem; color: var(--ink); }"),
    # ---- letter / wod / search -------------------------------------------
    (""".letter-card {
  background: linear-gradient(180deg, var(--surface), var(--surface-2));
  border: 1px solid var(--line); border-radius: var(--r-lg);""",
     """.letter-card {
  background: var(--surface);
  border: 0; box-shadow: var(--shadow); border-radius: var(--r-lg);"""),
    (".letter-big { font-family: var(--font-dp); font-size: 4rem; font-weight: 800; color: var(--gold); line-height: 1.1; }",
     ".letter-big { font-family: var(--font-dp); font-size: 4rem; font-weight: 600; color: var(--accent-dk); line-height: 1.1; }"),
    (".wod { background: linear-gradient(180deg, var(--surface), var(--surface-2)); border: 1px solid var(--line); border-radius: var(--r-lg); padding: 1.1rem 1.2rem; margin: 1rem 0 0; }",
     ".wod { background: var(--surface); border: 0; box-shadow: var(--shadow); border-radius: var(--r-lg); padding: 1.15rem 1.25rem; margin: 1rem 0 0; }"),
    (".wod__ru { font-family: var(--font-ru); font-size: 1.8rem; margin: 0 0 .2rem; color: #fff; }",
     ".wod__ru { font-family: var(--font-ru); font-size: 1.8rem; margin: 0 0 .2rem; color: var(--ink); }"),
    (".search { background: linear-gradient(180deg, var(--surface), var(--surface-2)); border: 1px solid var(--line); border-radius: var(--r-lg); padding: 1.1rem 1.2rem; margin: 1rem 0 0; }",
     ".search { background: var(--surface); border: 0; box-shadow: var(--shadow); border-radius: var(--r-lg); padding: 1.15rem 1.25rem; margin: 1rem 0 0; }"),
    (".lang-switch:hover { border-color: var(--gold); background: var(--gold-soft); }",
     ".lang-switch:hover { border-color: var(--line-2); background: var(--paper-2); }"),
    (".lang-switch:focus-visible { outline: 2px solid var(--gold); outline-offset: 2px; }",
     ".lang-switch:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }"),
    (".cards--links a:hover { border-color: var(--gold); color: var(--ink); background: var(--surface-2); }",
     ".cards--links a:hover { border-color: var(--line-2); color: var(--ink); background: var(--surface); }"),
]

miss = []
for old, new in PAIRS:
    n = css.count(old)
    if n != 1:
        miss.append((n, old.split('\n')[0][:70]))
        continue
    css = css.replace(old, new)

if miss:
    print('FAILED PAIRS:')
    for n, s in miss:
        print('  count=%d  %s' % (n, s))
    sys.exit(1)

# root block
start = css.index(':root {')
end = css.index('\n}\n', start) + 2
css = css[:start] + ROOT + '\n' + css[end:]

open(P, 'w', encoding='utf-8').write(css)
print('ok: %d pairs applied, %d bytes' % (len(PAIRS), len(css)))
