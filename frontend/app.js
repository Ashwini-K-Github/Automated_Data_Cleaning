// Cocoon Data Cleaning Framework - Frontend Controller

const STATE = {
    currentStep: 1,
    filename: "",
    filesize: "0 KB",
    profile: null,
    anomalies: null,
    recommendations: null,
    history: null,
    cleanedPreview: null
};

// API Endpoints Base
const API_BASE = '/api';

// Sample Inconsistent Datasets for Quick Demo Sandbox
const SAMPLE_DATASETS = {
    students: `StudentID,Name,Age,Gender,GPA,EnrollmentDate,State
101,John Doe,20,male,3.8,2023-09-01,NY
102,Alice Smith,21,Female,3.9,2023-09-02,New York
103,Bob Jones,NaN,M,3.5,09/03/2023,NewYork
104,Charlie Brown,22,male,6.5,2023-09-04,CA
105,Diana Prince,999,Female,NaN,2023-09-05,California
106,Ethan Hunt,21,Unknown,3.7,2023-09-06,TX
107,Fiona Gallagher,20,f,3.6,NaN,Texas
108,John Doe,20,male,3.8,2023-09-01,NY`,

    customers: `CustomerID,Full Name,Age,Subscription,JoinedDate,Country
1,Sarah Connor,34,Yes,2024/01/15,USA
2,John Connor,17,No,2024-01-16,U.S.A.
3,Terminator,-99,Yes,NaN,US
4,Ellen Ripley,45,na,2024-01-18,United Kingdom
5,Sarah Connor,34,Yes,2024/01/15,USA
6,James Bond,NaN,Yes,2024-01-20,UK
7,Indiana Jones,85,No,2024-01-21,Unknown`
};

// Initialize Application UI
document.addEventListener("DOMContentLoaded", () => {
    initSettingsPanel();
    initUploadZone();
    initQuickDemo();
    initNavigationControls();
    checkAPIProviders();
    initCollapsibleInspector();
});

// Settings Panel Syncing
function initSettingsPanel() {
    const providerSelect = document.getElementById("provider-select");
    const apiKeyGroup = document.getElementById("api-key-group");
    const statusText = document.querySelector("#connection-status .status-text");

    providerSelect.addEventListener("change", () => {
        const val = providerSelect.value;
        if (val === "Mock (Default)") {
            apiKeyGroup.style.display = "none";
            statusText.textContent = "Engine Ready: Mock Mode";
        } else {
            apiKeyGroup.style.display = "flex";
            statusText.textContent = `Engine Configured: ${val}`;
        }
    });
}

// Collapsible Prompt Inspector
function initCollapsibleInspector() {
    const llmToggle = document.getElementById("btn-toggle-llm-inspector");
    const llmBody = document.getElementById("llm-inspector-body");
    const llmPanel = document.getElementById("llm-inspector-panel");
    if (llmToggle && llmBody && llmPanel) {
        llmToggle.addEventListener("click", () => {
            const isOpen = llmPanel.classList.toggle("open");
            llmBody.style.display = isOpen ? "flex" : "none";
        });
    }
}

// Check if server is online and detect environment keys
async function checkAPIProviders() {
    try {
        const response = await fetch(`${API_BASE}/providers`);
        const data = await response.json();
        const providerSelect = document.getElementById("provider-select");
        const statusText = document.querySelector("#connection-status .status-text");
        
        if (data.env_openai || data.env_anthropic) {
            statusText.innerHTML = `Engine Ready: Envs loaded`;
            const infoText = [];
            if (data.env_openai) infoText.push("OpenAI");
            if (data.env_anthropic) infoText.push("Anthropic");
            console.log(`Preloaded environment keys found: ${infoText.join(", ")}`);
        }
    } catch (err) {
        console.error("FastAPI server offline or unreachable:", err);
        const statusIndicator = document.querySelector("#connection-status .status-indicator");
        const statusText = document.querySelector("#connection-status .status-text");
        statusIndicator.className = "status-indicator error";
        statusText.textContent = "Engine Offline: Start backend";
    }
}

