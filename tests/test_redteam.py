"""Red-team regressions: each case below was a real gap (a missed lookalike, an open-redirect hole, a false alarm) found by attacking the engine.

The expected answers were checked against the Kotlin engine as well (tools/kotlin-parity/gen_inputs.py carries the same messages)."""
import pytest

from shomer.engine import Engine, Verdict

E = Engine()
D, C, M = Verdict.DONT_CLICK, Verdict.CANT_VERIFY, Verdict.MATCHES_OFFICIAL


def v(text):
    return E.check(text).verdict


# ---- lookalikes that the old brand-token rule missed -------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "היי https://bankleumi.com",                         # the official name under another ending, no organization named in the text
    "היי https://bankhapoalim.com/login",
    "היי https://secure.bankleumi.co.il.evil.test",       # the official address used as a decoy prefix
    "שלום https://btl.co.il",                            # short name of Bituach Leumi
    "בנק לאומי https://leumi.co.il­.evil.test",     # soft hyphen (a browser drops it)
])
def test_official_name_under_another_ending_is_a_lookalike(text):
    assert v(text) is D


# ---- hosts with characters a real address never has ------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "דואר ישראל: https://evil.test;.israelpost.co.il",    # used to count as a subdomain of the official site
    "דואר ישראל: https://evil&.israelpost.co.il/x",
])
def test_odd_characters_in_host_are_never_official(text):
    assert v(text) is D


# ---- open redirects on an official site ----------------------------------------------------------------------------------
@pytest.mark.parametrize("tail", ["?next=evil.test", "?u=https%253A%252F%252Fevil.test", "?returnUrl=evil.test/x", "#goto=evil.test", "?u=%25252f%25252fevil.test"])
def test_official_link_that_redirects_elsewhere_is_blocked(tail):
    # since 2026-12-19 the redirect target is read: it is not the bank, so "don't click"
    assert v("בנק לאומי: https://www.leumi.co.il/x" + tail) is D


@pytest.mark.parametrize("tail", ["?next=www.leumi.co.il/he", "?u=https%3A%2F%2Fwww.leumi.co.il%2Fhe"])
def test_official_link_that_redirects_to_itself_is_not_blocked(tail):
    assert v("בנק לאומי: https://www.leumi.co.il/x" + tail) is not D


@pytest.mark.parametrize("tail", ["?next=/he/home", "?returnUrl=%2Fhe%2Fhome", "?utm_source=sms", "?file=report.pdf", "?target=report.pdf"])
def test_official_link_with_ordinary_query_still_matches(tail):
    assert v("בנק לאומי: https://www.leumi.co.il/x" + tail) is M


# ---- false positives: sentences and file names that look like addresses ------------------------------------------------
@pytest.mark.parametrize("text", ["Hi, call me at 5.Then we'll go.", "Mr.Smith arrived", "שלחתי את index.html ואת style.css", "תבדוק את notes.md ו-main.py"])
def test_sentences_and_file_names_are_not_links(text):
    assert E.extract_urls(text) == []
    assert not E.check(text).applicable


def test_file_like_names_that_are_real_addresses_stay_links():
    assert E.extract_urls("notes.md/login") == ["notes.md/login"]
    assert E.check("שלום leumi-secure.md").verdict is D     # imitates a known brand
    assert E.extract_urls("בדקו 123.shop/pay") == ["123.shop/pay"]  # a risky ending is never skipped


@pytest.mark.parametrize("text", [
    "מחר אני בביטוח לאומי לסדר ניירת",        # "בביט" inside "בביטוח" is not Bit
    "אני בבנק לאומי עכשיו, יש תור ענק",         # "I am at the bank" is not a bank employee calling
    "מתנה ליום הולדת: שובר לספא, תשלום בביט",
    "שלח לי בביט 50 שקל על הקפה",
    "שלח לי קוד מקור של הפרויקט",
    "שלח לי את הקוד של הדלת",
    "Send me the code for the project",
])
def test_everyday_messages_are_not_scams(text):
    r = E.check(text)
    assert r.verdict is not D, r.reasons_he


