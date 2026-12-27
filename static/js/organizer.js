/**
 * Photo Organizer - Frontend Logic & Interactive Batch Renaming Table
 */

let organizerMatchedFiles = [];
let organizerFilePairs = [];
let organizerSourcePath = '';
let organizerSelectedFile = '';
let organizerOperationMode = 'inplace';
let isOrganizerProcessing = false;

// Browse Source
async function browseOrganizerSource() {
  try {
    const chosen = await browseFolder("Select Source Folder with Film Scans");
    if (chosen) {
      document.getElementById('organizer-source-input').value = chosen;
      lastActiveFolderPath = chosen;
      loadOrganizerFolder(chosen);
    }
  } catch (err) {
    showToast("Error opening folder picker.", "error");
  }
}

// Browse Output
async function browseOrganizerOutput() {
  try {
    const chosen = await browseFolder("Select Destination Directory for Safe Copy");
    if (chosen) {
      document.getElementById('organizer-output-input').value = chosen;
    }
  } catch (err) {
    showToast("Error opening folder picker.", "error");
  }
}

// Load & Analyze Folder
async function loadOrganizerFolder(folderPath) {
  if (!folderPath) return;

  try {
    const res = await fetch('/api/organizer/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ folder_path: folderPath })
    });
    const data = await res.json();

    if (data.error) {
      showToast(`Error: ${data.error}`, "error");
      return;
    }

    organizerSourcePath = data.folder_path;
    organizerMatchedFiles = data.files || [];
    organizerFilePairs = data.pairs || [];

    document.getElementById('organizer-date-input').value = data.date_str || '';
    document.getElementById('organizer-film-input').value = data.film_stock || '';

    renderOrganizerTable();
    updateOrganizerUI();
    updateFolderPreviewText();

    if (organizerMatchedFiles.length > 0) {
      selectOrganizerRow(organizerMatchedFiles[0]);
    }

    showToast(`Detected ${organizerMatchedFiles.length} photos in roll.`, "success");
  } catch (err) {
    showToast("Failed to analyze folder.", "error");
  }
}

// Reactively Recalculate New Names (instant, local, matches Python rules)
function onOrganizerMetaChanged() {
  const dateStr = document.getElementById('organizer-date-input').value.trim();
  const filmStock = document.getElementById('organizer-film-input').value.trim();
  const reverseOrder = document.getElementById('organizer-reverse-chk').checked;

  updateFolderPreviewText();

  if (organizerMatchedFiles.length === 0) {
    updateOrganizerUI();
    return;
  }

  const plan = formatRollPlan(organizerMatchedFiles, dateStr, filmStock, reverseOrder);
  organizerFilePairs = plan.pairs;
  renderOrganizerTable();
  updateOrganizerUI();

  if (organizerSelectedFile) {
    const pair = organizerFilePairs.find(p => p.original === organizerSelectedFile);
    if (pair) {
      document.getElementById('info-new-name').textContent = pair.new_name;
    }
  }
}

function updateFolderPreviewText() {
  const date = document.getElementById('organizer-date-input').value.trim() || 'YYYY-MM-DD';
  const film = document.getElementById('organizer-film-input').value.trim();
  const preview = sanitizeFilename(film ? `isopatrusute_${date}_${film}` : `isopatrusute_${date}`);
  const el = document.getElementById('folder-preview-inplace');
  if (el) el.textContent = preview;
}

// Operation Mode Switcher
function onOperationModeChanged(mode) {
  organizerOperationMode = mode;

  document.getElementById('mode-card-inplace').classList.toggle('active', mode === 'inplace');
  document.getElementById('mode-card-copy').classList.toggle('active', mode === 'copy');

  const outputGroup = document.getElementById('organizer-output-group');
  const btn = document.getElementById('process-organizer-btn');

  if (mode === 'inplace') {
    outputGroup.classList.add('is-inactive');
    btn.textContent = 'Rename Files';
  } else {
    outputGroup.classList.remove('is-inactive');
    btn.textContent = 'Copy Files';
  }
}

