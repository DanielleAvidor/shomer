const ORG = "israel_post";
const rule = RULES[ORG];
const res = document.getElementById("res");
const LABEL = {found: "נמצא באזור האישי", unknown: "לא הצלחנו לדעת"};
document.getElementById("open").onclick = () => chrome.tabs.create({url: rule.url});
document.getElementById("read").onclick = async () => {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  const host = new URL(tab.url).hostname;
  // Only ever read a page on the verified official domain.
  if (!(host === "israelpost.co.il" || host.endsWith(".israelpost.co.il"))) {
    res.textContent = "העמוד הפתוח הוא לא האתר הרשמי, אז לא קראתי אותו."; return;
  }
  const [{result}] = await chrome.scripting.executeScript({target: {tabId: tab.id}, func: () => document.body.innerText});
  const r = readPage(result, rule);
  res.textContent = LABEL[r.status] + ". " + r.why + " הבדיקה הזאת לא אומרת שההודעה בטוחה.";
};
