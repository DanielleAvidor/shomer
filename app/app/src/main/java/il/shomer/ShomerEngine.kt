package il.shomer

import org.json.JSONObject
import java.util.regex.Pattern

/**
 * Kotlin port of shomer/engine.py. Keep the two in sync: both are tested against the same
 * eval/corpus.jsonl (see ShomerEngineTest). Runs fully on the device: message text never leaves the phone.
 */
enum class Verdict(val key: String) {
    DONT_CLICK("dont_click"), MATCHES_OFFICIAL("matches_official"), CANT_VERIFY("cant_verify")
}

data class Org(
    val id: String, val nameHe: String, val aliases: List<String>, val brandTokens: List<String>,
    val domains: List<String>, val officialUrl: String, val verified: Boolean,
    val restrictedPaths: Map<String, List<String>> = emptyMap(),
    val contextHe: String = "",
    /** Probably the organization's, not confirmed from its own site: never "official", never "lookalike". */
    val unconfirmedDomains: List<String> = emptyList(),
)

data class LinkReport(val url: String, val host: String, val verdict: Verdict, val reasons: List<String>, val orgId: String? = null,
                      /** A link shortener hides the real destination. */
                      val shortener: Boolean = false,
                      /** A link to an app store page, not to the sender's site. */
                      val appStore: Boolean = false)

data class CheckResult(
    val verdict: Verdict, val headline: String, val advice: String, val reasons: List<String>,
    val claimedOrgs: List<String>, val links: List<LinkReport>, val officialUrl: String?, val applicable: Boolean,
    /** High confidence that this is a scam. Only such results may alert a family member. */
    val certain: Boolean = false,
    /** The message is mostly in a script the checker does not read (for example Russian or Arabic). */
    val unsupportedLanguage: Boolean = false,
    val contextQuestion: String = "",
    /** Ids of the content signals that matched (urgency, threat, credentials, ...). */
    val signalIds: List<String> = emptyList(),
)

/** A content signal: what the message asks for (pressure, threats, secrets, prizes, money, family impersonation). */
data class Signal(val id: String, val kind: String, val weight: Int, val rx: Regex, val he: String)

private val MENTION_RE = Regex("(כתבה|כתבות|מאמר|ראית|ראיתם|שמעת|שמעתם|חדשות|דיווחו|כתבו|סיפור על|קראת|קראתם)")

class ShomerEngine(directoryJson: String) {
    private val orgs: List<Org>
    private val shorteners: Set<String>
    private val badTlds: Set<String>
    private val neutral: Set<String>
    private val common: Set<String>
    private val signals: List<Signal>
    private val aliasPatterns: List<Pair<Org, List<Regex>>>

    init {
        val root = JSONObject(directoryJson)
        fun strings(a: org.json.JSONArray) = List(a.length()) { a.getString(it) }
        orgs = List(root.getJSONArray("orgs").length()) { i ->
            val o = root.getJSONArray("orgs").getJSONObject(i)
            Org(o.getString("id"), o.getString("name_he"), strings(o.getJSONArray("aliases")),
                strings(o.getJSONArray("brand_tokens")), strings(o.getJSONArray("domains")),
                o.getString("official_url"), o.getBoolean("verified"),
                o.optJSONObject("restricted_paths")?.let { rp -> rp.keys().asSequence().associateWith { k -> strings(rp.getJSONArray(k)) } } ?: emptyMap(),
                o.optString("context_he", ""),
                o.optJSONArray("unconfirmed_domains")?.let { strings(it) } ?: emptyList())
        }
        shorteners = strings(root.getJSONArray("shorteners")).toSet()
        badTlds = strings(root.getJSONArray("suspicious_tlds")).toSet()
        signals = root.optJSONArray("signals")?.let { a ->
            List(a.length()) { i ->
                val g = a.getJSONObject(i)
                Signal(g.getString("id"), g.getString("kind"), g.getInt("weight"), unicodeRegex(g.getString("pattern")), g.getString("he"))
            }
        } ?: emptyList()
        neutral = root.optJSONArray("neutral_domains")?.let { strings(it).toSet() } ?: emptySet()
        common = root.optJSONArray("common_domains")?.let { strings(it).toSet() } ?: emptySet()
        aliasPatterns = orgs.map { o -> o to o.aliases.map { aliasPattern(it) } }
    }

    private fun aliasPattern(alias: String): Regex {
        val a = Regex.escape(alias.lowercase())
        return if (alias.any { it in 'א'..'ת' })
            Regex("(?<![א-ת])[בהלמושכ]?$a(?![א-ת])")
        else Regex("(?<![a-z0-9])$a(?![a-z0-9])")
    }

