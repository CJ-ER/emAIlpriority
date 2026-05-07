const syncBtn = document.getElementById("syncBtn");
const retrainBtn = document.getElementById("retrainBtn");
const openSettingsBtn = document.getElementById("openSettingsBtn");

const emailList = document.getElementById("emailList");
const statusText = document.getElementById("status");
const contextFilter = document.getElementById("contextFilter");
const listCounter = document.getElementById("listCounter");

const navTotal = document.getElementById("navTotal");
const navHigh = document.getElementById("navHigh");
const navMedium = document.getElementById("navMedium");
const navLow = document.getElementById("navLow");
const navSpam = document.getElementById("navSpam");

const emptyReader = document.getElementById("emptyReader");
const readerContent = document.getElementById("readerContent");
const readerPriority = document.getElementById("readerPriority");
const readerSubject = document.getElementById("readerSubject");
const readerFrom = document.getElementById("readerFrom");
const readerDate = document.getElementById("readerDate");
const readerContexts = document.getElementById("readerContexts");
const readerBody = document.getElementById("readerBody");

const readerReplyBtn = document.getElementById("readerReplyBtn");
const markHighBtn = document.getElementById("markHighBtn");
const markMediumBtn = document.getElementById("markMediumBtn");
const markLowBtn = document.getElementById("markLowBtn");
const markSpamBtn = document.getElementById("markSpamBtn");

const onboarding = document.getElementById("onboarding");
const prevStepBtn = document.getElementById("prevStepBtn");
const nextStepBtn = document.getElementById("nextStepBtn");
const finishOnboardingBtn = document.getElementById("finishOnboardingBtn");

const vipSendersInput = document.getElementById("vipSendersInput");
const highKeywordsInput = document.getElementById("highKeywordsInput");
const lowKeywordsInput = document.getElementById("lowKeywordsInput");
const spamKeywordsInput = document.getElementById("spamKeywordsInput");

const replyModal = document.getElementById("replyModal");
const replySubject = document.getElementById("replySubject");
const replyBody = document.getElementById("replyBody");
const sendReplyBtn = document.getElementById("sendReplyBtn");
const closeReplyBtn = document.getElementById("closeReplyBtn");

let currentPriority = "todas";
let selectedEmail = null;
let currentReplyEmail = null;
let lastEmails = [];
let wizardStep = 1;

const priorityOptions = ["alta", "media", "baja", "spam"];

async function init() {
  setupContextSelectors();
  bindEvents();
  await loadSettings();
  await loadEmails();
}

function bindEvents() {
  syncBtn.addEventListener("click", syncEmails);
  retrainBtn.addEventListener("click", retrainModel);
  openSettingsBtn.addEventListener("click", openOnboarding);
  contextFilter.addEventListener("change", loadEmails);

  readerReplyBtn.addEventListener("click", () => {
    if (selectedEmail) openReply(selectedEmail);
  });

  markHighBtn.addEventListener("click", () => markSelected("alta"));
  markMediumBtn.addEventListener("click", () => markSelected("media"));
  markLowBtn.addEventListener("click", () => markSelected("baja"));
  markSpamBtn.addEventListener("click", () => markSelected("spam"));

  sendReplyBtn.addEventListener("click", sendReply);
  closeReplyBtn.addEventListener("click", closeReply);

  prevStepBtn.addEventListener("click", () => {
    if (wizardStep > 1) {
      wizardStep -= 1;
      renderWizardStep();
    }
  });

  nextStepBtn.addEventListener("click", () => {
    if (wizardStep < 4) {
      wizardStep += 1;
      renderWizardStep();
    }
  });

  finishOnboardingBtn.addEventListener("click", saveOnboarding);

  document.querySelectorAll(".nav-item").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".nav-item").forEach((btn) => btn.classList.remove("active"));
      button.classList.add("active");

      currentPriority = button.dataset.priority;
      selectedEmail = null;
      clearReader();
      loadEmails();
    });
  });
}

function setupContextSelectors() {
  document.querySelectorAll("[data-context]").forEach((select) => {
    priorityOptions.forEach((priority) => {
      const option = document.createElement("option");
      option.value = priority;
      option.textContent = priority;
      select.appendChild(option);
    });
  });
}

async function loadSettings() {
  const response = await fetch("/settings");
  const data = await response.json();

  const settings = data.settings;

  vipSendersInput.value = (settings.vip_senders || []).join(", ");
  highKeywordsInput.value = (settings.high_keywords || []).join(", ");
  lowKeywordsInput.value = (settings.low_keywords || []).join(", ");
  spamKeywordsInput.value = (settings.spam_keywords || []).join(", ");

  const contexts = settings.priority_contexts || {};

  document.querySelectorAll("[data-context]").forEach((select) => {
    const ctx = select.dataset.context;
    select.value = contexts[ctx] || "media";
  });

  if (!data.onboarding_completed) {
    openOnboarding();
  }
}

