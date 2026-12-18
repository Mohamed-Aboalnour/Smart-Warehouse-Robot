# Smart Warehouse Robot

مشروع مادة Logic Programming باستخدام SWI-Prolog للتخطيط لحركة روبوت داخل مخزن وتسليم المنتجات إلى منطقة الشحن.

## 1. تشغيل المشروع

متطلبات التشغيل هي SWI-Prolog وPython مع PySide6 (Qt Widgets). نسخة Python وحزمة Qt مثبتتان داخل `.runtime` على جهاز المشروع.

- افتح `Start_Prolog.cmd` لتشغيل SWI-Prolog وتحميل ملفات المشروع.
- افتح `Start_Warehouse.cmd` لتشغيل واجهة PySide6.
- يمكنك أيضًا فتح `prolog/main.pl` من SWI-Prolog من خلال File ثم Consult.

للتشغيل من PowerShell داخل فولدر المشروع:

```powershell
& "C:\Program Files\swipl\bin\swipl.exe" -q -s prolog/main.pl
.\.runtime\python\tools\python.exe -B -m gui.app
```

على جهاز آخر، ثبّت Python الرسمي 64-bit (3.12 أو 3.13) وSWI-Prolog، ثم جهز بيئة Python داخل فولدر المشروع بهذه الأوامر. سيستخدمها ملف Start_Warehouse.cmd تلقائيًا.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m gui.app
```

يحتوي `.runtime` على بيئة التشغيل المحلية، ويكفي إرسال ملفات المصدر و`requirements.txt` عند مشاركة المشروع.

## 2. Architecture

| الملف | دوره |
| --- | --- |
| `prolog/world.pl` | تعريف المخزن والمنتجات والمسارات. |
| `prolog/state.pl` | تمثيل الحالة الابتدائية وشروط صحة الحالة والهدف. |
| `prolog/actions.pl` | تعريف الأفعال وشروطها ونتائجها والتحقق من الخطة. |
| `prolog/planner.pl` | البحث في فضاء الحالات باستخدام BFS. |
| `prolog/main.pl` | نقطة الدخول للاستعلامات والأمثلة. |
| `prolog/bridge.pl` | تبادل البيانات بين Prolog وواجهة Python بصيغة JSON. |
| `gui/app.py` | واجهة PySide6 والتحكم بالعرض والتشغيل المتتابع. |
| `gui/warehouse_view.py` | رسم المخزن والروبوت والمنتجات والمسارات. |
| `gui/prolog_client.py` | إرسال طلبات JSON إلى SWI-Prolog واستقبال النتائج. |
| `tests/test_warehouse.pl` | اختبارات آلية للمنطق الأساسي. |
| `tests/test_gui.py` | اختبار تكامل واجهة PySide6 مع Prolog. |

## 3. Warehouse map

```text
          Shelf A ─────── Shipping
         /                    /
      Start                  /
         \                  /
          Shelf B ───── Shelf C
