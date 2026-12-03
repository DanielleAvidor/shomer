// One rule per verified organization. "empty" never means "no package": the site lists only
// items added by tracking number or linked to the phone (Experiment 1), so empty => "could not tell".
const RULES = {
  israel_post: {
    url: "https://israelpost.co.il/",
    loggedOut: ["התחברות", "כניסה לאזור האישי"],
    found: ["החבילות שלי: 1", "בדרך אליך"],
    foundWhy: "יש באזור האישי חבילה פעילה. זה לא אומר שההודעה אמיתית.",
    empty: ["אין חבילות"],
    emptyWhy: "האזור האישי מציג רק חבילות שנוספו לפי מספר מעקב. ריק לא אומר שאין חבילה."
  }
};
if (typeof module !== "undefined") module.exports = {RULES};