# ---- scams that must still be caught after the false-positive fixes ----------------------------------------------------
@pytest.mark.parametrize("text", [
    "הבנק: כאן נציג מחלקת הונאות, ראינו העברה חשודה. אנא אל תנתקו ומסרו קוד שקיבלתם",
    "שלום, כאן דני מהבנק. יש ניסיון חדירה לחשבון שלך, שלח לי את הקוד שקיבלת בהודעה",
    "בנק הפועלים: זוהתה פעילות חריגה בחשבונך. התקשרו 03-5551234",
    "אמא החלפתי מספר, אפשר להעביר לי כסף בביט? אני אסביר אחר כך",
    "זכית בהגרלה! מתנה ממתינה לך, שלמו 9 ש\"ח דמי משלוח",
    "אני מהבנק, חשבונך ייחסם. מסרי קוד שקיבלת",
])
def test_scams_still_caught(text):
    assert v(text) is D


def test_mention_of_org_with_unrelated_link_is_not_dont_click():
    from shomer.engine import Engine
    e = Engine()
    r = e.check("ראית את הכתבה על דואר ישראל? https://www.israelhayom.co.il/article/12345")
    assert r.verdict.value == "cant_verify"


def test_message_speaking_as_org_with_other_link_is_still_dont_click():
    from shomer.engine import Engine
    e = Engine()
    for t in ("דואר ישראל: החבילה שלך נעצרה https://example-parcel.xyz/a",
              "החבילה שלך מחכה, שלם דמי טיפול עכשיו לדואר ישראל https://example-parcel.xyz/a"):
        assert e.check(t).verdict.value == "dont_click", t


# Real scam SMS received by the author (Dec 2025 screenshots; sender numbers removed, text kept).
REAL_SCAMS = [
    "שלום\nאם לא תבוצע הסדרת חובך באופן מיידי\nניאלץ להעביר את התיק להליכי גבייה משפטיים מורחבים, לרבות עיקולים והגבלות\nלתשלום מיידי לחץ כאן : https://did.li/Kvish6-p532\nתודה\nכביש 6",
    "חוב 79.74₪ מכביש 6. להסדרה לפני עיקול והליך משפטי: did.li/kvish6cars",
    "שלום\nאם לא תבוצע הסדרת חובך באופן מיידי\nניאלץ להעביר את התיק להליכי גבייה משפטיים מורחבים, לרבות עיקולים והגבלות\nלתשלום מיידי לחץ כאן : https://kvish6-in.com\nתודה",
    "כביש 6 – התראה אחרונה\nקיים חוב שטרם שולם.\nיש להסדירו בהקדם.\nלתשלום: https://qrcd.org/A78j",
    "חוב 219.48₪ מכביש 6. להסדרה לפני עיקול והליך משפטי: did.li/idkvish6",
    "החבילה שלך ממתינה למשלוח\nיש דמי מכס/מסים שעליך לשלם על המשלוח. הסכום הוא 21.19₪\nhttps://did.li/UPS-Il",
    "שלום, החבילה שלך מחכה למשלוח. אנא שלם מכס (7.99 ₪) מספר:LK206047576ES לתשלום דרך הקישור הזה: https://rb.gy/ohwa7 דואר ישראל",
    "שלום, יש חבילה שהגיעה לארץ וצריך לשלם 14.35₪ עבור שחרור ממכס מספר מעקב: CN801486IL לתשלום דרך הקישור הזה: https://onlineprocessing.org תודה, דואר ישראל",
]


def test_real_scams_get_dont_click():
    from shomer.engine import Engine
    e = Engine()
    for t in REAL_SCAMS:
        assert e.check(t).verdict.value == "dont_click", t[:40]


# ---- gaps closed after the daily check listed them as open (PRD section 20) ----------------------------------------------
@pytest.mark.parametrize("text", [
    "Leum1 bank: your account is blocked, urgent. https://leum1-bank.test/login",   # a digit used as a letter in the bank name
    "B4nk Hapoalim: confirm your card https://hapoalim-secure.top",
    "בנק לאומי: היכנסו ל evil dot top דחוף",                                        # an address written with the word "dot"
    "בנק לאומי: היכנסו ל evil (dot) top דחוף",
    "סרקו את הקוד ושלמו מיד",                                                       # a QR payment lure with no link and no organization
    "Scan the QR code to pay your parking fine now",
])
def test_closed_gaps_are_not_quiet(text):
    r = E.check(text)
    assert r.applicable and r.verdict is D


@pytest.mark.parametrize("text", [
    "אפשר לסרוק את הקוד QR בכניסה למסעדה כדי לראות את התפריט",   # a QR code for a menu
    "the dot com bubble burst in 2000",
    "שלחתי לך שיר mp3 ואת הקובץ b2b ו-4g",
])
def test_closed_gaps_do_not_flag_ordinary_messages(text):
    r = E.check(text)
    assert not r.applicable