    fun extractUrls(text: String): List<String> {
        val out = mutableListOf<String>()
        for (m in URL_RE.findAll(text)) {
            val u = m.value.trimEnd(*TRAILING)
            if (u.isNotEmpty() && !Regex("^(?:https?://|www\\.)", RegexOption.IGNORE_CASE).containsMatchIn(u)) {
                val head = u.split('/', '?', '#')[0]
                val ext = head.substringAfterLast('.').lowercase()
                val labels = head.lowercase().split('.')
                if (ext in FILE_EXT) continue // "report.pdf" is a file name, not an address
                if (ext in FILE_EXT_AMBIGUOUS && head == u && lookalikeOf(head.lowercase()) == null) continue // "notes.md"
                if (labels.size == 2 && (labels[0].all { it in '0'..'9' } || labels[0] in HONORIFIC) && ext !in badTlds && ext !in COMMON_TLD) continue // "at 5.Then we go", "Mr.Smith"
            }
            if (u.isNotEmpty() && u !in out) out.add(u)
        }
        return out
    }

    fun claimedOrgs(rawText: String): List<Org> {
        val text = normalize(rawText)
        // Look for organization names only outside links: a link must not vouch for itself.
        val low = URL_RE.replace(text, " ").lowercase()
        return aliasPatterns.filter { (_, pats) -> pats.any { it.containsMatchIn(low) } }.map { it.first }
    }

    /** True when the message speaks AS the organization (named first, or pressing for action), not merely ABOUT it. */
    private fun presentsAsSender(rawText: String, claimed: List<Org>, sigIds: Set<String>): Boolean {
        if (claimed.isEmpty()) return false
        if (sigIds.any { it in setOf("urgency", "threat", "credentials", "prize", "payment", "staff", "install") }) return true
        val low = URL_RE.replace(normalize(rawText), " ").lowercase().trim { it.isWhitespace() }
        val after = Regex("""^\s*[:\-–,]""")
        for ((o, pats) in aliasPatterns) {
            if (o !in claimed) continue
            for (p in pats) {
                val m = p.find(low) ?: continue
                if (m.range.first <= 8 || after.containsMatchIn(low.substring(m.range.last + 1, minOf(low.length, m.range.last + 4)))) return true
            }
        }
        // Safer default for the person: only an explicit "talking about it" marker turns this into a mention.
        return !MENTION_RE.containsMatchIn(low)
    }

    /** Longest official domain that host equals or is a subdomain of. */
    private fun officialMatch(host: String): Pair<Org, String>? {
        var best: Pair<Org, String>? = null
        for (o in orgs) for (d in o.domains)
            if ((host == d || host.endsWith(".$d")) && d.length > (best?.second?.length ?: 0)) best = o to d
        return best
    }

    private fun lookalikeOf(host: String): Org? {
        orgs.firstOrNull { o -> tokenHit(host, o.brandTokens) }?.let { return it }
        val core = registrable(host).substringBefore('.')
        val labels = host.split('.').toSet()
        for (o in orgs) for (d in o.domains) {
            val oc = registrable(d).substringBefore('.')
            if (oc.length >= 6 && oc in labels) return o // "bankleumi.com", "bankleumi.co.il.evil.test"
            if (oc.length >= 6 && core != oc && levenshtein(core, oc) <= 2) return o
        }
        return null
    }