function openOnboarding() {
  onboarding.classList.remove("hidden");
  wizardStep = 1;
  renderWizardStep();
}

function closeOnboarding() {
  onboarding.classList.add("hidden");
}

function renderWizardStep() {
  document.querySelectorAll(".wizard-step").forEach((step) => {
    step.classList.remove("active");
  });

  document.querySelector(`[data-step="${wizardStep}"]`).classList.add("active");

  document.querySelectorAll(".step-dot").forEach((dot) => {
    dot.classList.remove("active");
  });

  document.querySelector(`[data-step-dot="${wizardStep}"]`).classList.add("active");

  prevStepBtn.style.visibility = wizardStep === 1 ? "hidden" : "visible";
  nextStepBtn.classList.toggle("hidden", wizardStep === 4);
  finishOnboardingBtn.classList.toggle("hidden", wizardStep !== 4);
}

async function saveOnboarding() {
  const priorityContexts = {};

  document.querySelectorAll("[data-context]").forEach((select) => {
    priorityContexts[select.dataset.context] = select.value;
  });

  const payload = {
    vip_senders: vipSendersInput.value,
    high_keywords: highKeywordsInput.value,
    medium_keywords: "",
    low_keywords: lowKeywordsInput.value,
    spam_keywords: spamKeywordsInput.value,
    priority_contexts: priorityContexts,
  };

  const response = await fetch("/settings", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json();

  if (!data.ok) {
    setStatus("No se pudo guardar la configuración");
    return;
  }

  closeOnboarding();
  setStatus("Configuración inteligente guardada");
}

async function syncEmails() {
  setStatus("Sincronizando correos...");

  try {
    const response = await fetch("/sync?gmail=true&outlook=false&limit=50", {
      method: "POST",
    });

    const data = await response.json();

    if (data.errors && data.errors.length > 0) {
      setStatus("Sincronizado con avisos: " + data.errors.join(" | "));
    } else {
      setStatus(`Sincronizados ${data.total} correos`);
    }

    await loadEmails();
  } catch (error) {
    console.error(error);
    setStatus("Error sincronizando correos");
  }
}

async function loadEmails() {
  const context = contextFilter.value;

  setStatus("Cargando correos...");

  try {
    const response = await fetch(`/emails?priority=${currentPriority}&context=${context}`);
    const data = await response.json();

    lastEmails = data.emails || [];

    renderEmailList(lastEmails);
    updateCounts(lastEmails);

    listCounter.textContent = `${data.total} mensajes`;
    setStatus(`${data.total} correos cargados`);
  } catch (error) {
    console.error(error);
    setStatus("Error cargando correos");
  }
}

function renderEmailList(emails) {
  emailList.innerHTML = "";

  if (!emails || emails.length === 0) {
    emailList.innerHTML = `
      <div class="empty-list">
        <h3>No hay correos</h3>
        <p>Sincroniza tu cuenta o cambia de categoría.</p>
      </div>
    `;
    return;
  }

  emails.forEach((email) => {
    const item = document.createElement("button");
    item.className = `mail-row priority-${email.priority}`;
    item.dataset.id = email.id;
    item.dataset.provider = email.provider;

    const contexts = Array.isArray(email.context)
      ? email.context
      : String(email.context || "").split(",").filter(Boolean);

    item.innerHTML = `
      <div class="row-top">
        <span class="sender">${escapeHtml(cleanSender(email.from || "Remitente desconocido"))}</span>
        <span class="date">${escapeHtml(shortDate(email.date || ""))}</span>
      </div>

      <div class="row-subject">${escapeHtml(email.subject || "(Sin asunto)")}</div>

      <div class="row-snippet">${escapeHtml(email.snippet || "")}</div>

      <div class="row-bottom">
        <span class="pill ${escapeHtml(email.priority || "media")}">${escapeHtml(email.priority || "media")}</span>
        ${contexts.slice(0, 2).map((ctx) => `<span class="context-chip">${escapeHtml(ctx)}</span>`).join("")}
      </div>
    `;

    item.addEventListener("click", () => {
      document.querySelectorAll(".mail-row").forEach((row) => row.classList.remove("selected"));
      item.classList.add("selected");
      selectEmail(email);
    });

    emailList.appendChild(item);
  });

  if (!selectedEmail && emails.length > 0) {
    const first = emailList.querySelector(".mail-row");
    first.classList.add("selected");
    selectEmail(emails[0]);
  }
}

function selectEmail(email) {
  selectedEmail = email;

  emptyReader.classList.add("hidden");
  readerContent.classList.remove("hidden");

  const contexts = Array.isArray(email.context)
    ? email.context
    : String(email.context || "").split(",").filter(Boolean);

  readerPriority.className = `reader-priority ${email.priority}`;
  readerPriority.textContent = email.priority || "media";

  readerSubject.textContent = email.subject || "(Sin asunto)";
  readerFrom.textContent = `De: ${email.from || "Remitente desconocido"}`;
  readerDate.textContent = email.date || "";

  readerContexts.innerHTML = contexts
    .map((ctx) => `<span>${escapeHtml(ctx)}</span>`)
    .join("");

  readerBody.textContent = cleanHtmlText(email.body || email.snippet || "Sin contenido");
}

function clearReader() {
  emptyReader.classList.remove("hidden");
  readerContent.classList.add("hidden");
}

function updateCounts(emails) {
  const total = emails.length;
  const high = emails.filter((e) => e.priority === "alta").length;
  const medium = emails.filter((e) => e.priority === "media").length;
  const low = emails.filter((e) => e.priority === "baja").length;
  const spam = emails.filter((e) => e.priority === "spam").length;

  navTotal.textContent = total;
  navHigh.textContent = high;
  navMedium.textContent = medium;
  navLow.textContent = low;
  navSpam.textContent = spam;
}

async function markSelected(label) {
  if (!selectedEmail) return;
  await sendFeedback(selectedEmail.provider, selectedEmail.id, label);
}

async function sendFeedback(provider, id, label) {
  setStatus(`Marcando como ${label}...`);

  try {
    const response = await fetch("/feedback", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ provider, id, label }),
    });

    const data = await response.json();

    if (!data.ok) {
      setStatus(data.error || "Error guardando feedback");
      return;
    }

    setStatus(data.message);
    await loadEmails();
  } catch (error) {
    console.error(error);
    setStatus("Error guardando feedback");
  }
}

