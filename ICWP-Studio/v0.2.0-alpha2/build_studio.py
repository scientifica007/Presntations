#!/usr/bin/env python3
"""Bundle the editor and the frozen engine into one offline HTML file."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
style=(ROOT/'style.css').read_text(); runtime=(ROOT/'runtime.js').read_text()
# Mirrors the frozen v0.8.0 build.py HTML shell, not a new player.
template=f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__DECK_TITLE__</title><style id="engine-style">{style}</style></head><body><main class="stage" aria-label="شاشة الجمهور"><div class="canvas"></div></main><footer class="toolbar"><button data-action="prev">السابق</button><span class="status"></span><button data-action="next">التالي</button><button data-action="routes" hidden aria-expanded="false" aria-controls="local-routes">المسار</button><button data-action="presenter">المحاضر</button><button data-action="full">ملء الشاشة</button><button data-action="black">سوداء</button></footer><section id="local-routes" class="local-routes" aria-label="اختيار مسار الشرح" hidden></section><script type="application/json" id="deck-data">__DECK_DATA__</script><script>{runtime}</script></body></html>'''
assets=json.dumps({'template':template,'demo':json.loads((ROOT/'demo.json').read_text())},ensure_ascii=False).replace('<','\\u003c')
html=(ROOT/'studio-template.html').read_text().replace('__ASSETS__',assets).replace('__GEOMETRY_JS__',(ROOT/'geometry.js').read_text()).replace('__STUDIO_JS__',(ROOT/'studio.js').read_text())
(ROOT/'ICWP-Studio-v0.2.0-alpha2.html').write_text(html,encoding='utf-8')
