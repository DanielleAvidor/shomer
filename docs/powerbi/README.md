# ערכת נתונים ל-Power BI: תוצאות ההערכה של שומר

> **קראו קודם: מה הלוח הזה מציג ומה לא.**
>
> - הקורפוס (`eval/corpus.jsonl`) **סינתטי**, ו**גם הכללים של המנוע נכתבו על ידי אותו אדם** שכתב את ההודעות. אין כאן הודעות אמיתיות.
> - 56 מההודעות כתב מי שכתב את הכללים. 14 (עמודה `origin = reviewer`) נוספו אחרי שבודקים מצאו בהן טעויות, והמנוע תוקן עד שעבר אותן. ארבע מהן (`s103`–`s106`) הן מהביקורת של 15.12.2026 ש-`docs/EVIDENCE.md` מזכיר; השאר מסבבי בדיקה קודמים. לכן **"0 הונאות שעברו כרשמיות" הוא תוצאה של כוונון** ולא ממצא עצמאי.
> - `expected` נקבע אחרי שהמנוע הורץ, ומשקף את התוצאה המקובלת (כולל 9 הונאות שמסומנות `cant_verify`). לכן `is_correct` הוא `true` בכל 70 השורות **מעצם הבנייה**. אל תציגו אותו כמדד הצלחה.
> - שלוש האזהרות השגויות המוכרות (כרטיסי מכבי תל אביב, taxes.com, בקשת כסף מחבר) תוקנו ב-19.12.2026 ונוספו לקורפוס (`l33`–`l35`). **"0 מתוך 14" בלגיטימיות הוא עדיין מה שהקורפוס מכיל, לא מצב העולם**: 14 הודעות לא מספיקות כדי להעריך שיעור אזהרות שגויות.
> - לכן הלוח מראה **מה נבדק ומה המנוע החזיר**, ולא דיוק. אל תכתבו "דיוק", "אחוז זיהוי" או "recall" לידו. ב-`docs/PRD.md` מצוין ש-0 מתוך 45 עדיין עקבי עם שיעור החמצה אמיתי של כ-7%, ושאין בקורפוס די הודעות לגיטימיות כדי להעריך שיעור התראות שווא.

מדריך הבנייה צעד אחר צעד, כולל פריסה מדויקת וערכת עיצוב לייבוא (`shomer-theme.json`), נמצא ב-[`BUILD.md`](BUILD.md).

## 1. יצירת הקבצים

```bash
python tools/powerbi/export_eval.py            # כותב ל-tools/powerbi/out/
python tools/powerbi/export_eval.py my_folder  # או לתיקייה אחרת
```

הסקריפט משתמש בספרייה הסטנדרטית של Python בלבד, מריץ את המנוע על הקורפוס ולא משנה את המנוע, הקורפוס או הבדיקות. הקבצים נכתבים בקידוד UTF-8 עם BOM כדי שהעברית תיפתח נכון. התיקייה `out/` לא נשמרת ב-git.

הסקריפט בודק את עצמו (מזהים כפולים, שורות אותות שלא מסתכמות, שורה בלי קטגוריה) ומדפיס אזהרה לכל הודעה חדשה בקורפוס שלא תאמה אף כלל קטגוריה (`category_source = fallback`). אם הקורפוס יגדל, **המספרים במסמך הזה צריכים עדכון**; הרצת הסקריפט והשוואה לטבלה בסעיף 4 היא הבדיקה.

המספרים בגרסה הנוכחית (תואמים ל-`docs/EVIDENCE.md`): **70 הודעות, 45 הונאות (`scam`), 25 לגיטימיות (`legit`)**.

## 2. מילון נתונים

### `messages.csv` (שורה לכל הודעה)