// Step Navigation Routing
function navigateToStep(stepNum) {
    if (stepNum < 1 || stepNum > 5) return;
    
    // Deactivate all step nodes and views
    document.querySelectorAll(".step-node").forEach(node => {
        const num = parseInt(node.getAttribute("data-step"));
        node.classList.remove("active");
        if (num < stepNum) {
            node.classList.add("completed");
            node.classList.add("clickable");
        } else {
            node.classList.remove("completed");
            if (num > stepNum && !node.classList.contains("clickable")) {
                node.classList.remove("clickable");
            }
        }
    });
    
    document.getElementById(`step-node-${stepNum}`).classList.add("active");
    
    // Switch views
    document.querySelectorAll(".step-view").forEach(view => {
        view.classList.remove("active");
    });
    document.getElementById(`step-view-${stepNum}`).classList.add("active");
    
    STATE.currentStep = stepNum;
}

function initNavigationControls() {
    document.querySelectorAll(".step-node").forEach(node => {
        node.addEventListener("click", () => {
            if (node.classList.contains("clickable")) {
                const step = parseInt(node.getAttribute("data-step"));
                navigateToStep(step);
            }
        });
    });

    document.getElementById("btn-goto-analyze").addEventListener("click", () => {
        navigateToStep(3);
        startSemanticAnalysis();
    });

    document.getElementById("btn-back-to-profile").addEventListener("click", () => {
        navigateToStep(2);
    });

    document.getElementById("btn-apply-cleaning").addEventListener("click", () => {
        executeCleaningOperations();
    });

    document.getElementById("btn-goto-validation").addEventListener("click", () => {
        navigateToStep(5);
        runValidationReport();
    });

    document.getElementById("btn-download-csv").addEventListener("click", () => {
        window.location.href = `${API_BASE}/export?format=csv`;
    });
    
    document.getElementById("btn-download-xlsx").addEventListener("click", () => {
        window.location.href = `${API_BASE}/export?format=xlsx`;
    });

    document.getElementById("btn-download-ods").addEventListener("click", () => {
        window.location.href = `${API_BASE}/export?format=ods`;
    });

    document.getElementById("btn-download-report").addEventListener("click", () => {
        window.location.href = `${API_BASE}/report`;
    });

    document.getElementById("btn-restart").addEventListener("click", () => {
        document.querySelectorAll(".step-node").forEach(node => {
            node.classList.remove("clickable", "completed");
        });
        navigateToStep(1);
    });
}

// File Size Formatter
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// Health Quality Score Calculator
function calculateAndRenderHealthScore(profile, anomalies, isAfter = false) {
    const rows = profile.num_rows;
    const cols = profile.num_cols;
    if (rows === 0) return 0;
    
    const totalCells = rows * cols;
    
    // Calculate total missing (NaNs + Disguised Nulls)
    let missing = 0;
    profile.columns.forEach(c => {
        missing += c.missing_count + (c.disguised_nulls_count || 0);
    });
    
    let duplicates = profile.duplicate_rows || 0;
    
    let outliers = 0;
    if (anomalies && anomalies.outliers) {
        Object.values(anomalies.outliers).forEach(o => {
            outliers += o.count;
        });
    }
    
    const totalIssues = missing + (duplicates * cols) + outliers;
    const score = Math.max(10, Math.round(100 * (1 - (totalIssues / totalCells))));
    
    // Render Gauge
    const suffix = isAfter ? 'after' : 'before';
    const textEl = document.getElementById(`score-text-${suffix}`);
    const barEl = document.getElementById(`score-ring-bar-${suffix}`);
    const labelEl = document.getElementById(`score-label-${suffix}`);
    
    if (textEl) textEl.textContent = `${score}%`;
    if (barEl) {
        const circumference = 238.76;
        const offset = circumference * (1 - score / 100);
        barEl.style.strokeDashoffset = offset;
    }
    
    if (labelEl) {
        if (score >= 90) {
            labelEl.textContent = 'Excellent';
            labelEl.className = 'score-label label-excellent';
        } else if (score >= 75) {
            labelEl.textContent = 'Good';
            labelEl.className = 'score-label label-excellent';
        } else {
            labelEl.textContent = 'Needs Cleaning';
            labelEl.className = 'score-label label-needs-cleaning';
        }
    }
    
    return score;
}