    fun analyzeLink(url: String, claimed: List<Org>, linkOnly: Boolean = false): LinkReport {
        if (url.endsWith("\u2026")) // a notification preview cut the link short: we never saw the real address
            return LinkReport(url, parseHost(url.trimEnd('\u2026')).first, Verdict.CANT_VERIFY, listOf("הקישור נחתך בתצוגה המקדימה ולא ראינו אותו עד הסוף. פתחו את ההודעה המלאה כדי לבדוק"))
        val (host, userinfo) = parseHost(url)
        val claimedIds = claimed.map { it.id }.toSet()
        val reasons = mutableListOf<String>()
        if (host.isEmpty()) return LinkReport(url, host, Verdict.CANT_VERIFY, listOf("לא הצלחנו לקרוא את כתובת הקישור"))
        if (Regex("[\\u0000-\\u0020%]").containsMatchIn(host))
            return LinkReport(url, host, Verdict.DONT_CLICK, listOf("בכתובת יש תווים מוסווים שמסתירים לאן הקישור באמת פותח"))
        if (host.all { it.code < 128 } && Regex("[^a-z0-9._:\\-\\[\\]]").containsMatchIn(host))
            return LinkReport(url, host, Verdict.DONT_CLICK, listOf("בכתובת יש תווים מוסווים שמסתירים לאן הקישור באמת פותח"))
        if (userinfo) reasons.add("הקישור משתמש בטריק של הסימן @ כדי להסוות לאן הוא באמת פותח")
        if (IP_RE.matches(host) || ':' in host) return LinkReport(url, host, Verdict.DONT_CLICK, reasons + "הקישור פותח למספר ולא לכתובת אתר רגילה")
        if (host in neutral)
            return LinkReport(url, host, Verdict.CANT_VERIFY, reasons + "זה קישור לחנות אפליקציות ולא לאתר של השולח, ולכן לא בדקנו אותו", appStore = true)
        val match = officialMatch(host)
        if (match != null && !userinfo) {
            val (official, matched) = match
            if (redirects(parseTail(url))) {
                val target = redirectTarget(parseTail(url))
                val targetOrg = if (target.isNotEmpty()) officialMatch(target)?.first else null
                if (target.isNotEmpty() && (targetOrg == null || targetOrg.id != official.id))
                    return LinkReport(url, host, Verdict.DONT_CLICK, listOf("הכתובת נראית של ${official.nameHe}, אבל היא מעבירה לכתובת אחרת: $target"), official.id)
                if (target.isEmpty())
                    return LinkReport(url, host, Verdict.CANT_VERIFY, listOf("הכתובת היא של ${official.nameHe}, אבל היא כוללת הפניה לכתובת אחרת, ולא ראינו לאן היא מובילה"), official.id)
            }
            val prefixes = official.restrictedPaths[matched]
            if (!prefixes.isNullOrEmpty() && prefixes.none { parsePath(url).startsWith(it) })
                return LinkReport(url, host, Verdict.CANT_VERIFY, listOf("הכתובת היא של אתר ממשלתי כללי ($matched), ולא הצלחנו לוודא שהדף הזה שייך לגוף ששלח את ההודעה"))
            if (claimedIds.isEmpty() && linkOnly && official.verified)
                return LinkReport(url, host, Verdict.MATCHES_OFFICIAL, listOf("זו הכתובת הרשמית של ${official.nameHe}. זה לא אומר שההודעה שהגיעה עם הקישור אמיתית"), official.id)
            if (claimedIds.isEmpty())
                return LinkReport(url, host, Verdict.CANT_VERIFY, listOf("הכתובת שייכת ל${official.nameHe}, אבל ההודעה לא אומרת מי שלח אותה"), official.id)
            if (official.id !in claimedIds)
                return LinkReport(url, host, Verdict.DONT_CLICK, listOf("ההודעה מציגה את עצמה כ" + claimed.joinToString(", ") { it.nameHe } + ", אבל הקישור שייך לגוף אחר: " + official.nameHe), official.id)
            if (!official.verified)
                return LinkReport(url, host, Verdict.CANT_VERIFY, listOf("הכתובת נראית כמו האתר של ${official.nameHe}, אבל הכתובת הרשמית עוד לא נבדקה אצלנו"), official.id)
            return LinkReport(url, host, Verdict.MATCHES_OFFICIAL, listOf("הכתובת תואמת לאתר הרשמי של ${official.nameHe}"), official.id)
        }
        if (!userinfo) for (o in orgs) if (o.unconfirmedDomains.any { host == it || host.endsWith(".$it") })
            return LinkReport(url, host, Verdict.CANT_VERIFY, reasons + "הכתובת נראית קשורה ל${o.nameHe}, אבל עוד לא אימתנו אותה", o.id)
        if (host in shorteners || registrable(host) in shorteners) {
            if (claimed.isNotEmpty()) // speaks as an organization yet hides where the link goes: not how a real sender behaves
                return LinkReport(url, host, Verdict.DONT_CLICK, reasons + ("ההודעה מציגה את עצמה כ" + claimed.joinToString(", ") { it.nameHe } + ", אבל הקישור קצר ומסתיר לאן הוא מוביל"), shortener = true)
            return LinkReport(url, host, Verdict.CANT_VERIFY, reasons + "זה קישור קצר, ואי אפשר לראות לאן הוא באמת מוביל", shortener = true)
        }
        if (registrable(host) in common && !userinfo && lookalikeOf(host) == null)
            return LinkReport(url, host, Verdict.CANT_VERIFY, reasons + "זה קישור לאתר מוכר, לא לאתר של הגוף שהוזכר בהודעה, ולכן לא בדקנו אותו")
        val look = lookalikeOf(host)
        val punycode = host.split(".").any { it.startsWith("xn--") } || host.any { it.code > 127 }
        if (punycode) reasons.add("בכתובת יש תווים מוסווים שנראים כמו אותיות רגילות")
        if (look != null) {
            reasons.add("הכתובת מנסה לחקות את ${look.nameHe} אבל היא לא האתר שלהם")
            return LinkReport(url, host, Verdict.DONT_CLICK, reasons, look.id)
        }
        if (claimed.isNotEmpty()) {
            reasons.add("ההודעה מציגה את עצמה כ${claimed.joinToString(", ") { it.nameHe }}, אבל הקישור פותח לאתר אחר")
            return LinkReport(url, host, Verdict.DONT_CLICK, reasons)
        }
        if (punycode || userinfo) return LinkReport(url, host, Verdict.DONT_CLICK, reasons)
        if (host.substringAfterLast('.') in badTlds) reasons.add("הכתובת נגמרת בסיומת שנפוצה בהונאות")
        reasons.add("לא זיהינו מי שלח את ההודעה")
        return LinkReport(url, host, Verdict.CANT_VERIFY, reasons)
    }

