# ערכת נתונים ל-Power BI: תוצאות ההערכה של שומר

> **קראו קודם: מה הלוח הזה מציג ומה לא.**
> הקורפוס (`eval/corpus.jsonl`) **סינתטי**: את ההודעות כתב בונה הפרויקט, בהשראת דוגמאות שפורסמו, ולא נאספו הודעות אמיתיות. את כללי המנוע כתב אותו אדם, ולכן הלוח מראה **מה נבדק ומה המנוע החזיר על מה שנבדק**, ולא דיוק אמיתי. אין כאן אחוז זיהוי של הונאות בעולם, ואסור לצטט אחד מהמספרים כ"דיוק של שומר". הלוח הוא בדיקת רגרסיה מוצגת, לא מחקר.

## 1. יצירת הקבצים

```bash
python tools/powerbi/export_eval.py            # כותב ל-tools/powerbi/out/
python tools/powerbi/export_eval.py my_folder  # או לתיקייה אחרת
```

הסקריפט משתמש בספרייה הסטנדרטית של Python בלבד, מריץ את המנוע על הקורפוס ולא משנה את המנוע, הקורפוס או הבדיקות. הקבצים נכתבים בקידוד UTF-8 עם BOM כדי שהעברית תיפתח נכון. תיקיית `out/` לא נשמרת ב-git; מייצרים אותה מחדש בכל פעם.

אפשר לייצא מחדש בכל שינוי בקורפוס או במנוע, ואז ב-Power BI Desktop ללחוץ **Refresh**.

המספרים בגרסה הנוכחית (חייבים להתאים ל-`docs/EVIDENCE.md`): **67 הודעות, 45 הונאות (`scam`), 22 לגיטימיות (`legit`)**. אם הקורפוס יגדל, המספרים כאן יצטרכו עדכון.

## 2. מילון נתונים

### `messages.csv` (שורה לכל הודעה)

| עמודה | משמעות | ערכים אפשריים |
|---|---|---|
| `id` | מזהה ההודעה בקורפוס (מפתח) | `s01`, `l05`, `e03`... |
| `kind` | מה כותב הקורפוס אמר שההודעה היא | `scam`, `legit` |
| `category` | סוג ההודעה, מקובץ מתוך ה-`note` בכללים בסקריפט (ראו הערה למטה) | להונאות: `lookalike domain`, `@ trick`, `punycode`, `raw IP address`, `hidden or odd characters`, `shortener`, `no link (content only)`, `QR lure`, `official link with pressure`, `official domain, redirect or path trick`, `unknown organization`. ללגיטימיות: `legit: official address`, `legit: cannot verify`, `legit: nothing to check` |
| `text` | טקסט ההודעה (סינתטי) | טקסט חופשי, עברית או אנגלית |
| `expected` | מה הקורפוס מצפה שהמנוע יחזיר | `dont_click`, `matches_official`, `cant_verify`, `not_applicable` |
| `actual_verdict` | מה המנוע החזיר | `dont_click`, `matches_official`, `cant_verify`, `not_applicable` (ראו הערה) |
| `is_correct` | האם `actual_verdict` שווה ל-`expected` | `true`, `false` |
| `alert` | האם הסוכן שברקע היה מתריע, לפי מדיניות ה-SMS | `true`, `false` |
| `alert_chat_policy` | אותו דבר לפי מדיניות אפליקציות צ'אט (מחמירה יותר) | `true`, `false` |
| `organization_named` | האם ההודעה מזכירה גוף מהספרייה | `true`, `false` |
| `organizations` | מזהי הגופים שהוזכרו, מופרדים בנקודה-פסיק | `israel_post`, ... או ריק |
| `has_link` | האם ההודעה מכילה קישור | `true`, `false` |
| `link_type` | סוג הקישור החמור ביותר בהודעה (ראו הערה) | `official`, `lookalike`, `shortener`, `other`, `none` |
| `signals` | אותות תוכן שהופעלו, מופרדים בנקודה-פסיק | `urgency`, `threat`, `credentials`, `prize`, `payment`, `family`, `family_intro`, `staff`, `install`, `qr` או ריק |
| `reasons` | ההסברים של המנוע בעברית, מופרדים ב-`\|` | טקסט |
| `note` | הערת בונה הקורפוס על ההודעה | טקסט באנגלית |

**הערות חשובות:**

