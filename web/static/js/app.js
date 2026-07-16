"use strict";

const STEPS = [
    "environment",
    "eps_project",
    "installer",
    "mvms",
    "pfmp",
    "additional_vms",
];

let currentStepIndex = 0;
let state = { config: {}, jobs: [] };

function el(id) { return document.getElementById(id); }

function showStep(index) {
    STEPS.forEach((s, i) => {
        el(`step-${s}`).classList.toggle("hidden", i !== index);
        document.querySelector(`.step[data-step="${s}"]`).classList.toggle("active", i === index);
    });
    currentStepIndex = index;
    el("prev-step").disabled = index === 0;
    el("next-step").classList.toggle("hidden", index === STEPS.length - 1);
    el("deploy-step").classList.toggle("hidden", index !== STEPS.length - 1);
}

function getConfigFromUI() {
    const mvmCards = Array.from(el("mvm-list").children);
    const mvms = mvmCards.map(card => ({
        name: card.querySelector(".mvm-name").value || "mvm",
        hostname: card.querySelector(".mvm-hostname").value || "",
        management: { ip_address: card.querySelector(".mvm-mgmt-ip").value || "", subnet_mask: "255.255.255.0", gateway: card.querySelector(".mvm-mgmt-gw").value || "" },
        data1: { ip_address: card.querySelector(".mvm-data1-ip").value || "" },
        data2: { ip_address: card.querySelector(".mvm-data2-ip").value || "" },
    }));

    return {
        environment: el("environment-select").value,
        global_settings: {
            analytics_enabled: el("analytics-enabled").checked,
            dns_ntp_verification_enabled: el("dns-ntp-verify").checked,
            eps_project_id: el("eps-project-id").value,
            domain: el("domain").value,
            primary_dns: el("primary-dns").value,
            secondary_dns: el("secondary-dns").value,
            ntp: el("ntp").value,
        },
        installer: {
            name: el("installer-name").value,
            hostname: el("installer-hostname").value,
            management: { ip_address: el("installer-mgmt-ip").value, subnet_mask: el("installer-mgmt-mask").value, gateway: el("installer-mgmt-gw").value },
            image_path: el("installer-image").value,
            root_password: el("installer-password").value,
        },
        mvms: mvms,
        pfmp: {
            production_fqdn: el("pfmp-fqdn").value,
            first_mgmt_ip: el("pfmp-first-mgmt").value,
            flex_node_mgmt_ips: el("pfmp-mgmt-ips").value.split(",").map(s => s.trim()).filter(Boolean),
            flex_data1_ips: el("pfmp-data1-ips").value.split(",").map(s => s.trim()).filter(Boolean),
            flex_data2_ips: el("pfmp-data2-ips").value.split(",").map(s => s.trim()).filter(Boolean),
        },
        additional_vms: [{
            vm_type: el("additional-vm-type").value,
            name: el("additional-vm-name").value,
        }],
    };
}

async function postConfig() {
    const config = getConfigFromUI();
    const res = await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
    });
    const data = await res.json();
    if (!res.ok) showStatus("error", data.error || "Config update failed");
}

async function validateConfig() {
    await postConfig();
    const res = await fetch("/api/validate", { method: "POST" });
    const data = await res.json();
    if (data.valid) {
        showStatus("success", "Configuration valid. " + (data.warnings.length ? "Warnings: " + data.warnings.join("; ") : ""));
    } else {
        showStatus("error", "Errors: " + data.errors.join("; ") + (data.warnings.length ? " Warnings: " + data.warnings.join("; ") : ""));
    }
}

async function deployStep() {
    await postConfig();
    const step = STEPS[currentStepIndex];
    const extra = step === "additional_vms" ? { vm_type: el("additional-vm-type").value } : {};
    const res = await fetch(`/api/steps/${step}/deploy`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(extra),
    });
    const data = await res.json();
    if (res.ok) {
        showStatus("success", `Deploy job started: ${data.job_id}`);
        switchView("jobs");
        refreshJobs();
    } else {
        showStatus("error", data.error || "Deploy failed");
    }
}

async function saveConfig() {
    await postConfig();
    const res = await fetch("/api/save", { method: "POST" });
    const data = await res.json();
    if (res.ok) showStatus("success", `Saved config: ${data.path}`);
    else showStatus("error", data.error || "Save failed");
}

