# ערכת נתונים ל-Power BI: תוצאות ההערכה של שומר

> **קראו קודם: מה הלוח הזה מציג ומה לא.**
>
> - הקורפוס (`eval/corpus.jsonl`) **סינתטי**, ו**גם הכללים של המנוע נכתבו על ידי אותו אדם** שכתב את ההודעות. אין כאן הודעות אמיתיות.
> - חלק מההודעות (11 מתוך 67, עמודה `origin = reviewer`) נוספו אחרי שמבקר מצא אותן, והמנוע תוקן עד שעברו. לכן **"0 הונאות שעברו כרשמיות" הוא תוצאה של כוונון** ולא ממצא עצמאי.
> - `expected` נקבע אחרי שהמנוע הורץ, ומשקף את התוצאה המקובלת (כולל פערים מוכרים, כמו 13 הונאות שמסומנות `cant_verify`). לכן `is_correct` הוא `true` בכל 67 השורות **מעצם הבנייה**. אל תציגו אותו כמדד הצלחה.
> - כשלים מוכרים לא נמצאים בקורפוס ולכן לא בלוח: ב-`docs/PRD.md` (סעיף Current status) מתועד שהודעות לגיטימיות מסוימות עדיין מקבלות "אל תלחצו" (כרטיסי מכבי תל אביב, taxes.com, בקשת כסף מאדם אמיתי). **"0 מתוך 12" בלגיטימיות הוא מה שהקורפוס מכיל, לא מצב העולם.**
> - לכן הלוח מראה **מה נבדק ומה המנוע החזיר**, ולא דיוק. אל תכתבו "דיוק", "אחוז זיהוי" או "recall" לידו. ב-`docs/PRD.md` מצוין ש-0 מתוך 45 עדיין עקבי עם שיעור החמצה אמיתי של כ-7%, ושאין בקורפוס די הודעות לגיטימיות כדי להעריך שיעור התראות שווא.

מדריך הבנייה צעד אחר צעד, כולל פריסה מדויקת וערכת עיצוב לייבוא (`shomer-theme.json`), נמצא ב-[`BUILD.md`](BUILD.md).

## 1. יצירת הקבצים

```bash
python tools/powerbi/export_eval.py            # כותב ל-tools/powerbi/out/
python tools/powerbi/export_eval.py my_folder  # או לתיקייה אחרת
```

הסקריפט משתמש בספרייה הסטנדרטית של Python בלבד, מריץ את המנוע על הקורפוס ולא משנה את המנוע, הקורפוס או הבדיקות. הקבצים נכתבים בקידוד UTF-8 עם BOM כדי שהעברית תיפתח נכון. התיקייה `out/` לא נשמרת ב-git.

הסקריפט בודק את עצמו (מזהים כפולים, שורות אותות שלא מסתכמות, שורה בלי קטגוריה) ומדפיס אזהרה לכל הודעה חדשה בקורפוס שלא תאמה אף כלל קטגוריה (`category_source = fallback`). אם הקורפוס יגדל, **המספרים במסמך הזה צריכים עדכון**; הרצת הסקריפט והשוואה לטבלה בסעיף 4 היא הבדיקה.

המספרים בגרסה הנוכחית (תואמים ל-`docs/EVIDENCE.md`): **67 הודעות, 45 הונאות (`scam`), 22 לגיטימיות (`legit`)**.

## 2. מילון נתונים

### `messages.csv` (שורה לכל הודעה)