| עמודה | משמעות | ערכים אפשריים |
|---|---|---|
| `run_id` | מזהה ההרצה (זמן UTC), זהה בכל השורות של אותה הרצה | `20261219T115629Z` |
| `id` | מזהה ההודעה (מפתח, טקסט) | `s01`, `l05`, `e03`... |
| `kind` | מה הקורפוס אומר שההודעה היא | `scam`, `legit` |
| `origin` | מי הכניס את ההודעה: הכותב, או מבקר שמצא אותה אחרי שהמנוע כבר נכתב (לפי הערת הקורפוס ו-PRD) | `author`, `reviewer` |
| `category` | סוג ההודעה, מקובץ מתוך `note` בכללים בסקריפט. **קיבוץ לתצוגה של הכותב, לא תוצאה של המנוע** | להונאות: `lookalike domain`, `@ trick`, `punycode`, `raw IP address`, `hidden or odd characters`, `shortener`, `no link (content only)`, `QR lure`, `official link with pressure`, `official domain, redirect or path trick`, `unknown or unrelated organization`. ללגיטימיות: `legit: official address`, `legit: cannot verify`, `legit: nothing to check` (נגזרות מהפסק, לכן אל תציגו אותן בגרף) |
| `category_source` | איך נקבעה הקטגוריה | `rule` (כלל על ההערה), `fallback` (ניחוש מתוצאת המנוע, יש לבדוק) |
| `category_he` | שם הקטגוריה בעברית | טקסט |
| `category_group_he` | קיבוץ ל-6 קבוצות בעברית פשוטה (כדי שלא יהיו עמודות של הודעה אחת) | `כתובת אמיתית של גוף רשמי, עם לחץ או הפניה`, `גוף לא מוכר, או כתובת של גוף אחר`, `קישור מקוצר`, `כתובת מוסווית`, `כתובת שמחקה אתר רשמי`, `בלי קישור, נתפסה לפי הניסוח`, `לגיטימית` |
| `text` | טקסט ההודעה (סינתטי) | טקסט חופשי |
| `expected` | התוצאה שהקורפוס רושם (ראו האזהרה למעלה) | `dont_click`, `matches_official`, `cant_verify`, `not_applicable` |
| `actual_verdict` | מה המנוע החזיר | אותם ארבעה ערכים (ראו הערה) |
| `verdict_he` | הפסק בעברית | `אל תלחצו`, `לא ניתן לאמת`, `תואם לאתר הרשמי`, `אין מה לבדוק` |
| `verdict_order` | מספר למיון הפסקים | 1 עד 4 |
| `is_correct` | `actual_verdict` שווה ל-`expected`. **תמיד `true` בבנייה** | `true`, `false` |
| `alert` | האם הסוכן שברקע היה מתריע, לפי מדיניות ה-SMS | `true`, `false` |
| `alert_he` | אותו דבר בעברית | `עם אזהרה`, `בלי אזהרה` |
| `outcome_he` | התשובה כפי שהקורא רואה אותה: הפסק, ו"לא ניתן לאמת" מפוצל לפי אזהרה. זו העמודה לגרפים בעמוד 1 | `אל תלחצו`, `לא ניתן לאמת, עם אזהרה`, `לא ניתן לאמת, בלי אזהרה`, `תואם לאתר הרשמי`, `אין מה לבדוק` |
| `outcome_order` | מספר למיון `outcome_he` | 1 עד 5 |
| `alert_chat_policy` | התראה לפי מדיניות אפליקציות צ'אט (מחמירה יותר) | `true`, `false` |
| `organization_named` | האם ההודעה מזכירה גוף מהספרייה | `true`, `false` |
| `organizations` | מזהי הגופים, מופרדים בנקודה-פסיק | `israel_post`... או ריק |
| `has_link` | האם יש קישור | `true`, `false` |
| `link_type` | סוג הקישור החמור ביותר בהודעה | `official`, `lookalike`, `shortener`, `other`, `none` |
| `evidence_basis` | על מה ההכרעה יכלה להישען: קישור, אותות תוכן, שניהם או אף אחד | `link_and_signals`, `link_only`, `signals_only`, `neither` |
| `evidence_basis_he` | אותו דבר בעברית | `קישור וניסוח`, `קישור בלבד`, `ניסוח בלבד`, `אף אחד` |
| `signals` | אותות תוכן שהופעלו, מופרדים בנקודה-פסיק | `urgency`, `threat`, `credentials`, `prize`, `payment`, `family`, `family_intro`, `staff`, `qr` (גם `install` מוגדר בספרייה, אבל לא מופיע באף הודעה בקורפוס) |
| `reasons` | ההסברים של המנוע בעברית, מופרדים ב-`\|` | טקסט |
| `first_reason` | ההסבר הראשון בלבד (לטבלאות) | טקסט |
| `link_hosts` | שמות המארחים בקישורים, מופרדים בנקודה-פסיק | `israelpost.co.il`, `bit.ly`... |
| `reason_group_he` | להונאות שלא נחסמו בלבד: למה לא נחסמו, מקובץ מההסבר הראשון של המנוע | `כתובת אמיתית, וההודעה מבקשת כסף, פרטים או טלפון`, `אתר ממשלתי כללי (gov.il) שלא שייך לשולח`, `כתובת אמיתית עם הפניה לכתובת אחרת`, `קישור של גוף אחר, או בלי שם שולח`, `קישור מקוצר בלי שם שולח (שומר מזהיר)` |
| `reason_kind_he` | האם זו החלטה של המנוע או פער | `החלטה מכוונת` (9 כרגע), `פער לתיקון` (0 כרגע; 5 עד התיקון של 19.12.2026) |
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

