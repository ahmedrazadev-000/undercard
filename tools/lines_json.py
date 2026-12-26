"""Writes the words of every spoken line for the subtitles and the result screen. usage: python tools/lines_json.py"""
import json, os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from cast import CAST
FIX = {"Suh yun Hahn!": "Seo-yeon Han!", "Camille Nwahray!": "Camille Noiret!", "Thiago Brandow!": "Thiago Brandão!", "Lin Joe!": "Lin Zhou!", "Nadia El Sayed!": "Nadia El-Sayed!", "Burn!  Burn!": "Burn!"}
t = lambda l: FIX.get(l if isinstance(l, str) else l[0], l if isinstance(l, str) else l[0]); json.dump({k: {e: [t(l) for l in L] for e, L in c["lines"].items()} for k, c in CAST.items() if k != "announcer"}, open(f"{H}/../src/characters/lines.json", "w"), ensure_ascii=False, indent=1)