    fun check(rawText: String): CheckResult {
        val hidden = URL_RE.findAll(pre(rawText)).map { it.value }.filter { INVISIBLE.containsMatchIn(it) }.toList()
        var text = prepare(rawText)
        val tooLong = text.length > MAX_CHARS
        if (tooLong) text = text.substring(0, MAX_CHARS)
        val urls = extractUrls(text)
        val claimed = claimedOrgs(text)
        val leftover = URL_RE.replace(text, " ").trim(' ', '\n', '\t', '.', ',', ':', ';', '-')
        val linkOnly = urls.isNotEmpty() && leftover.length <= 3
        val sigIds0 = signals.filter { it.rx.containsMatchIn(URL_RE.replace(normalize(text), " ").lowercase()) }.map { it.id }.toSet()
        val linkClaimed = if (presentsAsSender(text, claimed, sigIds0)) claimed else emptyList()
        val reports = urls.map { analyzeLink(it, linkClaimed, linkOnly) }.toMutableList()
        for (h in hidden) // invisible characters inside an address: prepare() removed them, but a real address never has them
            reports.add(LinkReport(h, parseHost(INVISIBLE.replace(h, "")).first, Verdict.DONT_CLICK, listOf("בכתובת יש תווים בלתי נראים שמסתירים לאן הקישור באמת פותח")))
        val body = URL_RE.replace(normalize(text), " ").lowercase()
        val badTld = reports.any { it.host.isNotEmpty() && it.host.substringAfterLast('.') in badTlds }
        val sigs = signals.filter { it.rx.containsMatchIn(body) }
        val ids = sigs.map { it.id }.toSet()
        val pressure = sigs.filter { it.kind == "pressure" }.map { it.id }.toSet()
        val phone = PHONE_RE.containsMatchIn(text)
        var score = sigs.sumOf { it.weight } + if (phone && claimed.isNotEmpty()) 1 else 0
        if ("family" in ids && ids.none { it in setOf("family_intro", "urgency", "threat") }) score -= 1 + (if ("payment" in ids) 1 else 0) // a request alone is not enough
        val applicable = urls.isNotEmpty() || claimed.isNotEmpty() || score >= 3
        var verdict = when {
            reports.any { it.verdict == Verdict.DONT_CLICK } -> Verdict.DONT_CLICK
            reports.isNotEmpty() && reports.all { it.verdict == Verdict.MATCHES_OFFICIAL } -> Verdict.MATCHES_OFFICIAL
            else -> Verdict.CANT_VERIFY
        }
        val reasons = mutableListOf<String>()
        var downgraded = false
        // A matching link is not enough when the message also pressures, asks for secrets or for a call.
        if (verdict == Verdict.MATCHES_OFFICIAL) {
            if (phone) {
                verdict = Verdict.CANT_VERIFY; downgraded = true
                reasons.add("ההודעה מבקשת גם להתקשר למספר טלפון, וזה לא משהו שאנחנו יכולים לבדוק")
            }
            if (AMOUNT_RE.containsMatchIn(URL_RE.replace(text, " "))) {
                verdict = Verdict.CANT_VERIFY; downgraded = true
                reasons.add("הכתובת תואמת, אבל ההודעה מזכירה סכום כסף. גופים רשמיים לא מבקשים תשלום ולא מבטיחים כסף בהודעה")
            }
            if (ids.any { it in setOf("credentials", "install", "payment", "prize", "family", "threat") } || pressure.size >= 2) {
                verdict = Verdict.CANT_VERIFY; downgraded = true
                reasons.add("הכתובת תואמת, אבל ההודעה מלחיצה או מבקשת פרטים. גופים רשמיים לא עושים את זה בהודעה")
            }
        }
        if (tooLong) {
            if (verdict == Verdict.MATCHES_OFFICIAL) { verdict = Verdict.CANT_VERIFY; downgraded = true }
            reasons.add("ההודעה ארוכה מאוד, ובדקנו רק את תחילתה")
        }
        // An unverifiable link plus a pushy message is treated as a scam.
        if (verdict == Verdict.CANT_VERIFY && urls.isNotEmpty() && (score >= 3 || (score >= 2 && badTld)) && !downgraded) verdict = Verdict.DONT_CLICK
        // A request to pay behind a link whose destination is hidden (a short link) is the classic customs-fee scam.
        if (verdict == Verdict.CANT_VERIFY && "payment" in ids && !downgraded &&
            reports.any { it.host.isNotEmpty() && (it.host in shorteners || registrable(it.host) in shorteners) }) {
            verdict = Verdict.DONT_CLICK
            reasons.add("ההודעה מבקשת תשלום דרך קישור קצר שמסתיר לאן הוא מוביל")
        }
        // No link at all: judge by what the message asks for.
        if (urls.isEmpty()) {
            if (score >= 3) verdict = Verdict.DONT_CLICK
            else if (applicable || claimed.isNotEmpty()) verdict = Verdict.CANT_VERIFY
        }
        for (why in reports.flatMap { it.reasons }) if (why !in reasons) reasons.add(why)
        for (g in sigs) if (g.he !in reasons && g.id != "payment") reasons.add(g.he)
        if ("payment" in ids && verdict != Verdict.MATCHES_OFFICIAL) reasons.add(sigs.first { it.id == "payment" }.he)
        if (phone && claimed.isNotEmpty() && urls.isEmpty()) reasons.add("ההודעה מבקשת להתקשר למספר טלפון, וזה לא משהו שאנחנו יכולים לבדוק")
        if (urls.isEmpty() && claimed.isNotEmpty())
            reasons.add("ההודעה מציגה את עצמה כמגיעה מ" + claimed.joinToString(", ") { it.nameHe } + " אבל אין בה קישור שאפשר לבדוק")
        if (!applicable) reasons.add("אין בהודעה קישור, גוף מוכר או בקשה חשודה")
        var (headline, advice) = when {
            verdict == Verdict.DONT_CLICK && urls.isNotEmpty() ->
                "אל תלחצו על הקישור" to "אל תמסרו פרטים ואל תשלמו דרך ההודעה. אם זה נוגע לכם, פתחו בעצמכם את האפליקציה או האתר הרשמי."
            verdict == Verdict.DONT_CLICK && "family" in ids ->
                "אל תעבירו כסף. ייתכן שזה לא מי שחשבתם" to "התקשרו אליו במספר שאתם מכירים, לפני שאתם מעבירים כסף."
            verdict == Verdict.DONT_CLICK ->
                "אל תענו ואל תשלמו" to "אל תמסרו פרטים ואל תענו להודעה. אם זה נוגע לכם, פנו בעצמכם דרך האתר, האפליקציה או הטלפון הרשמיים."
            verdict == Verdict.MATCHES_OFFICIAL ->
                "הכתובת היא של האתר הרשמי, אבל זה לא אישור להודעה" to "זה לא אומר שההודעה בטוחה. הדרך המומלצת היא לפתוח את האפליקציה או האתר הרשמי בעצמכם ולא דרך ההודעה."
            else -> (if (urls.isNotEmpty()) "לא הצלחנו לבדוק. אל תלחצו ושאלו מישהו מהמשפחה"
                     else "לא הצלחנו לבדוק. אל תפעלו לפי ההודעה ושאלו מישהו מהמשפחה") to
                "אם ההודעה נוגעת לכם, פתחו בעצמכם את האפליקציה או האתר הרשמי, או התקשרו למוקד הרשמי."
        }
        var unsupported = false
        if (!applicable) {
            headline = "לא הצלחנו לבדוק. אין בהודעה קישור או בקשה, וזה לא אישור"
            advice = "אין בהודעה קישור או בקשה שאפשר לבדוק. זה לא אומר שההודעה בטוחה. אם משהו מרגיש לא בסדר, שאלו מישהו מהמשפחה."
            reasons.removeAll { it.startsWith("אין בהודעה") }
            val letters = text.count { Character.isLetter(it) }
            val foreign = text.count { it in '\u0400'..'\u04FF' || it in '\u0600'..'\u06FF' }
            if (letters >= 12 && foreign.toDouble() / letters >= 0.3) {
                unsupported = true
                headline = "שומר בודק רק הודעות בעברית ובאנגלית"
                advice = "לא בדקנו את ההודעה הזאת, וזה לא אומר שהיא בטוחה. אם היא מבקשת כסף, סיסמה, קוד או שתתקשרו למישהו, אל תפעלו לפי ההודעה ושאלו מישהו מהמשפחה."
                reasons.add("ההודעה כתובה בשפה ששומר עוד לא קורא")
            }
        }
        if (urls.isEmpty() && claimed.isNotEmpty() && applicable && ids.none { it in NOT_CODE } && CODE_NUM.containsMatchIn(text) && CODE_WARN.containsMatchIn(text)) {
            headline = "זו הודעה עם קוד. אל תמסרו את הקוד לאף אחד"
            advice = "אם לא ביקשתם את הקוד, אל תעשו כלום. אם משהו מדאיג אתכם, התקשרו לבנק במספר הרשמי."
            reasons.clear(); reasons.add("זו נראית הודעת קוד רגילה, וההודעה עצמה מזהירה לא למסור אותו")
        }
        val certain = verdict == Verdict.DONT_CLICK && (reports.any { it.verdict == Verdict.DONT_CLICK } || score >= 4)
        val orgForQuestion = claimed.firstOrNull() ?: reports.firstNotNullOfOrNull { r -> orgs.firstOrNull { it.id == r.orgId } }
        return CheckResult(verdict, headline, advice, reasons, claimed.map { it.id }, reports, claimed.firstOrNull()?.officialUrl, applicable,
            certain, unsupported, orgForQuestion?.contextHe.orEmpty(), ids.toList())
    }

