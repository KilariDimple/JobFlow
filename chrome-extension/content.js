/**
 * Field selector map: each entry has candidate selectors (name/id/placeholder/aria-label patterns)
 * to try when looking for an input field on an ATS form.
 *
 * To add support for a new site, inspect the form fields and add their
 * name/id/placeholder values to the relevant entry here.
 */
const FIELD_MAP = [
  // ── Personal ──────────────────────────────────────────────────────────────
  {
    key: "full_name",
    selectors: [
      '[name="full_name"]', '[name="name"]', '[name="fullName"]',
      '[id="input-name"]', '[id="full-name"]',
      '[placeholder*="full name" i]', '[placeholder*="your name" i]',
      '[aria-label*="full name" i]',
      // Workday
      '[data-automation-id="legalNameSection_firstName"]',
      '[data-automation-id="legalNameSection_lastName"]',
    ],
    splitName: true,   // if true, split value into first + last for paired fields
  },
  {
    key: "first_name",
    selectors: [
      '[name="first_name"]', '[name="firstName"]', '[name="first-name"]',
      '[id="first-name"]', '[id="firstName"]',
      '[placeholder*="first name" i]',
      '[aria-label*="first name" i]',
      '[data-automation-id="legalNameSection_firstName"]',
    ],
    splitPart: "first",
  },
  {
    key: "last_name",
    selectors: [
      '[name="last_name"]', '[name="lastName"]', '[name="last-name"]',
      '[id="last-name"]', '[id="lastName"]',
      '[placeholder*="last name" i]',
      '[aria-label*="last name" i]',
      '[data-automation-id="legalNameSection_lastName"]',
    ],
    splitPart: "last",
  },
  {
    key: "email",
    selectors: [
      '[name="email"]', '[name="email_address"]', '[type="email"]',
      '[id="email"]', '[placeholder*="email" i]',
      '[aria-label*="email" i]',
      '[data-automation-id="email"]',
    ],
  },
  {
    key: "phone",
    selectors: [
      '[name="phone"]', '[name="phone_number"]', '[type="tel"]',
      '[id="phone"]', '[placeholder*="phone" i]',
      '[aria-label*="phone" i]',
      '[data-automation-id="phone"]',
    ],
  },
  {
    key: "address",
    selectors: [
      '[name="address"]', '[name="street_address"]',
      '[placeholder*="address" i]',
      '[aria-label*="address" i]',
    ],
  },
  // ── Links ─────────────────────────────────────────────────────────────────
  {
    key: "linkedin_url",
    selectors: [
      '[name="linkedin"]', '[name="linkedin_url"]', '[name="linkedinUrl"]',
      '[placeholder*="linkedin" i]',
      '[aria-label*="linkedin" i]',
    ],
  },
  {
    key: "github_url",
    selectors: [
      '[name="github"]', '[name="github_url"]', '[name="githubUrl"]',
      '[placeholder*="github" i]',
      '[aria-label*="github" i]',
    ],
  },
  {
    key: "portfolio_url",
    selectors: [
      '[name="portfolio"]', '[name="website"]', '[name="personal_website"]',
      '[placeholder*="portfolio" i]', '[placeholder*="website" i]',
      '[aria-label*="website" i]', '[aria-label*="portfolio" i]',
    ],
  },
];


function getFieldValue(profile, key, splitPart) {
  const raw = profile[key] || "";
  if (!splitPart) return raw;
  const parts = raw.trim().split(/\s+/);
  if (splitPart === "first") return parts[0] || raw;
  if (splitPart === "last") return parts.length > 1 ? parts.slice(1).join(" ") : "";
  return raw;
}


function fillField(el, value) {
  if (!value) return false;
  const nativeInput = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value") ||
                      Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value");
  if (nativeInput && nativeInput.set) {
    nativeInput.set.call(el, value);
  } else {
    el.value = value;
  }
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}


function autofill(profile) {
  const results = { filled: [], skipped: [], notFound: [] };

  for (const fieldDef of FIELD_MAP) {
    const value = getFieldValue(profile, fieldDef.key, fieldDef.splitPart);
    let found = false;

    for (const selector of fieldDef.selectors) {
      const els = document.querySelectorAll(selector);
      for (const el of els) {
        if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
          const ok = fillField(el, value);
          if (ok) {
            results.filled.push(fieldDef.key);
            found = true;
            break;
          }
        }
      }
      if (found) break;
    }

    if (!found) {
      if (value) {
        results.notFound.push(fieldDef.key);
      } else {
        results.skipped.push(fieldDef.key);
      }
    }
  }

  return results;
}


// Listen for autofill trigger from popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "TRIGGER_AUTOFILL") {
    const { profile } = message;
    const results = autofill(profile);
    sendResponse(results);
    chrome.runtime.sendMessage({ type: "AUTOFILL_DONE", filled: results.filled.length });
  }
});
