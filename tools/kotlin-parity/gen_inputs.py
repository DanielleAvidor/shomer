"""Writes in.jsonl (messages) and py.jsonl (what the Python engine says) into the work directory."""
import json, random, sys
root, work = sys.argv[1], sys.argv[2]
sys.path.insert(0, root)
from shomer.engine import Engine
e = Engine()
texts = [json.loads(l)["text"] for l in open(f"{root}/eval/corpus.jsonl", encoding="utf-8") if l.strip()]
texts += ["בנק לאומי: קוד האימות שלך הוא 482913. אל תמסור אותו לאף אחד.", "דואר ישראל: שלמו hxxps://israelpost[.]paliet[.]top/il", "שלחתי לך את report.pdf",
          "evil.test\\.israelpost.co.il", "היי סבתא, זה אני, החלפתי מספר. אפשר להעביר דחוף 2,500 שקל?", "בנק הפועלים: https://poalim.co.il/x",
          "בנק לאומי: https://leumicard.co.il/x", "Ваш банковский счёт будет заблокирован. Срочно позвоните", "ביטוח לאומי: https://btl.gov.il/a",
          "ראית? https://www.ynet.co.il/news/a", "https://israelpost.co.il/track", "+972 52 123 4567 בנק הפועלים התקשרו", "כביש 6: https://kvish6.co.il.pay-now.top/bills"]
# Adversarial cases from the review (docs/reviews): redirects, path tricks, spaced and fullwidth letters, odd hosts, IPv6, long text.
texts += ["בנק לאומי https://leumi.co.il/redirect?url=https://evil.test", "משטרת ישראל https://www.gov.il/he/service/enforcement-reports/../../x",
          "משטרת ישראל https://www.gov.il/he/service/enforcement-reports%2f..%2f..%2fx", "ב נ ק לאומי: חשבונך ייחסם https://evil.test/x",
          "בנק ＬＥＵＭＩ חשבונך ייחסם https://evil.test", "בנק לאומי https://leumi.co.il%00.evil.test/x", "בנק לאומי https://evil。test/x",
          "בנק לאומי https://evil.top\u200f.leumi.co.il/x", "בנק לאומי https://[::1]/x", "בנק לאומי https://[::1", "בנק לאומי: אשרו аleumi.co.il/login",
          "לאתר evil.com. חשבונך ייחסם", "דואר ישראל: שלמו 9.90 ש\"ח https://israelpost.co.il/pay", "דואר ישראל: זכיתם בשובר https://israelpost.co.il/win",
          "בנק לאומי https://israelpost.co.il＠evil.top", "החבילה שלך ממתינה https://evil.xyz/pay שלמו", "שלום " * 5000 + "דואר ישראל https://israelpost.co.il/track",
          "0501" * 6000, "דואר ישראל שלמו " + "x" * 30000, "https://israelpost.co\u2026", "a\x00b https://evil.top", "𝐋𝐞𝐮𝐦𝐢 בנק https://evil.test"]
# Red-team round (tests/test_redteam.py): lookalikes by official name, odd host characters, hidden redirects, false-positive guards.
texts += ["ראית את הכתבה על דואר ישראל? https://www.israelhayom.co.il/article/12345", "החבילה שלך מחכה, שלם דמי טיפול עכשיו לדואר ישראל https://example-parcel.xyz/a", "שמעת על בנק לאומי? https://example.xyz/n", "היי https://bankleumi.com", "היי https://bankhapoalim.com/login", "היי https://secure.bankleumi.co.il.evil.test", "שלום https://btl.co.il",
          "דואר ישראל: https://evil.test;.israelpost.co.il", "דואר ישראל: https://evil&.israelpost.co.il/x",
          "בנק לאומי: https://www.leumi.co.il/x?next=evil.test", "בנק לאומי: https://www.leumi.co.il/x?u=https%253A%252F%252Fevil.test",
          "בנק לאומי: https://www.leumi.co.il/x?next=/he/home", "בנק לאומי: https://www.leumi.co.il/x?file=report.pdf",
          "Hi, call me at 5.Then we'll go.", "Mr.Smith arrived", "שלחתי את index.html ואת style.css", "תבדוק את notes.md ו-main.py", "notes.md/login", "שלום leumi-secure.md", "בדקו 123.shop/pay",
          "מחר אני בביטוח לאומי לסדר ניירת", "אני בבנק לאומי עכשיו, יש תור ענק", "מתנה ליום הולדת: שובר לספא, תשלום בביט", "שלח לי בביט 50 שקל על הקפה",
          "שלח לי קוד מקור של הפרויקט", "שלח לי את הקוד של הדלת", "Send me the code for the project",
          "הבנק: כאן נציג מחלקת הונאות, ראינו העברה חשודה. אנא אל תנתקו ומסרו קוד שקיבלתם", "בנק הפועלים: זוהתה פעילות חריגה בחשבונך. התקשרו 03-5551234",
          "זכית בהגרלה! מתנה ממתינה לך, שלמו 9 ש\"ח דמי משלוח", "אני מהבנק, חשבונך ייחסם. מסרי קוד שקיבלת"]