// File Upload Engine (Module 1)
function initUploadZone() {
    const zone = document.getElementById("upload-zone");
    const fileInput = document.getElementById("file-input");

    zone.addEventListener("click", () => fileInput.click());

    zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
    });

    zone.addEventListener("dragleave", () => {
        zone.classList.remove("dragover");
    });

    zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            handleUploadedFile(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files.length > 0) {
            handleUploadedFile(fileInput.files[0]);
        }
    });
}

// Handle Mock datasets sandbox trigger
function initQuickDemo() {
    document.querySelectorAll(".test-data-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const datasetType = btn.getAttribute("data-type");
            const csvContent = SAMPLE_DATASETS[datasetType];
            
            const blob = new Blob([csvContent], { type: 'text/csv' });
            const file = new File([blob], `${datasetType}_dirty.csv`, { type: 'text/csv' });
            
            handleUploadedFile(file);
        });
    });
}

async function handleUploadedFile(file) {
    const formData = new FormData();
    formData.append("file", file);
    
    const dropzoneContent = document.querySelector(".dropzone-content");
    const originalHTML = dropzoneContent.innerHTML;
    dropzoneContent.innerHTML = `
        <div class="spinner-container" style="width: 40px; height: 40px; margin-bottom: 1rem;">
            <div class="double-bounce1"></div>
            <div class="double-bounce2"></div>
        </div>
        <h3>Uploading & Profiling...</h3>
        <p>Analyzing statistical schemas</p>
    `;

    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: "POST",
            body: formData
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Upload profiling failed.");
        }
        
        const data = await response.json();
        
        // Save to state
        STATE.filename = data.filename;
        STATE.filesize = formatFileSize(file.size);
        STATE.profile = data.profile;
        STATE.anomalies = data.anomalies;
        
        // Update header metadata labels
        document.getElementById("meta-filename").textContent = STATE.filename;
        document.getElementById("meta-filesize").textContent = STATE.filesize;
        document.getElementById("meta-rows").textContent = data.profile.num_rows;
        document.getElementById("meta-cols").textContent = data.profile.num_cols;
        
        // Compute health score
        calculateAndRenderHealthScore(data.profile, data.anomalies, false);
        
        // Populate Profiling details
        renderProfilingScreen(data.profile, data.anomalies, data.preview);
        
        navigateToStep(2);
        
    } catch (err) {
        alert(`Error: ${err.message}`);
    } finally {
        dropzoneContent.innerHTML = originalHTML;
    }
}

