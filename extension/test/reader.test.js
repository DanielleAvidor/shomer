const assert = require("assert");
const {readPage} = require("../reader.js"), {RULES} = require("../rules.js");
const r = RULES.israel_post;
assert.equal(readPage("התחברות לאזור האישי", r).status, "unknown");
assert.equal(readPage("שלום דנית בדרך אליך חבילה", r).status, "found");
const empty = readPage("שלום אין חבילות", r);
assert.equal(empty.status, "unknown");           // empty must never become "not found"/"safe"
assert.ok(!["safe", "notfound"].includes(empty.status));
assert.equal(readPage("", r).status, "unknown");
console.log("reader tests ok");