    companion object {
        /** Same semantics as Python's re on str: case-insensitive, and \w \b \d \s are Unicode-aware (matters for Hebrew). */
        fun unicodeRegex(p: String, ignoreCase: Boolean = true): Regex =
            Pattern.compile(p, (if (ignoreCase) Pattern.CASE_INSENSITIVE or Pattern.UNICODE_CASE else 0) or UNICODE_CLASSES).toRegex()

        /** Pattern.UNICODE_CHARACTER_CLASS exists as a constant on Android but compiling with it throws ("Unsupported flags: 256"),
         *  because Android's regex is ICU-backed and already Unicode-aware. So try it once and fall back to 0 if it is refused. */
        private val UNICODE_CLASSES: Int = try {
            val f = Pattern::class.java.getField("UNICODE_CHARACTER_CLASS").getInt(null)
            Pattern.compile("a", f); f
        } catch (e: Throwable) { 0 }

        // A Hebrew letter glued to an address must not hide it, but a letter of another script (Cyrillic "а" for "a") is part of the host.
        private val URL_RE = unicodeRegex(
            """(?:https?://|www\.)[^\s<>"'־״]+|(?<![-_@.])(?<![^\s!-,./:-@\[-^`{-~_א-ת־״])[^\s!-,./:-@\[-^`{-~_א-ת־״]+(?:\.[^\s!-,./:-@\[-^`{-~_א-ת־״]+)*\.[a-z]{2,24}(?:/[^\s<>"']*)?(?![a-z0-9_-])(?!\.[a-z0-9])""",
        )
        private val PHONE_RE = unicodeRegex(
            """(?<![\d*])0(?:5\d|[2-489]|7\d)[-\s]?\d{3}[-\s]?\d{4}(?!\d)""" +
            """|(?<![\d*])(?:\+|00)?972[-\s]?\(?0?\)?[-\s]?(?:5\d|[2-489]|7\d)[-\s]?\d{3}[-\s]?\d{4}(?!\d)""" +
            """|(?<![\w*])\*\d{3,5}(?![\d*])""" +
            """|(?<!\d)1[-\s]?(?:700|800|801|900)[-\s]?\d{3}[-\s]?\d{3}(?!\d)""", ignoreCase = false)
        private val INVISIBLE = Regex("[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
        private val FILE_EXT = setOf("pdf", "js", "jpg", "jpeg", "png", "gif", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "csv", "mp3", "mp4", "java", "json", "xml", "css", "svg", "heic", "html", "htm", "yml", "yaml", "log", "rtf", "odt", "ods")
        // Real country domains that are also common file extensions: a bare "notes.md" is a file unless it has a path or imitates a known brand.
        private val FILE_EXT_AMBIGUOUS = setOf("md", "py", "sh", "kt", "rs", "zip")
        private val HONORIFIC = setOf("mr", "mrs", "ms", "dr", "prof", "st", "vs", "no", "etc")
        private val COMMON_TLD = setOf("com", "net", "org", "il", "info", "co", "io", "me")
        // A sum of money in shekels: an official match is not enough when the message also talks about money.
        private val AMOUNT_RE = Regex("""\d[\d.,]*\s?(?:ש"ח|שח|ש״ח|₪|שקל(?:ים)?)|₪\s?\d|\b(?:nis|ils)\s?\d""", RegexOption.IGNORE_CASE)
        private val NOT_CODE = setOf("credentials", "family", "payment", "install", "prize", "threat")
        private val CODE_NUM = unicodeRegex("""(?:קוד|סיסמ)[^.\n]{0,25}\d{4,8}|\d{4,8}[^.\n]{0,20}(?:קוד|סיסמ)""", ignoreCase = false)
        private val CODE_WARN = unicodeRegex("""אל (?:ת)?(?:מסור|שתף|שלח|גל|ספר|תגיד)|לעולם|לא (?:מבקש|נבקש)""", ignoreCase = false)

        /** Undo tricks that hide an address: invisible direction marks, "hxxps" and "[.]" defanging. */
        fun pre(text: String): String {
            // Fullwidth and math-alphabet letters become ordinary letters, one code point at a time so the "…" of a cut preview stays one character.
            val sb = StringBuilder(text.length)
            var i = 0
            while (i < text.length) {
                val cp = text.codePointAt(i); val n = Character.charCount(cp)
                val ch = text.substring(i, i + n)
                sb.append(if (cp == 0x2026) ch else java.text.Normalizer.normalize(ch, java.text.Normalizer.Form.NFKC))
                i += n
            }
            return sb.toString()
        }

        fun prepare(text: String): String =
            CONTROL.replace(INVISIBLE.replace(pre(text), ""), "").replace("\u3002", ".").replace("\uff61", ".")
                .replace(Regex("hxxp", RegexOption.IGNORE_CASE), "http").replace(Regex("""\[\.\]|\(\.\)|\{\.\}"""), ".")
                .let { DEFANG_DOT.replace(it, ".") } // "evil dot top", "evil (dot) top"
        private val CONTROL = Regex("[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]")
        const val MAX_CHARS = 20000 // longer messages are cut for analysis and never reach "matches official"
        private val REDIRECT_TAIL = Regex("(?:https?:)?//|https?%3a|%2f%2f|%5c%5c", RegexOption.IGNORE_CASE)
        // "?next=evil.test": a parameter that names a destination and holds a bare address
        private val REDIRECT_PARAM = Regex("[?&;#](?:[a-z0-9_.-]*(?:url|uri|redirect|redir|next|return|goto|dest|target|link|continue|forward)[a-z0-9_.-]*|u|q|r|l|to|go|out|ref|site|host|domain)=([a-z0-9-]+(?:\\.[a-z0-9-]+)*\\.([a-z]{2,24}))(?=[/?&#;]|$)", RegexOption.IGNORE_CASE)

        /** Percent-decode up to three times, so that %253A%252F%252F (double encoding) is seen as ://. */
        private fun unquoteDeep(input: String): String {
            var s = input
            repeat(3) {
                val t = Regex("%([0-9a-fA-F]{2})").replace(s) { m -> m.groupValues[1].toInt(16).toChar().toString() }
                if (t == s) return s
                s = t
            }
            return s
        }

        private val REDIRECT_HOST = Regex("""(?:https?:)?(?://|\\\\)([^/\\?#&\s;]+)""", RegexOption.IGNORE_CASE)

        /** The host a redirect inside the link points to, or "" when it cannot be read. */
        fun redirectTarget(tail: String): String {
            val d = unquoteDeep(tail)
            REDIRECT_HOST.find(d)?.let { m ->
                val h = m.groupValues[1].lowercase().substringAfterLast('@').substringBefore(':').trim('.')
                return if ('.' in h) h else ""
            }
            val m = REDIRECT_PARAM.find(d) ?: return ""
            return if (m.groupValues[2].lowercase() !in FILE_EXT) m.groupValues[1].lowercase() else ""
        }

        private fun redirects(tail: String): Boolean {
            val d = unquoteDeep(tail)
            if (REDIRECT_TAIL.containsMatchIn(tail) || REDIRECT_TAIL.containsMatchIn(d)) return true
            val m = REDIRECT_PARAM.find(d) ?: return false
            return m.groupValues[2].lowercase() !in FILE_EXT
        }
        private val IP_RE = Regex("""^\d{1,3}(\.\d{1,3}){3}$""")
        private val TRAILING = charArrayOf('.', ',', ';', ':', '!', '?', ')', ']', '}', '״', '"', '\'')
        private val SECOND_LEVEL = setOf("co.il", "org.il", "gov.il", "muni.il", "ac.il", "net.il", "k12.il")

        private fun afterScheme(url: String) = url.replace('\\', '/').replace(Regex("^[a-zA-Z][a-zA-Z0-9+.-]*://"), "")

        /** The path as a browser would resolve it: %2e %2f %5c decoded, "." and ".." segments removed, repeated slashes merged. */
        fun parsePath(url: String): String {
            val u = afterScheme(url)
            val end = u.indexOfFirst { it == '/' || it == '?' || it == '#' }
            if (end < 0 || u[end] != '/') return "/"
            val raw = u.substring(end).substringBefore('?').substringBefore('#')
            val path = Regex("%(2e|2f|5c)", RegexOption.IGNORE_CASE).replace(raw) { m -> if (m.groupValues[1].lowercase() == "2e") "." else "/" }
            val out = mutableListOf<String>()
            for (seg in path.replace('\\', '/').split('/')) {
                if (seg == "..") { if (out.isNotEmpty()) out.removeAt(out.size - 1) } else if (seg != "" && seg != ".") out.add(seg)
            }
            return "/" + out.joinToString("/")
        }

        /** Everything from the first ? or # on (query and fragment). */
        fun parseTail(url: String): String {
            val u = afterScheme(url)
            val i = u.indexOfFirst { it == '?' || it == '#' }
            return if (i >= 0) u.substring(i) else ""
        }

        /** A brand token counts only if it starts a dot/hyphen-separated part of the host. */
        fun tokenHit(host: String, tokens: List<String>): Boolean {
            val segs = host.split('.', '-')
            val collapsed = segs.joinToString("")
            val starts = HashSet<Int>()
            var pos = 0
            for (s in segs) { starts.add(pos); pos += s.length }
            for (t in tokens) {
                var i = collapsed.indexOf(t)
                while (i != -1) { if (i in starts) return true; i = collapsed.indexOf(t, i + 1) }
            }
            return false
        }

        fun registrable(host: String): String {
            val l = host.split(".")
            if (l.size >= 3 && l.takeLast(2).joinToString(".") in SECOND_LEVEL) return l.takeLast(3).joinToString(".")
            return if (l.size >= 2) l.takeLast(2).joinToString(".") else host
        }

        /** Returns (host the browser would really visit, whether the URL contains user:pass@ tricks). */
        fun parseHost(url: String): Pair<String, Boolean> {
            val u = url.replace('\\', '/').replace(Regex("^[a-zA-Z][a-zA-Z0-9+.-]*://"), "")
            val end = u.indexOfFirst { it == '/' || it == '?' || it == '#' }
            var netloc = if (end >= 0) u.substring(0, end) else u
            val userinfo = netloc.contains('@')
            if (userinfo) netloc = netloc.substringAfterLast('@')
            if (netloc.startsWith("[") && !netloc.contains(']')) return "" to userinfo // an unbalanced bracket: the address cannot be read
            netloc = if (netloc.startsWith("[")) netloc.removePrefix("[").substringBefore(']') else netloc.substringBefore(':')
            return netloc.trimEnd('.').lowercase() to userinfo
        }

        fun levenshtein(a: String, b: String): Int {
            var prev = IntArray(b.length + 1) { it }
            for (i in 1..a.length) {
                val cur = IntArray(b.length + 1)
                cur[0] = i
                for (j in 1..b.length)
                    cur[j] = minOf(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + if (a[i - 1] != b[j - 1]) 1 else 0)
                prev = cur
            }
            return prev[b.length]
        }
    }
}


private const val TLDS = "com|net|org|info|biz|xyz|top|online|site|shop|store|live|link|click|vip|icu|buzz|cfd|sbs|club|app|cyou|rest|ink|co|il|me|io|ru|cc"
private val DEFANG_DOT = Regex("(?<=[a-z0-9-]{4})(?:\\s*[(\\[{]\\s*(?:dot|נקודה)\\s*[)\\]}]\\s*|\\s+(?:dot|נקודה)\\s+)(?=(?:$TLDS)(?![a-z0-9]))", RegexOption.IGNORE_CASE)
private val LEET_TOKEN = Regex("(?<![A-Za-z0-9])[A-Za-z0-9]{3,}(?![A-Za-z0-9])")

private fun unleet(t: String): String =
    if (t.count { it.isLetter() } >= 2 && t.any { it in "01345" })
        t.map { when (it) { '0' -> 'o'; '1' -> 'i'; '3' -> 'e'; '4' -> 'a'; '5' -> 's'; else -> it } }.joinToString("") else t

private val OBFUSCATION = Regex("(?<=[א-ת])[.\\-_*·\\u200b-\\u200f\\u05b0-\\u05c7](?=[א-ת])")

private val SPREAD = ShomerEngine.unicodeRegex("""(?<![^\W\d_])(?:[^\W\d_] ){2,}[^\W\d_](?![^\W\d_])""", ignoreCase = false)

/** Undo common obfuscation: dots, dashes, zero-width characters or niqqud between Hebrew letters, and letters spread out with spaces. */
fun normalize(text: String): String =
    SPREAD.replace(LEET_TOKEN.replace(OBFUSCATION.replace(text, "")) { unleet(it.value) }) { it.value.replace(" ", "") }