// Populate Profiling (Module 2 & 3)
function renderProfilingScreen(profile, anomalies, preview) {
    // 1. KPI cards
    document.getElementById("profile-shape").textContent = `${profile.num_rows} Rows x ${profile.num_cols} Cols`;
    
    // Count total anomalies
    let anomalyCount = 0;
    Object.values(anomalies.missing_values).forEach(m => anomalyCount += m.count);
    anomalyCount += anomalies.duplicates.length;
    Object.values(anomalies.outliers).forEach(o => anomalyCount += o.count);
    Object.values(anomalies.casing_inconsistencies).forEach(c => {
        anomalyCount += Object.keys(c).length;
    });
    
    document.getElementById("profile-anomalies").textContent = `${anomalyCount} Detected`;
    document.getElementById("profile-duplicates").textContent = `${profile.duplicate_rows} Rows`;
    document.getElementById("profile-memory").textContent = profile.memory_usage;

    // 2. Render Quality Issues Detailed Table
    const qualityBody = document.getElementById("quality-issues-body");
    let qualityHTML = "";
    profile.columns.forEach(col => {
        const colAnomMissing = anomalies.missing_values[col.name];
        const colAnomOutlier = anomalies.outliers[col.name];
        const colAnomCasing = anomalies.casing_inconsistencies[col.name];
        
        let totalMissing = col.missing_count + (col.disguised_nulls_count || 0);
        let missingPct = ((totalMissing / profile.num_rows) * 100).toFixed(1);
        let outlierCount = colAnomOutlier ? colAnomOutlier.count : 0;
        
        let casingInfo = "Standard Casing";
        if (colAnomCasing) {
            const variations = Object.values(colAnomCasing).flat();
            casingInfo = `Case variation: [${variations.slice(0, 3).join(", ")}]`;
        } else if (col.disguised_nulls_count > 0) {
            casingInfo = `Disguised nulls found: ${col.disguised_nulls_count}`;
        }
        
        let statusBadge = totalMissing > 0 || outlierCount > 0 || colAnomCasing ? 
            `<span class="rec-badge outliers"><i class="fa-solid fa-triangle-exclamation"></i> Issues</span>` : 
            `<span class="rec-badge active"><i class="fa-solid fa-circle-check"></i> Clean</span>`;
        
        qualityHTML += `
            <tr class="${totalMissing > 0 || outlierCount > 0 || colAnomCasing ? 'has-anomaly-row' : ''}">
                <td><b>${escapeHTML(col.name)}</b></td>
                <td><span class="sample-pill">${escapeHTML(casingInfo)}</span></td>
                <td>${totalMissing}</td>
                <td>${missingPct}%</td>
                <td>${outlierCount}</td>
                <td>${statusBadge}</td>
            </tr>
        `;
    });
    qualityBody.innerHTML = qualityHTML;

    // 3. Render Raw Data Preview Table
    const previewTable = document.getElementById("raw-preview-table");
    if (preview && preview.length > 0) {
        const cols = Object.keys(preview[0]);
        let headersHTML = "<tr>";
        cols.forEach(c => headersHTML += `<th>${c}</th>`);
        headersHTML += "</tr>";
        
        let bodyHTML = "";
        preview.forEach(row => {
            bodyHTML += "<tr>";
            cols.forEach(c => {
                const val = row[c] === null ? `<span style="color:var(--text-muted);font-style:italic;">Null</span>` : row[c];
                bodyHTML += `<td>${val}</td>`;
            });
            bodyHTML += "</tr>";
        });
        
        previewTable.querySelector("thead").innerHTML = headersHTML;
        previewTable.querySelector("tbody").innerHTML = bodyHTML;
    }

    // 4. Render Columns profile metadata table
    const profileBody = document.getElementById("columns-profile-body");
    let profileHTML = "";
    
    profile.columns.forEach(col => {
        let samplePillsHTML = `<div class="sample-pill-container">`;
        col.sample_values.forEach(v => {
            samplePillsHTML += `<span class="sample-pill">${escapeHTML(v)}</span>`;
        });
        samplePillsHTML += `</div>`;
        
        const hasMissing = anomalies.missing_values[col.name];
        const hasOutlier = anomalies.outliers[col.name];
        const hasCasing = anomalies.casing_inconsistencies[col.name];
        
        let alerts = "";
        if (hasMissing) alerts += `<span class="rec-badge nulls" style="margin-left: 0.5rem;"><i class="fa-solid fa-circle-question"></i> ${hasMissing.count} nulls</span>`;
        if (hasOutlier) alerts += `<span class="rec-badge outliers" style="margin-left: 0.5rem;"><i class="fa-solid fa-triangle-exclamation"></i> ${hasOutlier.count} outliers</span>`;
        if (hasCasing) alerts += `<span class="rec-badge mapping" style="margin-left: 0.5rem;"><i class="fa-solid fa-spell-check"></i> casing issue</span>`;

        profileHTML += `
            <tr>
                <td style="font-weight: 500;">${escapeHTML(col.name)}${alerts}</td>
                <td style="font-family: var(--font-mono); font-size: 0.75rem;">${col.type}</td>
                <td>${col.missing_count + (col.disguised_nulls_count || 0)}</td>
                <td>${col.unique_count}</td>
                <td>${samplePillsHTML}</td>
            </tr>
        `;
    });
    
    profileBody.innerHTML = profileHTML;
}