- `actual_verdict = not_applicable`: ההודעה לא כוללת קישור או גוף לבדיקה (למשל קוד חד-פעמי). המנוע מחזיר בה במקרה כזה "לא ניתן לאמת" עם `applicable=false`; כדי שלא תיספר כ"לא הצלחנו לבדוק", הסקריפט מסמן אותה `not_applicable`. זו הצגה בסקריפט הייצוא בלבד, ולא שינוי במנוע.
- `link_type`: `official` הוא קישור שהמנוע אישר כתואם לכתובת הרשמית; `lookalike` הוא קישור שהמנוע סימן "אל תלחצו"; `shortener` הוא מקצר קישורים; `other` הוא קישור שלא אושר ולא נפסל (למשל חנות אפליקציות, גוף לא מאומת, או כתובת רשמית עם הפניה). כשיש כמה קישורים נבחר החמור ביותר.
- `category` מושפעת מהערות כתובות ביד. זה קיבוץ לצורך תצוגה, ולא תוצאה של המנוע. אם מוסיפים שורות חדשות לקורפוס, כדאי לבדוק שהקטגוריה הגיונית.
- `alert` הוא מה שהסוכן היה עושה, ולא מה שהמנוע "חושב". הודעה יכולה להיות `cant_verify` ועדיין לעורר התראה, כשהיא מזכירה גוף ידוע וקישור.

### `signals.csv` (שורה לכל זוג הודעה-אות)

| עמודה | משמעות |
|---|---|
| `id` | מזהה ההודעה (מצביע ל-`messages[id]`) |
| `signal` | מזהה האות, למשל `urgency` |
| `signal_kind` | קבוצת האות בספרייה: `pressure`, `money`, `impersonation` |
| `signal_weight` | המשקל של האות בספרייה (1 עד 3) |

הודעה בלי אותות לא מופיעה בקובץ הזה. אות מופיע פעם אחת לכל הודעה.

### `summary.csv` (ספירות מוכנות)

| עמודה | משמעות |
|---|---|
| `grouping` | `kind_by_verdict`, `category_by_verdict`, או `kind_by_alert:true` / `kind_by_alert:false` |
| `kind` | `scam` / `legit` |
| `category` | הקטגוריה (ריק בקיבוץ לפי kind) |
| `actual_verdict` | הפסק (ריק בקיבוץ התראות) |
| `messages` | מספר ההודעות |

הקובץ נוח לבדיקה מהירה ולמי שרוצה גרף בלי DAX. בלוח עצמו עדיף לחשב ממודל `messages`, כך שהמספרים מתעדכנים יחד.

## 3. מודל נתונים מוצע

- טבלת עובדות: `messages` (מפתח: `id`).
- טבלה משנית: `signals` (עמודת `id` אינה ייחודית).
- קשר: `messages[id]` **אחד** ל-`signals[id]` **רבים**, כיוון הסינון מ-`messages` אל `signals`.
- `summary.csv`: טבלה עצמאית בלי קשר. אפשר לדלג עליה.

חשוב: לא לספור הודעות מתוך `signals`. הודעה עם שלושה אותות מופיעה שלוש פעמים. כדי לדעת כמה הודעות הופעל בהן אות, סופרים `DISTINCTCOUNT(signals[id])` או סופרים שורות ב-`messages` אחרי סינון.

## 4. מדדי DAX להעתקה

ב-Power BI Desktop: לחיצה ימנית על טבלת `messages`, **New measure**, והדבקה. אם העמודות `alert` ו-`is_correct` נטענו כטקסט, שנו את הסוג ל-**True/False** ב-Power Query (ראו שלב 3 בסעיף 6); בלעדיו התנאים `= TRUE()` לא יעבדו.

```dax
Total Messages = COUNTROWS(messages)

Scam Messages = CALCULATE([Total Messages], messages[kind] = "scam")

Legit Messages = CALCULATE([Total Messages], messages[kind] = "legit")

Legit Applicable =
CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] <> "not_applicable")

Scams Dont Click =
CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "dont_click")

Scams Cant Verify =
CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "cant_verify")

Scams Passed As Official =
CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "matches_official")

Legit Told Dont Click =
CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] = "dont_click")

Legit Cant Verify =
CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] = "cant_verify")

Legit Alerts =
CALCULATE([Total Messages], messages[kind] = "legit", messages[alert] = TRUE())

Scams With Alert =
CALCULATE([Total Messages], messages[kind] = "scam", messages[alert] = TRUE())

Scams Dont Click % = DIVIDE([Scams Dont Click], [Scam Messages])
Scams Cant Verify % = DIVIDE([Scams Cant Verify], [Scam Messages])
Scams Passed As Official % = DIVIDE([Scams Passed As Official], [Scam Messages])
Legit Told Dont Click % = DIVIDE([Legit Told Dont Click], [Legit Applicable])
Legit Cant Verify % = DIVIDE([Legit Cant Verify], [Legit Applicable])
Legit Alerts % = DIVIDE([Legit Alerts], [Legit Messages])
Scams With Alert % = DIVIDE([Scams With Alert], [Scam Messages])

Messages With Signal = DISTINCTCOUNT(signals[id])
```