function openReply(email) {
  currentReplyEmail = email;
  replySubject.textContent = email.subject || "(Sin asunto)";
  replyBody.value = "";
  replyModal.classList.remove("hidden");
}

function closeReply() {
  currentReplyEmail = null;
  replyModal.classList.add("hidden");
}

async function sendReply() {
  if (!currentReplyEmail) return;

  const body = replyBody.value.trim();

  if (!body) {
    setStatus("La respuesta está vacía");
    return;
  }

  setStatus("Enviando respuesta...");

  try {
    const response = await fetch("/reply", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        provider: currentReplyEmail.provider,
        id: currentReplyEmail.id,
        body,
      }),
    });

    const data = await response.json();

    if (!data.ok) {
      setStatus(data.error || "Error enviando respuesta");
      return;
    }

    closeReply();
    setStatus("Respuesta enviada correctamente");
  } catch (error) {
    console.error(error);
    setStatus("Error enviando respuesta");
  }
}

async function retrainModel() {
  setStatus("Reentrenando modelo...");

  try {
    const response = await fetch("/retrain", {
      method: "POST",
    });

    const data = await response.json();

    if (!data.ok) {
      setStatus(data.error || "No se pudo reentrenar");
      return;
    }

    setStatus(`Modelo reentrenado con ${data.result.total_samples} ejemplos`);
  } catch (error) {
    console.error(error);
    setStatus("Error reentrenando modelo");
  }
}

function cleanHtmlText(value) {
  let text = String(value || "");

  text = text
    .replace(/<script[\s\S]*?<\/script>/gi, "")
    .replace(/<style[\s\S]*?<\/style>/gi, "")
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/p>/gi, "\n\n")
    .replace(/<\/div>/gi, "\n")
    .replace(/<\/li>/gi, "\n")
    .replace(/<li>/gi, "- ")
    .replace(/<[^>]+>/g, "");

  const textarea = document.createElement("textarea");
  textarea.innerHTML = text;
  text = textarea.value;

  return text
    .replace(/\u00a0/g, " ")
    .replace(/[ \t]+/g, " ")
    .replace(/\n\s*\n\s*\n+/g, "\n\n")
    .trim();
}

function cleanSender(sender) {
  return String(sender).replace(/<.*?>/g, "").trim();
}

function shortDate(date) {
  if (!date) return "";

  const value = String(date);

  if (value.length > 22) {
    return value.slice(0, 22);
  }

  return value;
}

function setStatus(message) {
  statusText.textContent = message;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

init();