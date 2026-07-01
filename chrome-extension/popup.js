let profile = null;

const autofillBtn = document.getElementById("autofill-btn");
const profilePreview = document.getElementById("profile-preview");
const resultsDiv = document.getElementById("results");
const statusDiv = document.getElementById("status");
const errorDiv = document.getElementById("error");

function showError(msg) {
  errorDiv.textContent = msg;
  errorDiv.style.display = "block";
}

function renderProfile(p) {
  if (!p) {
    profilePreview.textContent = "Could not load profile. Is the backend running on localhost:8000?";
    return;
  }
  const name = p.full_name || "(no name set)";
  const email = p.email || "(no email)";
  profilePreview.innerHTML = `<span>${name}</span> · ${email}`;
  autofillBtn.disabled = false;
}

function renderResults(results) {
  const { filled = [], notFound = [] } = results;
  let html = "";

  if (filled.length) {
    filled.forEach(f => {
      html += `<div class="result-row"><span>${f}</span><span class="badge badge-green">Filled</span></div>`;
    });
  }
  if (notFound.length) {
    notFound.forEach(f => {
      html += `<div class="result-row"><span>${f}</span><span class="badge badge-red">Not found</span></div>`;
    });
  }
  if (!filled.length && !notFound.length) {
    html = `<div class="result-row"><span>No matching fields found on this page.</span></div>`;
  }
  resultsDiv.innerHTML = html;
  statusDiv.textContent = `Filled ${filled.length} field(s) · ${notFound.length} not found`;
}

// Load profile on popup open
chrome.runtime.sendMessage({ type: "GET_PROFILE" }, (response) => {
  if (chrome.runtime.lastError) {
    showError("Extension error: " + chrome.runtime.lastError.message);
    return;
  }
  profile = (response || {}).profile;
  renderProfile(profile);
});

// Trigger autofill on button click
autofillBtn.addEventListener("click", () => {
  if (!profile) return;
  autofillBtn.disabled = true;
  statusDiv.textContent = "Filling...";
  resultsDiv.innerHTML = "";

  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (!tabs[0]) return;
    chrome.tabs.sendMessage(tabs[0].id, { type: "TRIGGER_AUTOFILL", profile }, (results) => {
      if (chrome.runtime.lastError) {
        showError("Could not reach page. Reload the page and try again.");
        autofillBtn.disabled = false;
        return;
      }
      renderResults(results || {});
      autofillBtn.disabled = false;
    });
  });
});