**ערכים צפויים בגרסה הנוכחית** (לבדיקה שהמודל נטען נכון):

| מדד | ערך |
|---|---|
| Total Messages | 67 |
| Scam Messages / Legit Messages | 45 / 22 |
| Scams Dont Click | 32 (71.1%) |
| Scams Cant Verify | 13 (28.9%) |
| Scams Passed As Official | **0** |
| Legit Applicable | 12 (עוד 10 לגיטימיות ללא מה לבדוק) |
| Legit Told Dont Click | 0 |
| Legit Cant Verify | 6 מתוך 12 (50%) |
| Legit Alerts | 3 מתוך 22 |
| Scams With Alert (מדיניות SMS) | 43 מתוך 45 |

האחוזים מחושבים על הקורפוס שנכתב על ידי הכותב, ולכן **0 הונאות שעברו כרשמיות הוא בדיקת רגרסיה**: במהלך הפיתוח נמצאו בעבר הודעות כאלה, ותוקנו, ואז נוספו לקורפוס. הקורפוס מכיל גם את מה שכבר תוקן, לא רק מקרים שהמנוע לא ראה.

## 5. תכנון הדף: ארבע ויזואליזציות

**1. שורת כרטיסי KPI.** הכרטיסים: `Total Messages`, `Scams Dont Click %`, `Scams Cant Verify %`, `Scams Passed As Official` (צריך להיות 0), `Legit Cant Verify %`, `Legit Alerts`. מתחת לשורה טקסט קבוע וקריא: "קורפוס סינתטי, נכתב על ידי יוצר הפרויקט. הלוח מציג מה נבדק, לא דיוק בעולם האמיתי."

**2. עמודות מוערמות (Stacked bar) לפי קטגוריה ופסק.** ציר: `category` (רק `kind = scam`, סינון בחלונית הפילטרים). ערכים: `Total Messages`. מקרא: `actual_verdict`. התובנה: איפה המנוע חוסם ("אל תלחצו") ואיפה הוא רק אומר "לא ניתן לאמת". בקטגוריות `official link with pressure` ו-`official domain, redirect or path trick` כל ההודעות הן `cant_verify`, ולא `dont_click`. זה הכיוון הבטוח (לא "רשמי"), אבל זה לא חסימה.

**3. מטריצה של אות מול סוג.** שורות: `signals[signal]`. עמודות: `messages[kind]`. ערכים: `Messages With Signal`. התובנה: אילו אותות מופיעים רק בהונאות ואילו גם בלגיטימיות (למשל `qr` ו-`family_intro` מופיעים גם בהודעה לגיטימית אחת, ולכן לא מעוררים התראה לבדם). שימו לב: ל-14 מתוך 45 ההונאות אין שום אות תוכן (הן נתפסות לפי הקישור), ולכן המטריצה לא מראה אותן.

**4. טבלה: הודעות שלא נתפסו כ-`dont_click` וגם לגיטימיות שעוררו התראה.** שתי טבלאות קטנות, או טבלה אחת עם פילטר. הראשונה: `kind = scam` ו-`actual_verdict <> dont_click` (13 שורות). עמודות: `id`, `category`, `text`, `actual_verdict`, `alert`, `reasons`. השנייה: `kind = legit` ו-`alert = TRUE` (3 שורות: `l04`, `l09`, `l11`, כולן `cant_verify`). זה החלק החשוב לגילוי נאות: מה לא עובד טוב ומה גורם לחיכוך.

**כיוון לתובנות לכתיבה (בלי לנפח):**