// Helper to escape HTML tags in values
function escapeHTML(str) {
    if (typeof str !== 'string') return str;
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// Query Recommendations (Module 4 & 5)
async function startSemanticAnalysis() {
    const loadingCard = document.getElementById("analysis-loading");
    const resultsContainer = document.getElementById("analysis-results");
    
    loadingCard.style.display = "block";
    resultsContainer.style.display = "none";
    
    const provider = document.getElementById("provider-select").value;
    const apiKey = document.getElementById("api-key-input").value;
    
    try {
        const response = await fetch(`${API_BASE}/analyze`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ provider, api_key: apiKey })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Analysis recommendation lookup failed.");
        }
        
        const data = await response.json();
        STATE.recommendations = data.recommendations;
        
        // Cache LLM Prompts & Responses
        document.getElementById("inspector-system-prompt").textContent = data.system_prompt || "Mock System Prompt (Default rules applied)";
        document.getElementById("inspector-user-prompt").textContent = data.user_prompt || "Mock User Profile (Default parameters applied)";
        document.getElementById("inspector-raw-response").textContent = typeof data.recommendations === 'object' ? JSON.stringify(data.recommendations, null, 2) : data.recommendations;
        
        // Render estimated changes badges
        const summaryBadgeContainer = document.getElementById("estimated-changes-counts");
        if (summaryBadgeContainer) {
            let badges = [];
            if (data.recommendations.drop_duplicates) {
                badges.push(`<span class="rec-badge outliers"><i class="fa-solid fa-clone"></i> Duplicate Purge</span>`);
            }
            
            let imputationCount = 0;
            let castingCount = 0;
            let clippingCount = 0;
            let disguisedCount = 0;
            let mappingsCount = 0;
            
            data.recommendations.columns.forEach(c => {
                if (c.imputation_strategy) imputationCount++;
                if (c.type_cast) castingCount++;
                if (c.outlier_strategy) clippingCount++;
                if (c.disguised_nulls && c.disguised_nulls.length > 0) disguisedCount++;
                if (c.value_mappings && Object.keys(c.value_mappings).length > 0) mappingsCount++;
            });
            
            if (imputationCount > 0) badges.push(`<span class="rec-badge nulls"><i class="fa-solid fa-arrows-to-dot"></i> Impute: ${imputationCount} cols</span>`);
            if (castingCount > 0) badges.push(`<span class="rec-badge type-cast"><i class="fa-solid fa-arrow-down-up-across-line"></i> Cast: ${castingCount} cols</span>`);
            if (clippingCount > 0) badges.push(`<span class="rec-badge outliers"><i class="fa-solid fa-scissors"></i> Clip: ${clippingCount} cols</span>`);
            if (disguisedCount > 0) badges.push(`<span class="rec-badge nulls"><i class="fa-solid fa-eye-slash"></i> Disguised: ${disguisedCount} cols</span>`);
            if (mappingsCount > 0) badges.push(`<span class="rec-badge mapping"><i class="fa-solid fa-spell-check"></i> Maps: ${mappingsCount} cols</span>`);
            
            summaryBadgeContainer.innerHTML = badges.join(" ");
        }

        renderRecommendations(data.recommendations);
        
        loadingCard.style.display = "none";
        resultsContainer.style.display = "block";
        
    } catch (err) {
        alert(`Error running semantic analysis: ${err.message}`);
        navigateToStep(2);
    }
}