# ---- Kvish 6 and PayPal were verified from their own pages (2026-12-15): the real address matches, lookalikes still do not ----
def test_verified_kvish6_and_paypal_match_only_their_real_addresses():
    assert v("כביש 6: הצהרון החודשי באתר https://www.kvish6.co.il") is M
    assert v("PayPal: your statement is ready https://www.paypal.com/myaccount") is M
    assert v("כביש 6: חוב https://kvish6.co.il.pay-now.top/bills") is D
    assert v("כביש 6: חוב https://www.kvish6-pay.co.il/x") is D
    assert v("PayPal: verify your account https://paypal.com.secure-login.top") is D
    assert v("PayPal: verify your account https://paypa1.com/login") is D


def test_kvish6_official_link_with_pressure_is_still_not_a_match():
    assert v("כביש 6: חוב פתוח, שלמו תוך 24 שעות כדי למנוע עיקול https://www.kvish6.co.il/pay") is C


def test_gov_il_belongs_to_one_organization_only():
    import json
    from collections import Counter
    from shomer.engine import DATA
    domains = [d for o in json.loads(DATA.read_text(encoding="utf-8"))["orgs"] for d in o["domains"]]
    assert [d for d, n in Counter(domains).items() if n > 1] == []


# ---- found by the product-critic review (2026-12-15): an official address is not enough when the message talks about money ----
@pytest.mark.parametrize("text", [
    'דואר ישראל: החבילה שלך ממתינה, שלם דמי משלוח 8 ש"ח: https://israelpost.co.il/pay',
    "דואר ישראל: שלם 8 שח https://israelpost.co.il/pay",
    'ביטוח לאומי: מגיע לך החזר 1,240 ש"ח, היכנסו https://www.btl.gov.il',
])
def test_official_link_with_money_is_never_a_match(text):
    assert v(text) is C


@pytest.mark.parametrize("text", [
    "דואר ישראל https://israelpost.co.il/x?u=evil.top%2Fpay",
    "דואר ישראל https://israelpost.co.il/x?site=evil.top",
])
def test_official_link_with_a_hidden_redirect_is_blocked(text):
    assert v(text) is D


def test_official_link_without_money_still_matches():
    assert v("דואר ישראל: החבילה הגיעה לסניף https://israelpost.co.il/track/123") is M


# ---- found by the ten-reviewer pass (2026-12-19) ----------------------------------------------------------------------
def test_named_sender_with_another_organizations_link_is_blocked():
    assert v("בנק מזרחי: חשבונך נחסם https://israelpost.co.il/login") is D
    assert v("Amazon: your order is on hold https://israelpost.co.il/x") is D


def test_shortened_link_alerts_even_without_a_named_sender():
    from shomer.agent import should_alert
    r = E.check("קיבלת חבילה https://bit.ly/3xYz")
    assert r.verdict is C and should_alert(r)


def test_ordinary_mention_of_the_official_site_still_quiet():
    from shomer.agent import should_alert
    r = E.check("הבנק שלך עדכן את תנאי השירות. פרטים באתר הרשמי: https://www.bankhapoalim.co.il")
    assert not should_alert(r)


# ---- known false alarms, fixed 2026-12-19 --------------------------------------------------------------------------------
def test_sports_club_named_maccabi_is_not_a_lookalike_of_maccabi_health():
    assert v("מכבי תל אביב: הכרטיסים למשחק בשבת זמינים באתר https://www.maccabi-tlv.co.il/tickets") is not D
    assert v("מכבי שירותי בריאות: עדכנו פרטים https://maccabi4u-update.top") is D  # a real lookalike is still caught


def test_generic_word_taxes_is_not_a_lookalike():
    assert v("הדוח השנתי שלך מוכן https://taxes.com/report") is not D


def test_app_store_link_next_to_the_official_site_stays_quiet():
    from shomer.agent import should_alert
    r = E.check("דואר ישראל: החבילה מחכה לך. אפליקציה: https://play.google.com/store/apps/details?id=il.post and https://israelpost.co.il")
    assert not should_alert(r)
    r = E.check("דואר ישראל: החבילה מחכה, שלמו דמי משלוח בהקדם. https://play.google.com/store/apps/details?id=x")
    assert should_alert(r)  # pushing for payment still speaks