async function unlockAll() {
    const res = await fetch("/api/unlock", { method: "POST" });
    if (res.ok) showStatus("success", "All steps unlocked");
}

async function clearJobs() {
    const res = await fetch("/api/jobs/clear", { method: "POST" });
    if (res.ok) showStatus("success", "All jobs cleared");
    refreshJobs();
}

function showStatus(type, message) {
    const status = el("validation-result");
    status.className = "status " + type;
    status.textContent = message;
    status.classList.remove("hidden");
}

function switchView(view) {
    ["wizard-view", "jobs-view", "logs-view"].forEach(id => el(id).classList.add("hidden"));
    el(view + "-view").classList.remove("hidden");
    document.querySelectorAll(".main-nav button").forEach(b => b.classList.remove("nav-active"));
    el("btn-" + view).classList.add("nav-active");
    if (view === "jobs") refreshJobs();
    if (view === "logs") refreshLogs();
}

async function refreshJobs() {
    const res = await fetch("/api/jobs");
    const jobs = await res.json();
    const list = el("jobs-list");
    list.innerHTML = "";
    jobs.forEach(job => {
        const div = document.createElement("div");
        div.className = "job-item";
        div.innerHTML = `<strong>${job.name}</strong> <span>(${job.id})</span><br>Status: ${job.status} ${job.message ? "— " + job.message : ""}`;
        const logBtn = document.createElement("button");
        logBtn.textContent = "View Log";
        logBtn.className = "btn btn-secondary";
        logBtn.style.marginTop = "0.5rem";
        logBtn.onclick = async () => {
            const r = await fetch(`/api/jobs/${job.id}/logs`);
            const d = await r.json();
            alert(d.log.join("\n") || "No log entries yet");
        };
        div.appendChild(logBtn);
        list.appendChild(div);
    });
}

async function refreshLogs() {
    // For now, aggregate all job logs; later expose the application log endpoint
    const res = await fetch("/api/jobs");
    const jobs = await res.json();
    const all = jobs.map(j => j.log.join("\n")).join("\n---\n");
    el("log-viewer").textContent = all || "No log data yet.";
}

function addMVM(index, defaults) {
    const div = document.createElement("div");
    div.className = "mvm-card";
    div.style.border = "1px solid #ccc";
    div.style.padding = "1rem";
    div.style.marginBottom = "1rem";
    div.innerHTML = `
        <h3>MVM ${index + 1}</h3>
        <label>VM Name</label><input class="mvm-name" type="text" value="${defaults.name || "mvm-" + (index+1)}">
        <label>Hostname</label><input class="mvm-hostname" type="text" value="${defaults.hostname || ""}">
        <label>Management IP</label><input class="mvm-mgmt-ip" type="text" value="${defaults.management?.ip_address || ""}">
        <label>Gateway</label><input class="mvm-mgmt-gw" type="text" value="${defaults.management?.gateway || ""}">
        <label>Data 1 IP</label><input class="mvm-data1-ip" type="text" value="${defaults.data1?.ip_address || ""}">
        <label>Data 2 IP</label><input class="mvm-data2-ip" type="text" value="${defaults.data2?.ip_address || ""}">
    `;
    el("mvm-list").appendChild(div);
}

function initMVMs() {
    el("mvm-list").innerHTML = "";
    [1, 2, 3].forEach(i => addMVM(i, { name: `mvm-${i}`, hostname: `mvm-${i}.example.com` }));
}

function init() {
    initMVMs();
    showStep(0);

    el("next-step").onclick = () => { if (currentStepIndex < STEPS.length - 1) showStep(currentStepIndex + 1); };
    el("prev-step").onclick = () => { if (currentStepIndex > 0) showStep(currentStepIndex - 1); };
    el("deploy-step").onclick = deployStep;
    el("validate-btn").onclick = validateConfig;
    el("save-btn").onclick = saveConfig;
    el("unlock-btn").onclick = unlockAll;
    el("clear-jobs-btn").onclick = clearJobs;
    el("btn-wizard").onclick = () => switchView("wizard");
    el("btn-jobs").onclick = () => switchView("jobs");
    el("btn-logs").onclick = () => switchView("logs");

    document.querySelectorAll(".step").forEach(step => {
        step.onclick = () => {
            const idx = STEPS.indexOf(step.dataset.step);
            if (idx >= 0) showStep(idx);
        };
    });

    setInterval(refreshJobs, 3000);
}

init();