// Render Table
function renderOrganizerTable() {
  const tbody = document.getElementById('organizer-tbody');
  tbody.innerHTML = '';

  window.organizerMatchedFiles = organizerMatchedFiles;
  window.organizerSelectedFile = organizerSelectedFile;
  window.selectOrganizerRow = selectOrganizerRow;

  if (organizerFilePairs.length === 0) {
    tbody.innerHTML = `
      <tr class="empty-row">
        <td colspan="4">
          <div class="empty-guide">
            <svg class="empty-icon" width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.25" aria-hidden="true">
              <rect x="3" y="6" width="26" height="20" rx="1" />
              <path d="M8 6v20M24 6v20M3 11h5M3 16h5M3 21h5M24 11h5M24 16h5M24 21h5" />
            </svg>
            <div class="empty-title">No scans loaded</div>
            <p class="empty-desc">Drop or browse a folder to preview standardized archival names.</p>
            <div class="empty-patterns">
              <code>isopatrusute_YYYY-MM-DD_Film-Stock</code>
              <code>order-12345_YYYY-MM-DD_Film-Stock</code>
              <code>YYYY-MM-DD_Film-Stock</code>
            </div>
          </div>
        </td>
      </tr>`;
    return;
  }

  organizerFilePairs.forEach((pair, idx) => {
    const tr = document.createElement('tr');
    tr.dataset.filename = pair.original;
    if (pair.original === organizerSelectedFile) {
      tr.classList.add('selected');
    }

    tr.innerHTML = `
      <td class="col-index">${idx + 1}</td>
      <td title="${escapeHtml(pair.original)}"><code>${escapeHtml(pair.original)}</code></td>
      <td class="col-arrow" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M3 8h10M9 4l4 4-4 4"/></svg></td>
      <td class="mono-target" title="${escapeHtml(pair.new_name)}">${escapeHtml(pair.new_name)}</td>
    `;

    tr.addEventListener('click', () => {
      selectOrganizerRow(pair.original);
    });

    tbody.appendChild(tr);
  });
}

function selectOrganizerRow(filename) {
  organizerSelectedFile = filename;
  window.organizerSelectedFile = filename;

  document.querySelectorAll('#organizer-tbody tr').forEach(r => {
    r.classList.toggle('selected', r.dataset.filename === filename);
  });

  const fullPath = `${organizerSourcePath}/${filename}`;
  const thumbImg = document.getElementById('organizer-thumb-img');
  const placeholder = document.getElementById('organizer-thumb-placeholder');
  const infoBox = document.getElementById('organizer-selected-info');

  thumbImg.src = `/api/thumbnail?path=${encodeURIComponent(fullPath)}&size=300`;
  thumbImg.style.display = 'block';
  placeholder.style.display = 'none';
  infoBox.style.display = 'block';

  document.getElementById('info-original-name').textContent = filename;
  const pair = organizerFilePairs.find(p => p.original === filename);
  document.getElementById('info-new-name').textContent = pair ? pair.new_name : '';
}

function updateOrganizerUI() {
  const count = organizerMatchedFiles.length;
  document.getElementById('organizer-badge').textContent = count;
  document.getElementById('organizer-count-tag').textContent = `${count} photo${count !== 1 ? 's' : ''}`;

  const filmStock = document.getElementById('organizer-film-input').value.trim();
  const canProcess = count > 0 && filmStock.length > 0 && !isOrganizerProcessing;

  document.getElementById('process-organizer-btn').disabled = !canProcess;
  document.getElementById('organizer-status-text').textContent = 
    count > 0 ? `${count} photo${count !== 1 ? 's' : ''} ready to standardize.` : 'Select a folder to begin organizing.';
}