```

كل مسار يسمح بالحركة في الاتجاهين. الحالة الابتدائية تضم Product A في Shelf A، وProduct B في Shelf B، وProduct C في Shelf C. ويمكن إغلاق أي مسار لاختبار البحث عن طريق بديل أو فشل الوصول.

## 4. State representation

```prolog
state(start, none, [
    product_a-shelf_a,
    product_b-shelf_b,
    product_c-shelf_c
])
```

- العنصر الأول هو مكان الروبوت.
- العنصر الثاني هو المنتج الذي يحمله. القيمة `none` تعني أن الروبوت لا يحمل شيئًا.
- العنصر الثالث قائمة تحتوي على المكان الحالي لكل منتج. ترتيبها هو ترتيب حقائق المنتجات في `world.pl`.
- قيمة `carried` تعني أن المنتج يتحرك مع الروبوت، وقيمة `shipping` تعني أن المنتج تم تسليمه.

مثلاً بعد تنفيذ `pick(product_a)` عند Shelf A تصبح الحالة:

```prolog
state(shelf_a, product_a, [
    product_a-carried,
    product_b-shelf_b,
    product_c-shelf_c
])
```

## 5. شرح الـ Predicates

### world.pl

| Predicate | الشرح |
| --- | --- |
| `place/1` | يحدد الأماكن المتاحة. |
| `product/1` | يحدد المنتجات المعروفة. |
| `storage/2` | يربط كل منتج بمكان التخزين الابتدائي. |
| `route/2` | يحدد روابط خريطة المخزن. نسجل كل رابط مرة واحدة. |
| `link/2` | يجعل الرابط صالحًا في الاتجاهين. |
| `closed_route/2` | يسجل المسارات المغلقة مؤقتًا. |
| `connected/2` | يتحقق من وجود رابط مفتوح بين مكانين. |
| `close_route/2` | يغلق مسارًا متاحًا للتجربة. |
| `reset_routes/0` | يعيد فتح المسارات المغلقة. |

### state.pl

| Predicate | الشرح |
| --- | --- |
| `initial_state/1` | يولد الحالة من مكان البداية الافتراضي. |
| `initial_state/2` | يولد الحالة من مكان روبوت تحدده في الاستعلام. |
| `valid_state/1` | يتحقق من المكان وقائمة المنتجات وتوافق حالة الحمل مع مواقعها. |
| `valid_position/1` | يتأكد أن مكان المنتج مسجل بالخريطة أو أن المنتج محمول. |
| `valid_carrying/2` | يتأكد أن الروبوت يحمل منتجًا واحدًا على الأكثر، وأن بيانات الحالة متوافقة. |
| `goal/2` | ينجح عندما يكون المنتج المحدد في منطقة الشحن. |

### actions.pl

| Predicate | الشرح |
| --- | --- |
| `move/3` | ينقل الروبوت إلى مكان مرتبط بمكانه الحالي عبر مسار مفتوح. |
| `pick/3` | يلتقط منتجًا موجودًا في نفس مكان الروبوت إذا كانت يد الروبوت فارغة والمنتج لم يُسلم. |
| `drop/3` | يسلم المنتج المحمول عند وجود الروبوت في Shipping Area. |
| `replace_location/4` | يمر على القائمة باستخدام Recursion لتحديث موقع منتج واحد. |
| `transition/3` | يستقبل الحالة والفعل ويربطهما بالقاعدة المناسبة لإرجاع الحالة الجديدة. ويمكنه توليد الأفعال الممكنة من حالة معينة. |
| `execute_plan/3` | ينفذ أفعال الخطة بالتتابع ويعيد الحالة النهائية. |
| `plan_states/3` | يعيد قائمة بالحالة الابتدائية والحالة الناتجة عن كل فعل، حتى تستخدمها الواجهة في المحاكاة. |

### planner.pl

| Predicate | الشرح |
| --- | --- |
| `plan/3` | يعيد أقصر خطة صحيحة لمنتج معين من الحالة المحددة. يفشل إذا كان الطلب غير صالح أو الهدف مستحيلًا. |
| `plan_result/3` | يعيد نتيجة أكثر تفصيلًا: `found(Plan)` أو `no_path` أو `invalid_state` أو `invalid_product`. |
| `bfs/4` | يبحث باستخدام طابور حالات وقائمة للحالات التي اكتشفها. |

### main.pl

| Predicate | الشرح |
| --- | --- |
| `deliver/2` | استعلام مختصر يستدعي الحالة الابتدائية ويطلب خطة توصيل المنتج. |
| `show_plan/2` | يطبع الأفعال بالترتيب ويعيد تنفيذها للتحقق من الحالة النهائية. |
| `print_steps/2` | يطبع أرقام الأفعال بالتتابع. |
| `demo/0` | يشغل ثلاثة أمثلة للمنتجات من حالة البداية. |

### bridge.pl

| Predicate | الشرح |
| --- | --- |
| `serve/0` | يقرأ طلب JSON من Python ويطبع استجابة JSON. |
| `dispatch/2` | يحدد نوع الطلب: تحميل الخريطة أو إعادة الحالة الابتدائية أو التخطيط. |
| `close_json_route/1` | يحول مسارًا مغلقًا من قائمة JSON إلى استدعاء `close_route/2`. |
| `state_dict/2` | يحول حالة Prolog إلى بيانات يمكن لـ Python عرضها. |
| `dict_state/2` | يحول حالة JSON إلى صيغة Prolog. |
| `result_dict/3` | يحول نتيجة التخطيط والحالات الناتجة إلى الاستجابة. |
| `step_dict/3` | يحول الفعل والحالة الناتجة عنه إلى خطوة في الواجهة. |

الرقم بعد علامة `/` في اسم الـ Predicate هو الـ Arity، أي عدد الـ Arguments.

## 6. طريقة عمل BFS

1. نضع الحالة الابتدائية في طابور البحث ومعها خطة فارغة.
2. نأخذ أول حالة من الطابور ونسأل `goal/2` هل تحقق الهدف.
3. إذا تحقق، نعيد الخطة بالترتيب عن طريق `reverse/2`.
4. إذا لم يتحقق، نستخدم `findall/3` و`transition/3` لتوليد جميع الحالات التالية الممكنة.
5. نستخدم `Visited` لمنع إدخال حالة سبق اكتشافها، ثم نضيف الحالات الجديدة في نهاية الطابور.
6. نستدعي `bfs/4` مرة أخرى. إذا فرغ الطابور قبل إيجاد الهدف، تكون النتيجة `no_path`.

تضمن BFS أول خطة بأقل عدد من الأفعال لأن جميع الأفعال هنا لها التكلفة نفسها. يعتمد البحث على Unification لتحديد ما إذا كانت شروط القاعدة منطبقة، وBacktracking لتجربة البدائل، وRecursion لتكرار البحث.

## 7. Queries للمناقشة

### ثلاثة استعلامات صحيحة من الحالة الابتدائية

```prolog
?- deliver(product_a, Plan).
Plan = [move(shelf_a), pick(product_a), move(shipping), drop(product_a)].