# Gaps closed after the daily check: digits for letters, "dot" for ".", QR lures, and the ordinary messages that must stay quiet.
texts += ["Leum1 bank: your account is blocked, urgent. https://leum1-bank.test/login", "B4nk Hapoalim: confirm your card https://hapoalim-secure.top",
          "בנק לאומי: היכנסו ל evil dot top דחוף", "בנק לאומי: היכנסו ל evil (dot) top דחוף", "evil ‏נקודה top", "סרקו את הקוד ושלמו מיד",
          "Scan the QR code to pay your parking fine now", "אפשר לסרוק את הקוד QR בכניסה למסעדה כדי לראות את התפריט",
          "the dot com bubble burst in 2000", "שלחתי לך שיר mp3 ואת הקובץ b2b ו-4g", "Isra3l P0st: pay now https://evil.top", "ynet dot co dot il"]
texts += [r["text"] for r in map(json.loads, open(f"{root}/eval/corpus.jsonl", encoding="utf-8")) if r["id"] in ("s103","s104","s105","s106")]
texts += ["דואר ישראל: החבילה הגיעה לסניף https://israelpost.co.il/track/123", "דואר ישראל https://israelpost.co.il/x?site=evil.top", "היי, תשלם לי אחר כך"]
# Ten-reviewer pass (2026-12-19): redirect targets, another organization's link, Amazon, shortened links.
texts += ["בנק לאומי https://leumi.co.il/redirect?url=https://evil.test", "בנק לאומי: https://www.leumi.co.il/x?next=www.leumi.co.il/he",
          "בנק לאומי: https://www.leumi.co.il/x?u=https%3A%2F%2Fwww.leumi.co.il%2Fhe", "בנק מזרחי: חשבונך נחסם https://israelpost.co.il/login",
          "Amazon: your order is on hold https://israelpost.co.il/x", "Amazon: your order shipped https://www.amazon.com/orders", "קיבלת חבילה https://bit.ly/3xYz",
          "הבנק שלך עדכן את תנאי השירות. פרטים באתר הרשמי: https://www.bankhapoalim.co.il", "דואר ישראל https://israelpost.co.il/x?r=%2F%2Fevil.test"]
texts += ["מכבי תל אביב: הכרטיסים למשחק בשבת זמינים באתר https://www.maccabi-tlv.co.il/tickets", "מכבי שירותי בריאות: עדכנו פרטים https://maccabi4u-update.top",
          "הדוח השנתי שלך מוכן https://taxes.com/report", "היי זה דני, תעביר לי 200 שקל בביט עד הערב?", "פיקוד העורף: הנחיות מעודכנות באתר https://www.oref.org.il/he",
          "דואר ישראל: החבילה מחכה לך. אפליקציה: https://play.google.com/store/apps/details?id=il.post and https://israelpost.co.il", "ביט https://www.bitpay.co.il"]
random.seed(11)
frags = ["https://", "hxxps://", "www.", "israelpost.co.il", "evil.top", "pay-now.top", "@", "[.]", "\\", "בנק לאומי", "דואר ישראל", "בנק הפועלים", "כביש 6", "050-1234567",
         "*5424", "קוד 123456", "urgent", "דחוף", "שלמו תוך 24 שעות", "אל תגידו לאף אחד", "סיסמה", "פרטי אשראי", "bit.ly/x", "gov.il/he/x", "leumi.co.il", "iec.co.il",
         "clalit.co.il/a", "report.pdf", "ynet.co.il", "‎", " ", "hello", "היי", "מה קורה", "?", "."]
for _ in range(400):
    texts.append(" ".join(random.choice(frags) for _ in range(random.randint(1, 9))))
texts += ["החבילה שלך ממתינה למשלוח\nיש דמי מכס/מסים שעליך לשלם על המשלוח. הסכום הוא 21.19₪\nhttps://did.li/UPS-Il", "שלום, החבילה שלך מחכה למשלוח. אנא שלם מכס (7.99 ₪) מספר:LK206047576ES לתשלום דרך הקישור הזה: https://rb.gy/ohwa7 דואר ישראל", "תשלמו בביט לחבר שלי https://bit.ly/xyz", "חוב 79.74₪ מכביש 6. להסדרה לפני עיקול והליך משפטי: did.li/kvish6cars", "כביש 6 – התראה אחרונה\nקיים חוב שטרם שולם.\nיש להסדירו בהקדם.\nלתשלום: https://qrcd.org/A78j", "שלום, יש חבילה שהגיעה לארץ וצריך לשלם 14.35₪ עבור שחרור ממכס מספר מעקב: CN801486IL לתשלום דרך הקישור הזה: https://onlineprocessing.org תודה, דואר ישראל"]
open(f"{work}/in.jsonl", "w", encoding="utf-8").write("\n".join(json.dumps(t, ensure_ascii=False) for t in texts) + "\n")
with open(f"{work}/py.jsonl", "w", encoding="utf-8") as f:
    for t in texts:
        r = e.check(t)
        f.write(json.dumps({"verdict": r.verdict.value, "headline": r.headline_he, "certain": r.certain, "applicable": r.applicable, "unsupported": r.unsupported_language,
                            "links": [l.verdict.value + "|" + l.host for l in r.links], "signals": sorted(r.signal_ids), "orgs": sorted(r.claimed_orgs)}, ensure_ascii=False) + "\n")
