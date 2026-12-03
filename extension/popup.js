const ORG = "israel_post";
const rule = RULES[ORG];
const res = document.getElementById("res");
const LABEL = {found: "נמצא באזור האישי", unknown: "לא הצלחנו לדעת"};
document.getElementById("open").onclick = () => chrome.tabs.create({url: rule.url});
document.getElementById("read").onclick = async () => {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  let host = "", proto = "";
  try { const u = new URL(tab.url); host = u.hostname; proto = u.protocol; } catch (e) { /* no address (for example a browser page): treated as not official */ }
  // Only ever read a page on the verified official domain, over https.
  if (proto !== "https:" || !(host === "israelpost.co.il" || host.endsWith(".israelpost.co.il"))) {
    res.textContent = "העמוד הפתוח הוא לא האתר הרשמי, אז לא קראתי אותו."; return;
  }
  const [{result}] = await chrome.scripting.executeScript({target: {tabId: tab.id}, func: () => document.body.innerText});
  const r = readPage(result, rule);
  res.textContent = LABEL[r.status] + ". " + r.why + " הבדיקה הזאת לא אומרת שההודעה בטוחה.";
};