function renderRecommendations(recs) {
    document.getElementById("analysis-summary-text").textContent = recs.explanation;
    
    const recsList = document.getElementById("recommendations-list");
    recsList.innerHTML = "";
    
    // Add duplicate check recommendation if suggested
    if (recs.drop_duplicates) {
        const dupItem = document.createElement("div");
        dupItem.className = "rec-item active-cleaning";
        dupItem.setAttribute("data-type", "duplicates");
        
        dupItem.innerHTML = `
            <div class="rec-checkbox-wrapper">
                <div class="custom-checkbox"><i class="fa-solid fa-check"></i></div>
            </div>
            <div class="rec-details">
                <div class="rec-meta">
                    <span class="rec-col-name">Duplicate Rows</span>
                    <span class="rec-badge outliers">Structural (100% Confidence)</span>
                </div>
                <div class="rec-explanation">
                    Identified redundant duplicate rows in the dataset. Checked rows will be purged to ensure strict data uniqueness.
                </div>
            </div>
        `;
        dupItem.addEventListener("click", () => {
            dupItem.classList.toggle("active-cleaning");
        });
        recsList.appendChild(dupItem);
    }
    
    // Columns recommendations
    recs.columns.forEach(colRec => {
        const item = document.createElement("div");
        item.className = "rec-item active-cleaning";
        item.setAttribute("data-column", colRec.column);
        
        let badgesHTML = "";
        let modificationsHTML = "";
        
        const conf = colRec.confidence || 95;
        badgesHTML += `<span class="rec-badge active" style="background:rgba(16,185,129,0.08);color:var(--color-success); border-color:rgba(16,185,129,0.2);"><i class="fa-solid fa-shield-check"></i> ${conf}% Confidence</span>`;
        
        if (colRec.type_cast) {
            badgesHTML += `<span class="rec-badge type-cast">Cast: ${colRec.type_cast}</span>`;
        }
        if (colRec.disguised_nulls && colRec.disguised_nulls.length > 0) {
            badgesHTML += `<span class="rec-badge nulls">Disguised Nulls</span>`;
            modificationsHTML += `
                <div class="rec-modifications">
                    <div class="mod-title">NULL Standardizations:</div>
                    <div class="mod-code">${colRec.disguised_nulls.join(", ")} &rarr; NaN</div>
                </div>
            `;
        }
        if (colRec.value_mappings && Object.keys(colRec.value_mappings).length > 0) {
            badgesHTML += `<span class="rec-badge mapping">Standardize Map</span>`;
            
            let mappingList = [];
            for (const [k, v] of Object.entries(colRec.value_mappings)) {
                mappingList.push(`"${k}": "${v}"`);
            }
            modificationsHTML += `
                <div class="rec-modifications">
                    <div class="mod-title">Categorical Maps:</div>
                    <div class="mod-code">${mappingList.join(", ")}</div>
                </div>
            `;
        }
        if (colRec.outlier_strategy) {
            badgesHTML += `<span class="rec-badge outliers">${colRec.outlier_strategy} Outliers</span>`;
        }
        if (colRec.imputation_strategy) {
            badgesHTML += `<span class="rec-badge type-cast">Impute: ${colRec.imputation_strategy}</span>`;
        }
        
        // Add reason field
        const reasonStr = colRec.reason || "Underlying data checks align with semantic expectations.";
        
        item.innerHTML = `
            <div class="rec-checkbox-wrapper">
                <div class="custom-checkbox"><i class="fa-solid fa-check"></i></div>
            </div>
            <div class="rec-details">
                <div class="rec-meta">
                    <span class="rec-col-name">${escapeHTML(colRec.column)}</span>
                    ${badgesHTML}
                </div>
                <div class="rec-explanation">
                    ${escapeHTML(colRec.explanation)}
                </div>
                <div class="rec-reason" style="margin-top:0.35rem; font-size:0.8rem; color:var(--text-muted); font-style:italic;">
                    <b>Reason:</b> ${escapeHTML(reasonStr)}
                </div>
                ${modificationsHTML}
            </div>
        `;
        
        item.addEventListener("click", () => {
            item.classList.toggle("active-cleaning");
        });
        
        recsList.appendChild(item);
    });
    
    const toggleBtn = document.getElementById("btn-toggle-all-checks");
    toggleBtn.textContent = "Deselect All";
    toggleBtn.onclick = () => {
        const allItems = recsList.querySelectorAll(".rec-item");
        const anySelected = Array.from(allItems).some(item => item.classList.contains("active-cleaning"));
        
        allItems.forEach(item => {
            if (anySelected) {
                item.classList.remove("active-cleaning");
            } else {
                item.classList.add("active-cleaning");
            }
        });
        
        toggleBtn.textContent = anySelected ? "Select All" : "Deselect All";
    };
}

