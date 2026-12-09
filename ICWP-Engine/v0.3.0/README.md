# ICWP Engine v0.3.0 — E2-A

الاستمرارية بين اللقطات، والتفكيك والتركيب. نسخة مستقلة؛ لا تعدل ICWP-001 أو الإصدارات السابقة. يدعم المترجم عقود 1 و2 و3. يضيف العقد 3 عمليات توليد تصريحية، بينما تُستخدم صيغة اللقطات والخطوات السابقة بعد التوسيع.

- `operations.py`: توسعة العمليات والتحقق من الروابط بين اللقطات.
- `OPERATIONS.md`: تعريف العمليات وحدودها.
- `CONTRACT.md`: مرجع العقد 2، لا يصف وحده العقد 3.
- `RULE-COVERAGE.md`: تغطية E1؛ تضاف إليها ملاحظات VD-08 وVD-09 في OPERATIONS.md.
- `examples/operations-v3.json`: مثال مقترح من أربع لقطات و13 حالة.
- `dist/operations-v3.html`: التطبيق المستقل الناتج، مع التطبيقات الخمسة السابقة المبنية بالمحرك الجديد داخل الأرشيف.

## التشغيل والبناء

افتح ملف HTML في المتصفح. Space أو ← للتقدم، → للرجوع، P للمحاضر، M لتقليل الحركة، H لإخفاء الأدوات، B للشاشة السوداء. لا انتقال تلقائي. البناء Python 3.10+؛ اختبارات المتصفح تتطلب Playwright وChromium في `/usr/bin/chromium`.

```sh
python3 build.py examples/operations-v3.json --check
python3 build.py examples/operations-v3.json dist/operations-v3.html
python3 tests/test_contract.py
python3 tests/test_engine.py
python3 tests/test_operations.py
python3 tests/test_operations_browser.py
```

## نتائج الجولة
44 اختبار عقد سابق، 1306 تحقق متصفح سابق، 20 اختبار عمليات، 549 تحقق متصفح للعمليات الجديدة. المجموع 1919 تحققًا/اختبارًا ناجحًا؛ ليست 1919 حالة اختبار مستقلة. لا ادعاء للتحقق الميداني أو تكافؤ كل العروض الممكنة أو صحة المحتوى علميًا. الاختبار بمحتوى HTML في Chromium دون اتصال، وليس فتح file:// أو اختبار Firefox. E2-A منجز للمراجعة؛ E2 العام مفتوح.
