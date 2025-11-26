const API_BASE = "http://18.191.166.248:8000";

function showMessage(msg, section) {
    let map = {
        fileSection: 'message-files',
        accessSection: 'message-access',
        grantSection: 'message-grant',
        files: 'message-files',
        access: 'message-access',
        grant: 'message-grant'
    };
    if (!section) {
        if (document.getElementById('fileSection').style.display === 'block') section = 'fileSection';
        else if (document.getElementById('accessSection').style.display === 'block') section = 'accessSection';
        else if (document.getElementById('grantSection').style.display === 'block') section = 'grantSection';
    }
    Object.values(map).forEach(id => {
        const el = document.getElementById(id);
        if (el) el.textContent = '';
    });
    if (map[section]) {
        document.getElementById(map[section]).textContent = msg;
    }
}

function loadFiles() {
    const clientId = document.getElementById("ownerUserId").value.trim();
    if (!clientId) {
        showMessage("Please enter a user ID.", 'fileSection');
        return;
    }
    fetch(`${API_BASE}/filelist?client_id=${clientId}`)
        .then(res => res.json())
        .then(data => {
            if (data.files && data.files.length > 0) {
                const fileList = document.getElementById("fileList");
                fileList.innerHTML = "";
                data.files.forEach(f => {
                    const li = document.createElement("li");
                    let details = `<b>${f.file_name}</b>`;
                    if (f.size !== undefined && f.size !== null) {
                        details += ` <span style='color:#888;font-size:0.97em;'>(Size: ${f.size} bytes)</span>`;
                    }
                    if (f.last_modified_str) {
                        details += ` <span style='color:#888;font-size:0.97em;'>(Modified: ${f.last_modified_str})</span>`;
                    }
                    details += ` <button class='delete-btn' onclick=\"deleteFileFromList('${f.file_name}')\">Delete</button>`;
                    li.innerHTML = details;
                    fileList.appendChild(li);
                });
                showMessage("", 'fileSection');
            } else {
                document.getElementById("fileList").innerHTML = "";
                showMessage("No files found for this user.", 'fileSection');
            }
        })
        .catch(() => showMessage("Failed to load files.", 'fileSection'));
}

function deleteFileFromList(fileName) {
    const clientId = document.getElementById("ownerUserId").value.trim();
    if (!fileName || !clientId) {
        showMessage("User ID required.", 'fileSection');
        return;
    }
    if (!confirm(`Delete ${fileName}?`)) return;
    fetch(`${API_BASE}/deletefile?file_name=${encodeURIComponent(fileName)}&client_id=${clientId}`, {
        method: "DELETE"
    })
        .then(res => res.json())
        .then(data => {
            showMessage(data.message || data.error || "Done", 'fileSection');
            loadFiles();
        })
        .catch(() => showMessage("Failed to delete file.", 'fileSection'));
}

function requestAccess() {
    const fileName = document.getElementById("accessFileName").value.trim();
    const clientId = document.getElementById("fileOwnerId").value.trim();
    const requesterId = document.getElementById("requesterId").value.trim();
    if (!fileName || !clientId || !requesterId) {
        showMessage("All fields are required.", 'accessSection');
        return;
    }
    fetch(`${API_BASE}/accessrequest?file_name=${encodeURIComponent(fileName)}&client_id=${encodeURIComponent(clientId)}&requester_id=${encodeURIComponent(requesterId)}`, {
        method: "POST"
    })
        .then(res => res.json())
        .then(data => {
            showMessage(data.message || data.error || "Done", 'accessSection');
        })
        .catch(() => showMessage("Failed to request access.", 'accessSection'));
}

function loadRequests() {
    const ownerId = document.getElementById("grantOwnerId").value.trim();
    if (!ownerId) {
        showMessage("Please enter a user ID.", 'grantSection');
        return;
    }
    fetch(`${API_BASE}/allrequests?client_id=${encodeURIComponent(ownerId)}`)
        .then(res => res.json())
        .then(data => {
            const container = document.getElementById("requestsContainer");
            container.innerHTML = "";
            if (!data.requests || data.requests.length === 0) {
                container.innerHTML = '<div style="color:#888;">No requests for this user.</div>';
                return;
            }
            data.requests.forEach(req => {
                const card = document.createElement('div');
                card.className = 'request-card';
                let statusHtml = req.status ? '<span style="color:green">Granted</span>' : '<span style="color:orange">Pending</span>';
                let btns = `
                    <div class="grant-btns">
                        <button ${req.status ? 'disabled' : ''} onclick="handleGrantDeny('${req.file_name}','${ownerId}','${req.recipient_id}',true)">Grant</button>
                        <button ${req.status ? 'disabled' : ''} onclick="handleGrantDeny('${req.file_name}','${ownerId}','${req.recipient_id}',false)">Deny</button>
                        ${req.status ? `<button style='background:#e74c3c;' onclick="handleRevokeAccess('${req.file_name}','${ownerId}','${req.recipient_id}')">Revoke</button>` : ''}
                    </div>
                `;
                card.innerHTML = `
                    <div><b>File:</b> ${req.file_name}</div>
                    <div><b>Requester:</b> ${req.recipient_id}</div>
                    <div><b>Status:</b> ${statusHtml}</div>
                    ${btns}
                `;
                container.appendChild(card);
            });
        })
        .catch(() => showMessage("Failed to load requests.", 'grantSection'));
}

function handleGrantDeny(fileName, ownerId, requesterId, grant) {
    fetch(`${API_BASE}/accesscontrol?file_name=${encodeURIComponent(fileName)}&owner_id=${encodeURIComponent(ownerId)}&requester_id=${encodeURIComponent(requesterId)}&grant=${grant}`, {
        method: "POST"
    })
        .then(res => res.json())
        .then(data => {
            showMessage(data.message || data.error || "Done", 'grantSection');
            loadRequests();
        })
        .catch(() => showMessage("Failed to process request.", 'grantSection'));
}

function handleRevokeAccess(fileName, ownerId, requesterId) {
    fetch(`${API_BASE}/revokeaccess?file_name=${encodeURIComponent(fileName)}&owner_id=${encodeURIComponent(ownerId)}&requester_id=${encodeURIComponent(requesterId)}`)
        .then(res => res.json())
        .then(data => {
            showMessage(data.message || data.error || "Done", 'grantSection');
            loadRequests();
        })
        .catch(() => showMessage("Failed to revoke access.", 'grantSection'));
}