| עמודה | משמעות | ערכים אפשריים |
|---|---|---|
| `id` | מזהה ההודעה (מפתח, טקסט) | `s01`, `l05`, `e03`... |
| `kind` | מה הקורפוס אומר שההודעה היא | `scam`, `legit` |
| `origin` | מי הכניס את ההודעה: הכותב, או מבקר שמצא אותה אחרי שהמנוע כבר נכתב (לפי הערת הקורפוס ו-PRD) | `author`, `reviewer` |
| `category` | סוג ההודעה, מקובץ מתוך `note` בכללים בסקריפט. **קיבוץ לתצוגה של הכותב, לא תוצאה של המנוע** | להונאות: `lookalike domain`, `@ trick`, `punycode`, `raw IP address`, `hidden or odd characters`, `shortener`, `no link (content only)`, `QR lure`, `official link with pressure`, `official domain, redirect or path trick`, `unknown or unrelated organization`. ללגיטימיות: `legit: official address`, `legit: cannot verify`, `legit: nothing to check` (נגזרות מהפסק, לכן אל תציגו אותן בגרף) |
| `category_source` | איך נקבעה הקטגוריה | `rule` (כלל על ההערה), `fallback` (ניחוש מתוצאת המנוע, יש לבדוק) |
| `category_he` | שם הקטגוריה בעברית | טקסט |
| `category_group_he` | קיבוץ ל-6 קבוצות בעברית (כדי שלא יהיו עמודות של הודעה אחת) | `דומיין מתחזה`, `כתובת מוסווית`, `מקצר קישורים`, `בלי קישור, נתפס לפי תוכן`, `קישור רשמי עם לחץ או הפניה`, `גוף לא מוכר או דומיין של גוף אחר`, `לגיטימית` |
| `text` | טקסט ההודעה (סינתטי) | טקסט חופשי |
| `expected` | התוצאה שהקורפוס רושם (ראו האזהרה למעלה) | `dont_click`, `matches_official`, `cant_verify`, `not_applicable` |
| `actual_verdict` | מה המנוע החזיר | אותם ארבעה ערכים (ראו הערה) |
| `verdict_he` | הפסק בעברית | `אל תלחצו`, `לא ניתן לאמת`, `תואם לאתר הרשמי`, `אין מה לבדוק` |
| `verdict_order` | מספר למיון הפסקים | 1 עד 4 |
| `is_correct` | `actual_verdict` שווה ל-`expected`. **תמיד `true` בבנייה** | `true`, `false` |
| `alert` | האם הסוכן שברקע היה מתריע, לפי מדיניות ה-SMS | `true`, `false` |
| `alert_he` | אותו דבר בעברית | `מתריע`, `שקט` |
| `alert_chat_policy` | התראה לפי מדיניות אפליקציות צ'אט (מחמירה יותר) | `true`, `false` |
| `organization_named` | האם ההודעה מזכירה גוף מהספרייה | `true`, `false` |
| `organizations` | מזהי הגופים, מופרדים בנקודה-פסיק | `israel_post`... או ריק |
| `has_link` | האם יש קישור | `true`, `false` |
| `link_type` | סוג הקישור החמור ביותר בהודעה | `official`, `lookalike`, `shortener`, `other`, `none` |
| `evidence_basis` | על מה ההכרעה יכלה להישען: קישור, אותות תוכן, שניהם או אף אחד | `link_and_signals`, `link_only`, `signals_only`, `neither` |
| `evidence_basis_he` | אותו דבר בעברית | `קישור ותוכן`, `קישור בלבד`, `תוכן בלבד`, `אף אחד` |
| `signals` | אותות תוכן שהופעלו, מופרדים בנקודה-פסיק | `urgency`, `threat`, `credentials`, `prize`, `payment`, `family`, `family_intro`, `staff`, `qr` (גם `install` מוגדר בספרייה, אבל לא מופיע באף הודעה בקורפוס) |
| `reasons` | ההסברים של המנוע בעברית, מופרדים ב-`\|` | טקסט |
| `note` | הערת בונה הקורפוס | טקסט באנגלית |

**הערות חשובות:**

- `actual_verdict = not_applicable`: אין בהודעה קישור או גוף לבדיקה (למשל קוד חד-פעמי). המנוע מחזיר בה "לא ניתן לאמת" עם `applicable=false`; כדי שלא תיספר כ"לא הצלחנו לבדוק", הסקריפט מסמן אותה `not_applicable`. זו הצגה בסקריפט הייצוא בלבד, לא שינוי במנוע.
- `link_type`: `official` = המנוע אישר שהכתובת תואמת לרשמית; `lookalike` = המנוע סימן "אל תלחצו"; `shortener` = מקצר קישורים; `other` = לא אושר ולא נפסל (חנות אפליקציות, גוף לא מאומת, או כתובת רשמית עם הפניה). כשיש כמה קישורים נבחר החמור ביותר.
- `alert` הוא מה שהסוכן היה עושה, לא מה שהמנוע "חושב". הודעה `cant_verify` יכולה לעורר התראה, כשהיא מזכירה גוף ידוע וקישור.

### `signals.csv` (שורה לכל זוג הודעה-אות)

| עמודה | משמעות |
|---|---|
| `id` | מזהה ההודעה (מצביע ל-`messages[id]`) |
| `signal` | מזהה האות, למשל `urgency` |
| `signal_he` | שם האות בעברית (`דחיפות`, `איום`, `פרטי כניסה`, `פרס`, `תשלום`, `בקשת כסף ממשפחה`, `היכרות משפחתית`, `נציג רשמי`, `קוד QR`) |
| `signal_kind` | קבוצת האות בספרייה: `pressure`, `money`, `impersonation` |
| `signal_weight` | המשקל של האות בספרייה (1 עד 3) |

הודעה בלי אותות לא מופיעה בקובץ. אות מופיע פעם אחת לכל הודעה (הסקריפט מבטיח זאת).

### `summary.csv` (ספירות מוכנות)

