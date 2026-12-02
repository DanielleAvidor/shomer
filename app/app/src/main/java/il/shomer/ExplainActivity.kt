package il.shomer

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.View
import android.widget.LinearLayout
import android.widget.ScrollView
import androidx.appcompat.app.AppCompatActivity

/** The full explanation of one alert. It opens from the Shomer notification, from the list on the home screen, and from a manual check. */
class ExplainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        title = "שומר"
        val headline = intent.getStringExtra(HEADLINE).orEmpty()
        val advice = intent.getStringExtra(ADVICE).orEmpty()
        val reasons = intent.getStringArrayExtra(REASONS)?.toList().orEmpty()
        val url = intent.getStringExtra(URL).orEmpty()
        val verdict = intent.getStringExtra(VERDICT).orEmpty()
        val hasLink = intent.getBooleanExtra(HAS_LINK, false)
        val contextQuestion = intent.getStringExtra(CONTEXT).orEmpty()
        val (fg, bg) = when (verdict) {
            Verdict.DONT_CLICK.key -> Ui.RED to Ui.RED_BG
            Verdict.MATCHES_OFFICIAL.key -> Ui.INDIGO to Ui.INDIGO_BG
            else -> Ui.BRONZE to Ui.BRONZE_BG
        }
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_RTL; setBackgroundColor(Ui.PAPER)
            val p = Ui.dp(context, 20); setPadding(p, p, p, p)
        }
        col.addView(Ui.card(this, bg, fg, 3).apply { addView(Ui.text(context, headline, 30f, true, fg)) }, Ui.lp(this))
        col.addView(Ui.text(this, advice, 19f, true), Ui.lp(this, 16))
        if (url.isNotBlank()) col.addView(Ui.button(this, "לפתוח את האתר הרשמי") { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }, Ui.lp(this, 16))
        val contactName = FamilyContact.name(this)
        val sendLabel = if (FamilyContact.hasNumber(this)) "שליחת הודעה מוכנה ל" + contactName.ifBlank { "בן המשפחה" } else "לשלוח לבן משפחה"
        col.addView(Ui.button(this, sendLabel, "ghost") {
            val share = "בדקתי הודעה עם שומר. התוצאה: $headline. אפשר להסתכל על זה יחד?"
            val chooser = Intent.createChooser(Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, share) }, null)
            val sms = FamilyContact.smsIntent(this, share)
            try { startActivity(sms ?: chooser) } catch (e: Exception) { startActivity(chooser) }
        }, Ui.lp(this, 10))
        if (contextQuestion.isNotBlank()) {
            val answer = Ui.text(this, "", 16f, false, Ui.SOFT)
            val step2 = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; visibility = View.GONE }
            val chkAnswer = Ui.text(this, "", 16f, false, Ui.SOFT)
            step2.addView(Ui.text(this, "עכשיו בדקו בעצמכם, בלי לעבור דרך ההודעה: פתחו את האפליקציה או האתר הרשמי של הגוף ששלח. יש שם משהו פתוח שקשור להודעה?", 17f, true), Ui.lp(this, 14))
            val chkRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            chkRow.addView(Ui.button(this, "כן, יש", "ghost") { chkAnswer.text = "עדיין אל תלחצו על הקישור בהודעה. את העניין אפשר לסגור ישירות באתר או באפליקציה הרשמיים. זה לא אישור להודעה עצמה." }, LinearLayout.LayoutParams(0, -2, 1f))
            chkRow.addView(Ui.button(this, "לא, אין", "ghost") { chkAnswer.text = "זה סימן חזק שההודעה לא אמיתית או לא נוגעת אליכם. אל תלחצו ואל תענו, ואפשר לדווח למוקד הסייבר הלאומי בטלפון 119." }, LinearLayout.LayoutParams(0, -2, 1f))
            step2.addView(chkRow, Ui.lp(this, 10))
            step2.addView(chkAnswer, Ui.lp(this, 8))
            val ctx = Ui.card(this).apply {
                addView(Ui.text(context, "שאלה שעוזרת להחליט", 18f, true))
                addView(Ui.text(context, contextQuestion, 17f, true), Ui.lp(context, 6))
                val row = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
                row.addView(Ui.button(context, "כן", "ghost") { answer.text = "גם אם ציפיתם לזה, היכנסו דרך האתר או האפליקציה הרשמיים ולא דרך ההודעה."; step2.visibility = View.VISIBLE }, LinearLayout.LayoutParams(0, -2, 1f))
                row.addView(Ui.button(context, "לא", "ghost") { answer.text = "אם לא ציפיתם לזה, זו עוד סיבה לא ללחוץ. היכנסו רק דרך האתר או האפליקציה הרשמיים."; step2.visibility = View.VISIBLE }, LinearLayout.LayoutParams(0, -2, 1f))
                addView(row, Ui.lp(context, 10))
                addView(answer, Ui.lp(context, 8))
                addView(step2)
            }
            col.addView(ctx, Ui.lp(this, 16))
        }
        if (hasLink && verdict != Verdict.MATCHES_OFFICIAL.key) {
            val clicked = Ui.card(this).apply {
                addView(Ui.text(context, "כבר לחצתי על הקישור", 18f, true))
                for (line in listOf(
                    "אל תכניסו שום פרט נוסף",
                    "אם הזנתם פרטי כרטיס אשראי, התקשרו מיד לחברת האשראי וחסמו את הכרטיס",
                    "אם הזנתם סיסמה, החליפו אותה עכשיו, וגם בכל מקום שבו השתמשתם באותה סיסמה",
                    "ספרו למשפחה, ודווחו למוקד הסייבר הלאומי בטלפון 119",
                )) addView(Ui.text(context, "• $line", 16f, false, Ui.SOFT), Ui.lp(context, 6))
            }
            col.addView(clicked, Ui.lp(this, 16))
        }
        if (reasons.isNotEmpty()) {
            val why = Ui.card(this).apply {
                addView(Ui.text(context, "למה", 18f, true))
                for (r in reasons) addView(Ui.text(context, "• $r", 16f, false, Ui.SOFT), Ui.lp(context, 6))
            }
            col.addView(why, Ui.lp(this, 16))
        }
        col.addView(Ui.button(this, "חזרה", "ghost") { finish() }, Ui.lp(this, 16))
        setContentView(ScrollView(this).apply { setBackgroundColor(Ui.PAPER); addView(col) })
    }

    companion object {
        private const val HEADLINE = "headline"; private const val ADVICE = "advice"; private const val REASONS = "reasons"
        private const val URL = "url"; private const val VERDICT = "verdict"
        private const val HAS_LINK = "has_link"; private const val CONTEXT = "context"

        fun intentFor(c: Context, r: CheckResult) = Intent(c, ExplainActivity::class.java)
            .putExtra(HEADLINE, r.headline).putExtra(ADVICE, r.advice).putExtra(REASONS, r.reasons.take(4).toTypedArray())
            .putExtra(URL, r.officialUrl ?: "").putExtra(VERDICT, r.verdict.key)
            .putExtra(HAS_LINK, r.links.isNotEmpty()).putExtra(CONTEXT, r.contextQuestion)

        fun intentFor(c: Context, e: History.Entry) = Intent(c, ExplainActivity::class.java)
            .putExtra(HEADLINE, e.headline).putExtra(ADVICE, e.advice).putExtra(REASONS, e.reasons.toTypedArray())
            .putExtra(URL, e.officialUrl).putExtra(VERDICT, e.verdict)
            .putExtra(HAS_LINK, e.hasLink).putExtra(CONTEXT, e.contextQuestion)
    }
}