?- deliver(product_b, Plan).
Plan = [move(shelf_b), pick(product_b), move(shelf_c), move(shipping), drop(product_b)].

?- deliver(product_c, Plan).
Plan = [move(shelf_b), move(shelf_c), pick(product_c), move(shipping), drop(product_c)].
```

### تغيير مكان بداية الروبوت والتحقق من الوصول

```prolog
?- initial_state(shelf_b, S),
   plan(S, product_b, P),
   execute_plan(S, P, F),
   goal(F, product_b).
```

### Sequential Delivery

النظام يدعم توصيل المنتجات بالتتابع. بعد توصيل Product A، نستخدم الحالة النهائية نفسها كبداية لمهمة Product B، بما فيها موقع الروبوت والمنتجات التي تم تسليمها.

```prolog
?- initial_state(S0),
   plan(S0, product_a, P1),
   execute_plan(S0, P1, S1),
   plan(S1, product_b, P2),
   execute_plan(S1, P2, S2),
   goal(S2, product_a),
   goal(S2, product_b).
```

كل استدعاء لـ `plan/3` يحدد منتجًا واحدًا. يحتفظ النظام بنتائج المهمة السابقة في الـ State الذي يبدأ منه الطلب الجديد.

### هدف تم تحقيقه بالفعل

```prolog
?- S = state(start, none, [product_a-shipping, product_b-shelf_b, product_c-shelf_c]),
   plan(S, product_a, P).
```

النتيجة `P = []`.

### طريق مغلق وطريق بديل

```prolog
?- reset_routes, close_route(shelf_a, shipping),
   initial_state(S), plan(S, product_a, P).
?- reset_routes.
```

### هدف مستحيل

```prolog
?- reset_routes,
   close_route(shelf_a, shipping),
   close_route(shelf_c, shipping),
   initial_state(S),
   plan_result(S, product_a, Result).
Result = no_path.

?- reset_routes.
```

### تشغيل الأمثلة والاختبارات

من داخل SWI-Prolog:

```prolog
?- demo.
?- ['tests/test_warehouse.pl'], run_tests.
```

ومن PowerShell:

```powershell
& "C:\Program Files\swipl\bin\swipl.exe" -q -s tests/test_warehouse.pl -g run_tests -t halt
.\.runtime\python\tools\python.exe -B -m unittest discover -s tests -p test_gui.py -v
```

## 8. شرح الواجهة

- اختر المنتج المطلوب، ثم اضغط Compute plan.
- يمكنك الضغط على Next step لتجربة فعل واحد أو Play لتشغيل الخطة بالكامل، واختيار سرعة المحاكاة.
- تعرض الواجهة موقع الروبوت والمنتج المحمول ومواقع المنتجات وعدد المنتجات المسلمة.
- يظهر تسلسل الأفعال الفعلي بصيغة Prolog، وتظهر الحالة الحالية أسفل الخريطة.
- بعد توصيل منتج، يمكنك طلب منتج آخر من نفس الحالة الحالية.
- عند تحديد Route closures أثناء وجود طلب تخطيط، يعاد التخطيط من الحالة الحالية مع الطرق المغلقة.
- يمكنك استخدام + و− لتكبير الخريطة أو تصغيرها، وFit لعرض الخريطة بالكامل.
- اختر مكان البداية واضغط Reset لإرجاع المنتجات إلى أماكنها وفتح الطرق.

تستخدم Python مكتبة PySide6 للعرض وsubprocess لاستدعاء SWI-Prolog. تتولى قواعد Prolog حساب الخطة والتحقق من شروط الأفعال وإرجاع الحالات الجديدة. تستخدم Python هذه الحالات لرسم الحركة وإظهار النتائج.