// Execute Cleaning (Module 6)
async function executeCleaningOperations() {
    const activeCols = [];
    let dropDuplicates = false;
    
    document.querySelectorAll("#recommendations-list .rec-item").forEach(item => {
        if (item.classList.contains("active-cleaning")) {
            const colName = item.getAttribute("data-column");
            const isDup = item.getAttribute("data-type") === "duplicates";
            
            if (colName) activeCols.push(colName);
            if (isDup) dropDuplicates = true;
        }
    });
    
    navigateToStep(4);
    
    const consoleOutput = document.getElementById("console-output");
    consoleOutput.innerHTML = `
        <div class="console-line comment"># Initializing Python pandas cleaning session...</div>
        <div class="console-line info">[INFO] Connecting to Cocoon Pandas Engine</div>
        <div class="console-line info">[INFO] Active target list: ${activeCols.join(", ") || 'none'} (Duplicates: ${dropDuplicates})</div>
    `;
    
    STATE.recommendations.drop_duplicates = dropDuplicates;
    
    // Processing indicators
    const progressFill = document.getElementById("cleaning-progress-fill");
    const progressPct = document.getElementById("cleaning-progress-pct");
    const execTimeVal = document.getElementById("cleaning-exec-time");
    const opsCountVal = document.getElementById("cleaning-ops-count");
    const consoleExecutedOps = document.getElementById("console-executed-ops");
    
    if (progressFill) progressFill.style.width = "0%";
    if (progressPct) progressPct.textContent = "0%";
    if (execTimeVal) execTimeVal.textContent = "0.0s";
    if (opsCountVal) opsCountVal.textContent = "0";
    if (consoleExecutedOps) consoleExecutedOps.textContent = "0 Operations Executed";
    
    const startTime = performance.now();
    const timerInterval = setInterval(() => {
        const elapsed = ((performance.now() - startTime) / 1000).toFixed(1);
        if (execTimeVal) execTimeVal.textContent = `${elapsed}s`;
    }, 100);
    
    try {
        const response = await fetch(`${API_BASE}/clean`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ active_cols: activeCols })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Cleaning execution failed.");
        }
        
        const data = await response.json();
        
        STATE.history = data.history;
        STATE.cleanedPreview = data.preview;
        
        // Progress animation filling
        let currentProg = 0;
        const totalItems = data.history.length || 1;
        
        for (let index = 0; index < data.history.length; index++) {
            const item = data.history[index];
            currentProg = Math.round(((index + 1) / totalItems) * 100);
            
            if (progressFill) progressFill.style.width = `${currentProg}%`;
            if (progressPct) progressPct.textContent = `${currentProg}%`;
            
            // Log code execution to console
            const cLine = document.createElement("div");
            cLine.className = "console-line comment";
            cLine.textContent = `# Step ${index + 1}: ${item.action} on '${item.column}' - ${item.details}`;
            consoleOutput.appendChild(cLine);
            
            const codeLine = document.createElement("div");
            codeLine.className = "console-line code";
            codeLine.textContent = item.code;
            consoleOutput.appendChild(codeLine);
            
            consoleOutput.scrollTop = consoleOutput.scrollHeight;
            await sleep(250);
        }
        
        clearInterval(timerInterval);
        const totalTime = ((performance.now() - startTime) / 1000).toFixed(1);
        if (execTimeVal) execTimeVal.textContent = `${totalTime}s`;
        if (opsCountVal) opsCountVal.textContent = data.history.length;
        if (consoleExecutedOps) consoleExecutedOps.textContent = `${data.history.length} Operations Executed`;
        if (progressFill) progressFill.style.width = "100%";
        if (progressPct) progressPct.textContent = "100%";
        
        const endLine = document.createElement("div");
        endLine.className = "console-line success";
        endLine.textContent = `[SUCCESS] Automated cleaning applied. Dataset dimension is preserved inside Session state.`;
        consoleOutput.appendChild(endLine);
        consoleOutput.scrollTop = consoleOutput.scrollHeight;
        
        // Render success log details panel
        const successLogPanel = document.getElementById("cleaning-success-summary");
        const successLogList = document.getElementById("cleaning-success-audit-list");
        if (successLogPanel && successLogList) {
            successLogPanel.style.display = "block";
            let auditItems = "";
            data.history.forEach(item => {
                auditItems += `<li><i class="fa-solid fa-circle-check"></i> <b>[${item.column}]</b> ${item.action}: ${item.details}</li>`;
            });
            successLogList.innerHTML = auditItems;
        }

        renderCleanedPreviewTable(data.preview);
        document.getElementById("console-nav-actions").style.display = "flex";
        
    } catch (err) {
        clearInterval(timerInterval);
        const errLine = document.createElement("div");
        errLine.className = "console-line error";
        errLine.textContent = `[ERROR] Execution halted: ${err.message}`;
        consoleOutput.appendChild(errLine);
    }
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function renderCleanedPreviewTable(preview) {
    const tablePanel = document.getElementById("cleaned-preview-panel");
    const previewTable = document.getElementById("cleaned-preview-table");
    
    if (preview && preview.length > 0) {
        tablePanel.style.display = "block";
        const cols = Object.keys(preview[0]);
        
        let headersHTML = "<tr>";
        cols.forEach(c => headersHTML += `<th>${c}</th>`);
        headersHTML += "</tr>";
        
        let bodyHTML = "";
        preview.forEach(row => {
            bodyHTML += "<tr>";
            cols.forEach(c => {
                const val = row[c] === null ? `<span style="color:var(--text-muted);font-style:italic;">Null</span>` : row[c];
                bodyHTML += `<td>${val}</td>`;
            });
            bodyHTML += "</tr>";
        });
        
        previewTable.querySelector("thead").innerHTML = headersHTML;
        previewTable.querySelector("tbody").innerHTML = bodyHTML;
    }
}