- שום הונאה בקורפוס לא הוחזרה כ"רשמית", ו-32 מתוך 45 נחסמו. זה מה שהקורפוס בדק, וזה לא אחוז זיהוי.
- 13 הונאות קיבלו רק "לא ניתן לאמת". ב-`alert` לפי מדיניות SMS, 43 מתוך 45 מעוררות התראה; שתי ההונאות שלא (`s14`, `s16`) לא יעוררו התראה.
- מבין 12 הודעות לגיטימיות שיש בהן מה לבדוק, 6 קיבלו "לא ניתן לאמת" ו-3 גם עוררו התראה. אפס "אל תלחצו" שגוי. זה חיכוך אמיתי שהמוצר מקבל בכוונה, כי המנוע לא מכריז "בטוח".
- בלי ההערות האלה הלוח נראה טוב מדי. מומלץ להשאיר אותן בגלוי בדף.

## 6. בנייה צעד אחר צעד ב-Power BI Desktop

1. **ייצוא:** `python tools/powerbi/export_eval.py` ובדקו שנוצרו `messages.csv`, `signals.csv`, `summary.csv` בתיקייה `tools/powerbi/out`.
2. **טעינה:** ב-Power BI Desktop: **Home → Get data → Text/CSV**. בחרו `messages.csv`. בחלון הטעינה ודאו ש-**File Origin** הוא `65001: Unicode (UTF-8)` והעברית נראית תקין. לחצו **Transform Data**. חזרו על הפעולה עבור `signals.csv` (ואפשר גם `summary.csv`).
3. **סוגי עמודות (ב-Power Query):** ב-`messages`: `alert`, `alert_chat_policy`, `is_correct`, `organization_named`, `has_link` לסוג **True/False**; `signal_weight` ב-`signals` למספר שלם. לחצו **Close & Apply**.
4. **קשר:** בתצוגת **Model** גררו `messages[id]` אל `signals[id]`. ודאו: **One to many**, כיוון סינון **Single** מ-`messages`.
5. **מדדים:** העתיקו את מדדי ה-DAX מסעיף 4 (New measure). השוו לטבלת הערכים הצפויים.
6. **הדף:** הוסיפו ארבע ויזואליזציות מסעיף 5. אם הכותרות בעברית, בדקו יישור לימין בכותרות ובטבלה (**Format → Title / Values**). בחרו פונט שתומך בעברית. טקסט ההודעה בעברית עלול להישבר בטבלה, ולכן הגדילו את רוחב העמודה.
7. **הערת גילוי נאות:** הוסיפו תיבת טקסט בולטת בדף: "הקורפוס סינתטי ונכתב על ידי יוצר הפרויקט. הלוח מציג מה נבדק ולא דיוק אמיתי."
8. **שמירה:** **File → Save as** קובץ `.pbix`. אל תוסיפו את הקובץ ל-git בלי לבדוק שהוא קטן ושאין בו נתונים אחרים (הקורפוס סינתטי, אבל תבדקו).

### פרסום או צילום מסך

- **צילום מסך:** הדרך הפשוטה והבטוחה. אפשר גם **File → Export → Export to PDF** (התפריט עשוי להיות שונה מעט בגרסאות שונות).
- **פרסום ב-Power BI Service:** **Home → Publish**. ייתכן שיידרש חשבון עבודה או לימודים ולא חשבון אישי; אם אין לכם, הסתפקו בצילום. אל תפרסמו "לאינטרנט" לכל אחד אלא אם הבנתם מה הוגדר. הנתונים כאן סינתטיים, אבל זה נוהג טוב.
- **בתיק עבודות:** צרפו את צילום המסך יחד עם ה-README הזה או קישור אליו, כדי שהקורא יראה שהקורפוס סינתטי.

## 7. ניסוח מוצע לתיק עבודות (אפשר להעתיק)

> בניתי ל"שומר" (בודק הודעות הונאה בעברית) לוח ב-Power BI שמציג את תוצאות בדיקת הרגרסיה של המנוע על 67 הודעות סינתטיות שכתבתי. הלוח מראה איפה המנוע חוסם, איפה הוא רק אומר "לא ניתן לאמת", ואיפה הוא יוצר חיכוך בהודעות לגיטימיות. הקורפוס כתוב על ידי ולכן הלוח לא מודד דיוק בעולם האמיתי; ציינתי זאת בדף עצמו.

## 8. מה לא כלול

- אין כאן הודעות אמיתיות ואין מידע אישי. כל הטקסטים כתובים בידי בונה הפרויקט.
- אין מדד "דיוק", "recall" או "precision". עם קורפוס שנכתב על ידי מי שכתב את הכללים, מדדים כאלה יטעו.
- קובץ ה-`.pbix` אינו חלק מהמאגר.
