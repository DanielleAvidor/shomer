// Read-only page reader. Pure function over page text, so it can be tested without a browser.
// It never clicks, types or submits. It only returns what the page says.
function readPage(text, rule) {
  const t = (text || "").replace(/\s+/g, " ");
  if (rule.loggedOut.some(s => t.includes(s))) return {status: "unknown", why: "לא מחוברים לחשבון באתר הרשמי"};
  if (rule.notComplete && !rule.notComplete.every(s => t.includes(s))) return {status: "unknown", why: "הדף לא נטען עד הסוף"};
  if (rule.found.some(s => t.includes(s))) return {status: "found", why: rule.foundWhy};
  if (rule.empty.some(s => t.includes(s))) return {status: "unknown", why: rule.emptyWhy};
  return {status: "unknown", why: "לא זיהינו את מבנה הדף"};
}
if (typeof module !== "undefined") module.exports = {readPage};