// Validate Dataset (Module 7)
async function runValidationReport() {
    try {
        const response = await fetch(`${API_BASE}/validate`);
        if (!response.ok) {
            throw new Error("Could not load validation comparisons.");
        }
        
        const data = await response.json();
        const audit = data.validation.comparison;
        
        // Missing Values Audit
        document.getElementById("audit-missing-before").textContent = audit.missing_values.before;
        document.getElementById("audit-missing-after").textContent = audit.missing_values.after;
        document.getElementById("audit-missing-diff").textContent = `${audit.missing_values.resolved} Resolved`;
        
        // Outliers Audit
        document.getElementById("audit-outliers-before").textContent = audit.outliers.before;
        document.getElementById("audit-outliers-after").textContent = audit.outliers.after;
        document.getElementById("audit-outliers-diff").textContent = `${audit.outliers.resolved} Resolved`;
        
        // Duplicates Audit
        document.getElementById("audit-dup-before").textContent = audit.duplicates.before;
        document.getElementById("audit-dup-after").textContent = audit.duplicates.after;
        document.getElementById("audit-dup-diff").textContent = `${audit.duplicates.resolved} Resolved`;
        
        // Rows Audit
        document.getElementById("audit-rows-before").textContent = audit.rows.before;
        document.getElementById("audit-rows-after").textContent = audit.rows.after;
        
        const rowDiff = audit.rows.diff;
        const rowBadge = document.getElementById("audit-rows-diff");
        if (rowDiff === 0) {
            rowBadge.textContent = "No Change";
            rowBadge.className = "audit-badge blue-badge";
        } else {
            rowBadge.textContent = `${Math.abs(rowDiff)} Dropped`;
            rowBadge.className = "audit-badge green-badge";
        }
        
        // Compute health quality scores
        const beforeScore = calculateAndRenderHealthScore(STATE.profile, STATE.anomalies, false);
        
        const totalCells = audit.rows.after * audit.columns.after;
        const cleanIssues = audit.missing_values.after + (audit.duplicates.after * audit.columns.after) + audit.outliers.after;
        const afterScore = Math.max(10, Math.round(100 * (1 - (cleanIssues / totalCells))));
        
        document.getElementById("export-score-before").textContent = `${beforeScore}%`;
        document.getElementById("export-score-after").textContent = `${afterScore}%`;
        
    } catch (err) {
        alert(`Validation report failed: ${err.message}`);
    }
}
