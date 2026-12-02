package il.shomer

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class FamilyContactTest {
    @Test
    fun acceptsIsraeliMobileFormats() {
        assertEquals("+972501234567", normalizeIsraeliMobile("050-1234567"))
        assertEquals("+972501234567", normalizeIsraeliMobile("0501234567"))
        assertEquals("+972501234567", normalizeIsraeliMobile("+972 50 123 4567"))
    }

    @Test
    fun rejectsOtherNumbers() {
        assertNull(normalizeIsraeliMobile(""))
        assertNull(normalizeIsraeliMobile("12"))
        assertNull(normalizeIsraeliMobile("03-5551234"))
        assertNull(normalizeIsraeliMobile("+1 415 555 0100"))
    }
}