// Processing
function startOrganizerProcessing() {
  if (organizerMatchedFiles.length === 0 || isOrganizerProcessing) return;

  const dateStr = document.getElementById('organizer-date-input').value.trim();
  const filmStock = document.getElementById('organizer-film-input').value.trim();

  if (!dateStr || !filmStock) {
    showToast("Please make sure Date and Film Stock are filled.", "error");
    return;
  }

  const invalidChars = /[<>:"/\\|?*]/;
  if (invalidChars.test(filmStock)) {
    showToast("Film Stock contains invalid filesystem characters (< > : \" / \\ | ? *)", "error");
    return;
  }

  const targetFolderName = `isopatrusute_${dateStr}_${filmStock}`;

  if (organizerOperationMode === 'inplace') {
    showConfirmModal(
      "Confirm Rename In-Place",
      `<p>This will rename all <strong>${organizerMatchedFiles.length}</strong> photos in-place and rename the folder to:</p>
       <div class="modal-path-box"><code>${escapeHtml(targetFolderName)}</code></div>
       <p>Proceed with renaming?</p>`,
      () => executeOrganizerBatch()
    );
  } else {
    executeOrganizerBatch();
  }
}

async function executeOrganizerBatch() {
  isOrganizerProcessing = true;
  document.getElementById('process-organizer-btn').disabled = true;
  document.getElementById('organizer-progress-container').style.display = 'block';
  document.getElementById('organizer-progress-bar').style.width = '0%';
  document.getElementById('organizer-status-text').textContent = 'Starting photo batch processing...';

  const dateStr = document.getElementById('organizer-date-input').value.trim();
  const filmStock = document.getElementById('organizer-film-input').value.trim();
  const reverseOrder = document.getElementById('organizer-reverse-chk').checked;
  const outputParent = document.getElementById('organizer-output-input').value.trim();

  try {
    const data = await runPolledJob({
      prefix: 'org',
      onProgress: (pct, msg) => {
        document.getElementById('organizer-progress-bar').style.width = `${pct}%`;
        if (msg) document.getElementById('organizer-status-text').textContent = msg;
      },
      run: async (jobId) => {
        const res = await fetch('/api/organizer/process', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            mode: organizerOperationMode,
            source_path: organizerSourcePath,
            output_parent: outputParent,
            date_str: dateStr,
            film_stock: filmStock,
            reverse_order: reverseOrder,
            files: organizerMatchedFiles,
            job_id: jobId
          })
        });
        return await res.json();
      }
    });

    document.getElementById('organizer-progress-bar').style.width = '100%';

    if (data && !data.error) {
      const actionName = organizerOperationMode === 'inplace' ? 'Renamed' : 'Copied';
      const errCount = data.error_count || 0;
      const errList = Array.isArray(data.errors) ? data.errors : [];
      const hasFolderWarning = organizerOperationMode === 'inplace' && data.folder_renamed === false && errList.length > 0;
      const hasWarnings = errCount > 0 || hasFolderWarning;

      if (hasWarnings) {
        showToast(`${actionName} ${data.success_count} photo(s) with ${errList.length || errCount} issue(s).`, "error", 6000);
      } else {
        showToast(`Successfully ${actionName.toLowerCase()} ${data.success_count} photos! Automatically loaded into Contact Sheet.`, "success", 5000);
      }

      const newPath = data.final_folder_path || organizerSourcePath;
      lastActiveFolderPath = newPath;

      if (window.loadContactFolder) {
        window.loadContactFolder(newPath);
      }

      resetOrganizerState();

      const errorSummaryHtml = errList.length > 0
        ? `<div class="modal-path-box" style="margin-top: 10px; color: var(--danger, #ef4444);">
             <strong>${errList.length} warning(s):</strong><br>
             ${errList.slice(0, 5).map(e => escapeHtml(e)).join('<br>')}
           </div>`
        : '';

      showConfirmModal(
        hasWarnings ? "Completed With Warnings" : "Operation Completed",
        `<p style="margin-bottom: 8px;">${actionName} <strong>${data.success_count}</strong> photo(s) into:</p>
         <div class="modal-path-box">
           <code>${escapeHtml(newPath)}</code>
         </div>
         ${errorSummaryHtml}
         <p style="margin-top: 10px; font-size: 12px;">
           <strong>Loaded into Contact Sheet.</strong>
         </p>`,
        () => {
          switchMainTab('contact');
        },
        "Go to Contact Sheet"
      );
    } else {
      const err = data?.error || "Processing failed";
      showToast(`Error: ${err}`, "error");
      document.getElementById('organizer-status-text').textContent = `Failed: ${err}`;
    }
  } catch (err) {
    showToast("Processing failed: " + (err.message || err), "error");
  } finally {
    isOrganizerProcessing = false;
    updateOrganizerUI();
    setTimeout(() => {
      document.getElementById('organizer-progress-container').style.display = 'none';
      document.getElementById('organizer-progress-bar').style.width = '0%';
    }, 2500);
  }
}

// Reset / Clear Organizer state after operation
function resetOrganizerState() {
  organizerMatchedFiles = [];
  organizerFilePairs = [];
  organizerSourcePath = '';
  organizerSelectedFile = '';

  document.getElementById('organizer-source-input').value = '';
  document.getElementById('organizer-output-input').value = '';
  document.getElementById('organizer-date-input').value = '';
  document.getElementById('organizer-film-input').value = '';
  document.getElementById('organizer-reverse-chk').checked = false;

  document.getElementById('organizer-badge').textContent = '0';
  document.getElementById('organizer-count-tag').textContent = '0 photos';
  const folderPreview = document.getElementById('folder-preview-inplace');
  if (folderPreview) folderPreview.textContent = 'isopatrusute_...';

  // Clear thumbnail preview
  const thumbImg = document.getElementById('organizer-thumb-img');
  const thumbPlaceholder = document.getElementById('organizer-thumb-placeholder');
  const selectedInfo = document.getElementById('organizer-selected-info');
  if (thumbImg) { thumbImg.src = ''; thumbImg.style.display = 'none'; }
  if (thumbPlaceholder) thumbPlaceholder.style.display = 'flex';
  if (selectedInfo) selectedInfo.style.display = 'none';

  renderOrganizerTable();
  updateOrganizerUI();
  document.getElementById('organizer-status-text').textContent = 'Ready. Select or drop a folder to begin organizing.';
}

window.resetOrganizerState = resetOrganizerState;

// Drag & Drop Setup
document.addEventListener('DOMContentLoaded', () => {
  bindDropzone('organizer-dropzone', (result) => {
    document.getElementById('organizer-source-input').value = result.folderPath;
    lastActiveFolderPath = result.folderPath;
    loadOrganizerFolder(result.folderPath);
    showToast(`Loaded ${result.count ? result.count + ' ' : ''}photos into Organizer!`, 'success');
  });
});
