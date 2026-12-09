# ICWP Engine v0.7.1 — تصحيح التفرع

افتح `dist/branch-v3.html`. عند نقطة التفرع، يتبع التالي أو Space أو السهم الأيسر الخيار الأول المصرح به، دون نافذة محاضر. زر «المسار» يفتح قائمة اختيار محلية عند الحاجة؛ 1–4 تختار البديل مباشرة. عند فتح نافذة المحاضر تُحجب قائمة الاختيار المحلية؛ المعاينة التالية تبين المسار الافتراضي. الرجوع يحترم التاريخ الفعلي. لا تقدم تلقائي. راجع PATCH-v0.7.1.md.

## توثيق الإصدارات السابقة (تاريخي)
# ICWP Engine v0.6.0 — E2-D1
9 ديسمبر 2026. إصدار تجريبي مستقل عن ICWP-001.

**التجربة:** افتح `dist/attention-v3.html` في المتصفح، أو ابنها باستخدام Python 3:
```
python build.py examples/attention-v3.json dist/attention-v3.html
python build.py examples/attention-v3.json --check
```
Space / السهم الأيسر للتقدم، الأيمن للرجوع، D للمظهر، B للشاشة السوداء، P للمحاضر، M لتقليل الحركة، F لملء الشاشة. لا مكتبات خارجية للتشغيل. راجع [E2-D1.md](E2-D1.md) للوظائف الجديدة وحدودها، وCONTRACT.md وOPERATIONS.md للعقد. كل نتائج الاختبارات في ملفات `*-results.txt` تخص هذا الإصدار. للتكرار: نفذ اختبارات Python ثم اختبارات المتصفح بالتتابع؛ Playwright وChromium مطلوبان للاختبار لا للعرض.

```
for t in contract operations cognitive network attention; do python tests/test_$t.py || exit 1; done
for t in engine operations_browser cognitive_browser network_browser attention_browser; do python tests/test_$t.py || exit 1; done
```

نجحت 111 حالة اختبار Python و7567 توكيدًا في المتصفح. أعيدت مجموعتا الانحدار اللتان توقفتا سابقًا ونجحتا في الإصدار الجديد. لم تُجر اختبارات Firefox والإسقاط الميداني. سجل v0.5.0 التاريخي في E2-C.md لا يتغير بأثر رجعي.

## توثيق تاريخي للإصدارات السابقة
# ICWP Engine v0.4.0 — E2-B
9 ديسمبر 2026. إصدار تجريبي، مستقل عن ICWP-001 (لم يُرحّل بعد).

المقارنة والتصنيف والتعميم: ثلاث عمليات تصريحية جديدة ضمن Schema 3، مع الحفاظ على عمليات E2-A وتعريفات العروض القديمة. أضيفت لوحة ألوان داكنة عالية التباين، مستقلة عن شاشة التعليق السوداء، ومزامنة المعاينة مع الجمهور.

## التشغيل
افتح `dist/cognitive-v3.html` مباشرة في المتصفح. لا يتطلب التشغيل شبكة أو تثبيت مكتبات. `Space` أو السهم الأيسر للتقدم، السهم الأيمن للرجوع، `P` للمحاضر، `D` للمظهر الداكن/الفاتح، `B` لتعليق العرض، `H` لإخفاء أدوات التحكم، `M` لتقليل الحركة، `F` لملء الشاشة.

## بناء عرض
يتطلب Python 3 فقط:
```
python build.py examples/cognitive-v3.json dist/cognitive-v3.html
python build.py examples/cognitive-v3.json --check
```
راجع CONTRACT.md وOPERATIONS.md. ملف cognitive-v3.json مثال من ست لقطات و32 حالة، بأمثلة اصطناعية. تظل تعريفات العروض الستة السابقة صالحة.

## التحقق
```
python -m unittest discover -s tests -p 'test_contract.py'
python -m unittest discover -s tests -p 'test_operations.py'
python tests/test_cognitive.py
python tests/test_engine.py
python tests/test_operations_browser.py
python tests/test_cognitive_browser.py
```
اختبارات المتصفح تتطلب Playwright وChromium في `/usr/bin/chromium`، وتختبر محتوى HTML في سياق غير متصل. لا يحتاج العرض المولد إلى هذه الأدوات. نتائج التنفيذ في ملفات `*-results.txt`؛ 44+20+16 اختبارات Python و1306+549+2064 تحققات متصفح = 3999 تحققًا/اختبارًا، وليس 3999 سيناريو اختبار مستقلًا.

## الحدود
التخطيطات محدودة: بديلان، وجه أو وجهان للمقارنة؛ مجموعتان و2–4 عناصر للتصنيف؛ 2–4 أمثلة و1–3 خصائص مشتركة للتعميم. يعين المؤلف العلاقات والتصنيف والمشترك ولا يستنتجها المحرك. لا تحقق من الصدق المعرفي أو ملاءمة كل نص طويل. لا اختبار ميداني للإسقاط أو Firefox أو فتح file:// في هذا الإصدار. الوضع الداكن يغير ألوان الأدوار لا محتوى الصور. لا تغيير في ملفات الإصدارات السابقة.

## v0.5.0 — E2-C (مرشح للمراجعة)
شبكات مفاهيمية متفرعة ومتلاقية وراجعة، وإبراز/تأكيد مستقل للعناصر والعلاقات. [التوثيق وحالة الاختبارات](E2-C.md). مثال: `python build.py examples/network-v3.json dist/network-v3.html`. لا يتضمن التفرع التنفيذي التفاعلي؛ الاختبارات الشاملة لبعض الإصدارات السابقة تحتاج إلى إعادة تنفيذ.

## v0.6.0 — E2-D1
راجع E2-D1.md للعمليات المتعلقة بتوجيه الانتباه.

## v0.7.0 — E2-D2-A
التفرع التنفيذي الأمامي، والرجوع بحسب سجل المسار الفعلي، وخيارات المحاضر المستقلة. راجع [E2-D2.md](E2-D2.md). لتوليد المثال: `python build.py examples/branch-v3.json dist/branch-v3.html`. النتائج الجديدة في static-results.txt وnavigation-browser-results.txt وcompat-smoke-results.txt. لا تُعتبر النتائج التاريخية نتائج إعادة اختبار للإصدار الحالي.

## v0.8.0 — E2-D2-B
اللغة البصرية التركيبية: وحدات تأليف قابلة لإعادة الاستخدام، بارامترات نصية، أسماء محلية للقطات، قيود مسار، وإدراج الانتباه في العمليات المولدة. المثال `examples/composition-v3.json` يولد `dist/composition-v3.html`.

```bash
python build.py examples/composition-v3.json --check
python build.py examples/composition-v3.json dist/composition-v3.html
python tests/test_composition.py
```

التوثيق: `E2-D2-B.md`. الاختبارات: `static-results.txt`, `composition-results.txt`, `composition-browser-results.txt`, `compat-smoke-results.txt`, `navigation-browser-results.txt`. يتطلب اختبار المتصفح Playwright وChromium فقط في بيئة التطوير، وليس في تشغيل العرض. الإصدارات السابقة محفوظة.
