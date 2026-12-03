# Shomer verify-at-source extension (prototype, read-only)
- Reads only the page the person opened and signed in to, and only on the verified official domain.
- Never clicks, types, submits or follows links from messages. No network requests (CSP `connect-src 'none'`).
- Answers: found / could not tell. Never "safe", never "not found" (an empty account list proves nothing).
- Status: logic tested in `test/reader.test.js`; real-site rules for Israel Post are placeholders until tested on a signed-in session.