עמודות: `grouping` (`kind_by_verdict`, `category_by_verdict`, `kind_by_alert:true`, `kind_by_alert:false`), `kind`, `category`, `actual_verdict`, `messages`. נוח לבדיקה מהירה. בלוח עדיף לחשב מ-`messages`, כדי שהכול יתעדכן יחד. אפשר לדלג עליו.

## 3. מודל נתונים מוצע

- טבלת עובדות: `messages` (מפתח: `id`).
- טבלה משנית: `signals` (עמודת `id` אינה ייחודית).
- קשר: `messages[id]` **אחד** ל-`signals[id]` **רבים**, כיוון סינון יחיד מ-`messages` אל `signals`.
- `summary.csv`: טבלה עצמאית בלי קשר.

אל תספרו הודעות מתוך `signals`. הודעה עם שלושה אותות מופיעה שלוש פעמים. כדי לדעת בכמה הודעות הופיע אות, השתמשו ב-`DISTINCTCOUNT(signals[id])`.

## 4. מדדי DAX להעתקה

ב-Power BI Desktop: **New measure** (לא New column) על טבלת `messages`, והדבקה. עמודות `alert`, `alert_chat_policy`, `is_correct` צריכות להיות מסוג **True/False** (שלב 3 ב-`BUILD.md`). `COALESCE` מבטיח שכרטיס יציג `0` ולא ריק.

```dax
Total Messages = COUNTROWS(messages)

Scam Messages = COALESCE(CALCULATE([Total Messages], messages[kind] = "scam"), 0)

Legit Messages = COALESCE(CALCULATE([Total Messages], messages[kind] = "legit"), 0)

Legit Applicable =
COALESCE(CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] <> "not_applicable"), 0)

Scams Dont Click =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "dont_click"), 0)

Scams Cant Verify =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "cant_verify"), 0)

Scams Passed As Official =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "matches_official"), 0)

Scams Without Alert =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[alert] = FALSE()), 0)

Legit Told Dont Click =
COALESCE(CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] = "dont_click"), 0)

Legit Cant Verify =
COALESCE(CALCULATE([Total Messages], messages[kind] = "legit", messages[actual_verdict] = "cant_verify"), 0)

Legit With Alert =
COALESCE(CALCULATE([Total Messages], messages[kind] = "legit", messages[alert] = TRUE()), 0)

Scams Dont Click Share = DIVIDE([Scams Dont Click], [Scam Messages])
Legit Cant Verify Share = DIVIDE([Legit Cant Verify], [Legit Applicable])
Legit With Alert Share = DIVIDE([Legit With Alert], [Legit Applicable])

Messages With Signal = DISTINCTCOUNT(signals[id])
```

המכנה של מדדי הלגיטימיות הוא **`Legit Applicable` (12)**, כלומר הלגיטימיות שיש בהן קישור או גוף. 10 לגיטימיות אינן ניתנות לבדיקה ואינן יכולות לקבל "אל תלחצו", ולכן אין טעם למנות אותן במכנה. הציגו תמיד **"x מתוך y"** ולא רק אחוז. ב-PRD כתוב "3 מתוך 22" עבור אותו מספר התראות, עם מכנה רחב יותר.

**ערכים צפויים בגרסה הנוכחית** (לבדיקה שהמודל נטען נכון):

| מדד | ערך |
|---|---|
| Total Messages | 67 |
| Scam Messages / Legit Messages | 45 / 22 |
| Scams Dont Click | 32 מתוך 45 |
| Scams Cant Verify | 13 מתוך 45 |
| Scams Passed As Official | 0 (ראו האזהרה: כוונון) |
| Scams Without Alert | 2 (`s14`, `s16`) |
| Legit Applicable | 12 |
| Legit Told Dont Click | 0 מתוך 12 (הכשלים המוכרים אינם בקורפוס) |
| Legit Cant Verify | 6 מתוך 12 |
| Legit With Alert | 3 מתוך 12 (`l04`, `l09`, `l11`, כולן `cant_verify`) |

## 5. תכנון הדף: ארבע ויזואליזציות

**עיקרון:** כל ויזואל נפתח בכותרת שהיא משפט תובנה, ולא בשם נתונים. החולשות באות לפני ההצלחות. תיבת גילוי נאות אחת קבועה בתחתית הדף (חובה): "הקורפוס סינתטי, והכללים והקורפוס נכתבו על ידי אותו אדם. הלוח מראה מה נבדק, לא דיוק בעולם האמיתי."

