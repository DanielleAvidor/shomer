package il.shomer

import android.content.Context
import android.content.Intent
import android.net.Uri

/** An Israeli mobile number as "+9725XXXXXXXX", or null if the text does not look like one. */
fun normalizeIsraeliMobile(raw: String): String? {
    val d = raw.filter { it.isDigit() }
    return when {
        Regex("^05\\d{8}$").matches(d) -> "+972" + d.substring(1)
        Regex("^9725\\d{8}$").matches(d) -> "+$d"
        else -> null
    }
}

/**
 * The family member the person chose to send ready-made messages to. Stored only on this phone, never sent to a server.
 * There is no automatic link between two phones: the message goes out only when the person presses send in the SMS app.
 */
object FamilyContact {
    private const val PREFS = "shomer"
    private const val NAME = "contact_name"
    private const val PHONE = "contact_phone"

    fun name(c: Context): String = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(NAME, "").orEmpty()
    fun phone(c: Context): String = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(PHONE, "").orEmpty()

    fun save(c: Context, name: String, phone: String) {
        c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(NAME, name.trim().take(40)).putString(PHONE, phone.trim()).apply()
    }

    fun hasNumber(c: Context): Boolean = normalizeIsraeliMobile(phone(c)) != null

    /** An SMS to the saved contact with the message already written, or null when no valid number is saved. */
    fun smsIntent(c: Context, text: String): Intent? {
        val num = normalizeIsraeliMobile(phone(c)) ?: return null
        return Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:$num")).putExtra("sms_body", text)
    }
}
