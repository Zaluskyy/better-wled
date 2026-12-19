#!/usr/bin/env python3
"""Robi z prostego widoku lampki (wled00/lampka_ui.h) podgląd na stronę instalatora.

Wynik: installer/podglad.html + installer/iro.js. Strona jest ta sama co w lampce,
ale zamiast lampki odpowiada jej atrapa w JS. Uruchamiane przez installer/build.sh.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MOCK = """<script>
// Atrapa lampki: podgląd niczym nie steruje i niczego nie wysyła.
(function(){
 var st={on:true,bri:160,seg:[{sel:true,fx:0,sx:128,col:[[255,147,41]]}]};
 window.fetch=function(u){
  if(u==='/json')return Promise.resolve(new Response(JSON.stringify({state:st,info:{name:'Lampka'}})));
  if(u==='/json/state')return Promise.resolve(new Response('{}'));
  return Promise.reject(new Error('podglad'))};
 window.WebSocket=function(){var s=this;s.readyState=1;s.bufferedAmount=0;s.send=function(){};
  setTimeout(function(){if(s.onopen)s.onopen()},0)};
})();
</script>
<style>#full{display:none}</style>
"""


def main():
    src = (ROOT / "wled00/lampka_ui.h").read_text(encoding="utf-8")
    m = re.search(r'R"HTML\((.*?)\)HTML"', src, re.S)
    if not m:
        raise SystemExit("Nie znaleziono LAMPKA_UI_HTML w wled00/lampka_ui.h")
    # bez przekierowania na pełny interfejs, którego na stronie nie ma
    html, n = re.subn(r"<script>try\{if\(localStorage.*?</script>\n?", lambda _: MOCK, m[1], count=1, flags=re.S)
    if n != 1:
        raise SystemExit("Nie znaleziono skryptu przekierowania w prostym widoku")
    (ROOT / "installer/podglad.html").write_text(html, encoding="utf-8")
    shutil.copyfile(ROOT / "wled00/data/iro.js", ROOT / "installer/iro.js")
    print("Gotowe: installer/podglad.html")


if __name__ == "__main__":
    main()