**1. שורת 4 כרטיסים** (הציגו "x מתוך y", לא אחוזים עשרוניים), לפי הסדר הזה:
- `Scams Without Alert`: "2 מתוך 45 הונאות לא יעוררו התראה ב-SMS".
- `Scams Cant Verify`: "13 מתוך 45 הונאות קיבלו רק 'לא ניתן לאמת'".
- `Scams Dont Click`: "32 מתוך 45 נחסמו".
- `Scams Passed As Official`: "0 מתוך 45, בקורפוס שכוונן לכך" (לא להציג כהישג בלי ההערה).

**2. הונאות מול לגיטימיות לפי פסק.** עמודות מוערמות אופקיות, ציר `kind` (שתי שורות), מקרא `verdict_he`, ערך `Total Messages` כמספר מוחלט בתוך כל קטע (לא 100%). כותרת: "חצי מההודעות הלגיטימיות שניתן לבדוק קיבלו 'לא ניתן לאמת'". הוסיפו מתחת: "6 מתוך 12; 3 מתוך 12 גם עוררו התראה; 10 הודעות לגיטימיות לא ניתנות לבדיקה".

**3. הונאות לפי קבוצה.** עמודות מוערמות אופקיות, ציר `category_group_he` (הונאות בלבד, סינון ברמת הוויזואל), מקרא `verdict_he`, מספרים מוחלטים. כותרת: "רוב ההונאות שקיבלו רק 'לא ניתן לאמת' הן עם קישור רשמי". הערה מתחת: "בכל קבוצה בין 2 ל-11 הודעות; אל תפרשו אחוזים לפי קבוצה". הקבוצה "קישור רשמי עם לחץ או הפניה" (10 הודעות) כולה `cant_verify`, וזה הסבר רוב ה-13.

**4. טבלה: 13 ההונאות שלא נחסמו.** סינון: `kind = scam` ו-`actual_verdict <> dont_click`. עמודות: `id`, `category_he`, `verdict_he`, `alert_he`, `reasons` (12pt, Word wrap). כותרת: "13 הונאות שלא נחסמו, ומה המנוע אמר עליהן".

**תוספות אופציונליות:**
- **"על מה ההכרעה נשענה":** עמודות לפי `evidence_basis_he` ו-`verdict_he`, הונאות בלבד. ב-14 מתוך 45 ההונאות אין אות תוכן והכרעת המנוע נשענת על הקישור בלבד (8 נחסמו, 6 `cant_verify`). זו חלופה טובה למטריצת אותות.
- **אותות:** גרף עמודות מקובץ (`signal_he` מול `kind`). אין בלגיטימיות הודעות עם `urgency`, `payment` או `threat`, ולכן הגרף **לא מראה** כמה האותות מבדילים בעולם האמיתי, רק מה יש בקורפוס. `qr` ו-`family_intro` מופיעים בכל אחד בהודעה לגיטימית אחת, וההודעות שקטות.
- **מדיניות:** slicer על `alert` מול `alert_chat_policy`. אותו מנוע, שני סיפי רגישות: 43 מתוך 45 הונאות מתריעות במדיניות SMS ו-22 מתוך 45 במדיניות הצ'אט.

**מה לא לבנות:** גרף לפי `category` ללגיטימיות (נגזרת מהפסק, לכן מעגלית), כרטיס `is_correct`, וכל כרטיס שנקרא "דיוק".

## 6. ניסוח מוצע לתיק עבודות

**לפני שיש לוח וצילום**, אל תכתבו "בניתי לוח". אפשר:

> הכנתי לפרויקט שומר (בודק הודעות הונאה בעברית) ערכת נתונים ל-Power BI מתוצאות בדיקות המנוע על 67 הודעות סינתטיות, כולל מילון נתונים ומדדים. הקורפוס והכללים נכתבו על ידי, ולכן היא מראה מה נבדק ולא דיוק אמיתי.

**אחרי שיש לוח וצילום בריפו:**

> בניתי ב-Power BI לוח לפרויקט שומר על 67 הודעות סינתטיות שכתבתי יחד עם הכללים. הוא מראה ש-13 מתוך 45 הונאות לא נחסמו (רובן עם קישור רשמי ולחץ), ש-2 מהן לא יעוררו התראה, ושחצי מההודעות הלגיטימיות שניתן לבדוק קיבלו "לא ניתן לאמת". הלוח לא מודד דיוק אמיתי; הצעד הבא הוא איסוף הודעות אמיתיות בהסכמה.

אל תוסיפו משפט על "החלטה שהלוח שינה" אלא אם באמת שיניתם משהו בגללו, וציינו אותו עם קישור ל-commit.

## 7. מה לא כלול

- אין כאן הודעות אמיתיות ואין מידע אישי. כל הטקסטים כתובים בידי הכותב.
- אין מדד "דיוק", "recall" או "precision".
- קובץ ה-`.pbix` ותמונת הלוח אינם חלק מהמאגר עדיין.
