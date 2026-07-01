const API_URL = "http://localhost:8000";

async function fetchProfile() {
  try {
    const resp = await fetch(`${API_URL}/profile`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return await resp.json();
  } catch (err) {
    console.error("Failed to fetch profile:", err);
    return null;
  }
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "GET_PROFILE") {
    fetchProfile().then(profile => sendResponse({ profile }));
    return true; // keep channel open for async response
  }

  if (message.type === "AUTOFILL_DONE") {
    chrome.action.setBadgeText({ text: `${message.filled}`, tabId: sender.tab.id });
    chrome.action.setBadgeBackgroundColor({ color: "#2563eb" });
  }
});