### `run.csv` (שורה אחת להרצה)

עמודות: `run_id`, `run_at_utc`, `git_commit`, `corpus_sha256`, `messages`, `scams`, `legit`. מכאן לוקחים את תאריך ההרצה וה-commit לכותרת, במקום להקליד אותם. כדי להשוות בין הרצות, שמרו כל הרצה בתיקייה משלה (`python tools/powerbi/export_eval.py out/<run_id>`) וטענו את התיקייה כ-Folder ב-Power BI.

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

Scams With Alert =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[alert] = TRUE()), 0)

Scams Cant Verify With Alert =
COALESCE(CALCULATE([Total Messages], messages[kind] = "scam", messages[actual_verdict] = "cant_verify", messages[alert] = TRUE()), 0)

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

Scams Not Blocked = [Scams Cant Verify]
Gaps To Fix = COALESCE(CALCULATE([Total Messages], messages[reason_kind_he] = "פער לתיקון"), 0)
Deliberate Not Blocked = COALESCE(CALCULATE([Total Messages], messages[reason_kind_he] = "החלטה מכוונת"), 0)

Page Title =
"45 הונאות: " & [Scams Dont Click] & " נחסמו, " & [Scams Cant Verify With Alert] & " קיבלו אזהרה, " & [Scams Without Alert] & " עברו בלי אזהרה"
```

הכותרת מחושבת (Format → Title → fx → Field value → `Page Title`), כדי שלא תישאר מספרים ישנים אחרי הרצה חדשה. **אל תשימו מסנן על `kind` בעמוד:** המדדים קובעים `kind` בעצמם, והמסנן היה נראה פעיל בלי לשנות אותם.

המכנה של מדדי הלגיטימיות הוא **`Legit Applicable` (14)**, כלומר הלגיטימיות שיש בהן קישור או גוף. 11 לגיטימיות אינן ניתנות לבדיקה ואינן יכולות לקבל "אל תלחצו", ולכן אין טעם למנות אותן במכנה. הציגו תמיד **"x מתוך y"** ולא רק אחוז. ב-PRD כתוב "1 מתוך 25" עבור אותה התראה, עם מכנה רחב יותר.

**ערכים צפויים בגרסה הנוכחית** (לבדיקה שהמודל נטען נכון):

| מדד | ערך |
|---|---|
| Total Messages | 70 |
| Scam Messages / Legit Messages | 45 / 25 |
| Scams Dont Click | 36 מתוך 45 |
| Scams Cant Verify | 9 מתוך 45 |
| Scams Passed As Official | 0 (ראו האזהרה: כוונון) |
| Scams With Alert | 45 מתוך 45 |
| Scams Cant Verify With Alert | 9 |
| Scams Without Alert | 0 (עד 19.12.2026: 2, `s14` ו-`s16`) |
| Legit Applicable | 14 |
| Legit Told Dont Click | 0 מתוך 14 |
| Legit Cant Verify | 7 מתוך 14 |
| Legit With Alert | 1 מתוך 14 (`l11`; עד 19.12.2026: 3) |
| Deliberate Not Blocked / Gaps To Fix | 9 / 0 |

## 5. תכנון הדף: שני עמודים

העיצוב עבר שני סבבי ביקורת: חמש נקודות מבט על נגישות ובהירות, ועוד עשר (חמישה ראשי צוות שמראיינים, וחמישה אנשי צוות שעובדים עם הלוח). מה שאומץ: כותרת עם שלושת המספרים במקום "43" מאוחד, בלי אחוז ירוק; "12 מתוך 13" ולא "10 מתוך 13" (גם `s16` ו-`s17` הם כתובת אמיתית); פיצול 13 ההונאות ל"החלטה מכוונת" ו"פער לתיקון"; צעדים הבאים; בלי מסננים מזויפים בפס הצד; צבע אחד לכל משמעות; ועמוד פירוט שאפשר לפתוח ממנו באגים.

**עמוד 1: סקירה** (16:9)
1. **פס צד:** ניווט, "על הבדיקה" (56 + 14, בדיקת רגרסיה), תאריך הרצה ו-commit מ-`run.csv`.
2. **כותרת:** `Page Title` ("45 הונאות: 36 נחסמו, 9 קיבלו אזהרה, 0 עברו בלי אזהרה"). שורת משנה: "הלוח מצא 5 פערים, ו-5 תוקנו ב-19.12. 9 ההונאות שלא נחסמות הן החלטה מכוונת, וכולן מקבלות אזהרה". מקרא אחד מתחת לכותרת.
3. **ארבעה אריחים, בלי אחוזים:** 36 נחסמו, 9 "לא ניתן לאמת" עם אזהרה, 0 בלי שום אזהרה ("היו 2 לפני התיקון"), 1 אזהרה מיותרת "מתוך 14 הודעות רגילות שיש בהן קישור או גוף לבדוק".
4. **הונאות לפי סוג** (`category_group_he` × `outcome_he`).
5. **25 הודעות רגילות** (`outcome_he`): 7 תואם / 1 עם אזהרה / 6 בלי אזהרה / 11 אין מה לבדוק.
6. **9 ההונאות שלא נחסמו, ולמה** (`reason_group_he`, עם תגית `reason_kind_he`).
7. **מה שינינו בעקבות הלוח:** לפני ואחרי (נחסמו 32 → 36, בלי אזהרה 2 → 0, אזהרות מיותרות 3 → 1), עם ה-commit. ואז הצעד הבא: לבדוק על הודעות אמיתיות את ההחלטה לא לחסום כתובת אמיתית שמבקשת כסף. ה"לפני" הוא תיעוד קבוע (טקסט), כי ההרצה הקודמת לא נשמרה; מעכשיו שומרים כל הרצה בתיקייה משלה ומשווים מ-`run.csv`.

**עמוד 2: פירוט** (Drill-through מ-`reason_group_he` או `category_group_he`)
- טבלה של 9 ההונאות שלא נחסמות: `id`, טקסט מקוצר, `link_hosts`, `reason_group_he`, `alert_he`.
- "מה תוקן ב-19.12": חמשת הפערים שהלוח חשף ומה שומר עונה עליהם עכשיו.
- "מה כל תשובה אומרת".

**מה לא לבנות:** אחוז ירוק על הצלחה, כרטיס `is_correct`, מסנן `kind`, וכל צבע שיש לו שתי משמעויות.

## 6. ניסוח מוצע לתיק עבודות

**לפני שיש לוח וצילום**, אל תכתבו "בניתי לוח". אפשר:

> הכנתי לפרויקט שומר (בודק הודעות הונאה בעברית) ערכת נתונים ל-Power BI מתוצאות בדיקות המנוע על 70 הודעות סינתטיות, כולל מילון נתונים ומדדים. הקורפוס והכללים נכתבו על ידי, ולכן היא מראה מה נבדק ולא דיוק אמיתי.

**אחרי שיש לוח וצילום בריפו:**

> בניתי ב-Power BI לוח לבדיקת הרגרסיה של שומר, על 70 הודעות לדוגמה. הלוח הראה ש-2 הונאות עוברות בלי אזהרה, ופירק את 13 שלא נחסמו ל-8 החלטות מוצר מכוונות ו-5 פערים. תיקנתי את 5 הפערים ואת שלוש האזהרות השגויות המוכרות: עכשיו 36 מתוך 45 הונאות נחסמות, 9 מקבלות אזהרה ואף אחת לא עוברת בשקט, ואזהרות מיותרות על הודעות רגילות ירדו מ-3 ל-1. הלוח לא מודד דיוק אמיתי; את ההודעות כתבתי יחד עם הכללים.

אל תוסיפו משפט על "החלטה שהלוח שינה" אלא אם באמת שיניתם משהו בגללו, וציינו אותו עם קישור ל-commit.

## 7. מה לא כלול

- אין כאן הודעות אמיתיות ואין מידע אישי. כל הטקסטים כתובים בידי הכותב.
- אין מדד "דיוק", "recall" או "precision".
- קובץ ה-`.pbix` ותמונת הלוח אינם חלק מהמאגר עדיין.
