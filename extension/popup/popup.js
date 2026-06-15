const API_BASE = 'http://localhost:8000/api/v1';

async function getCurrentTab() {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    return tab;
}

async function checkCurrentSite() {
    const tab = await getCurrentTab();
    const url = new URL(tab.url);
    document.getElementById('currentUrl').textContent = url.hostname;
    
    const response = await fetch(`${API_BASE}/check`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            identifier: url.hostname,
            identifier_type: 'url'
        })
    });
    
    const result = await response.json();
    const statusDiv = document.getElementById('statusMessage');
    
    if (result.is_scam) {
        statusDiv.innerHTML = `⚠️ WARNING: This site has been reported as a scam!<br>
                               Reports: ${result.report_count}<br>
                               Type: ${result.scam_type}`;
        document.getElementById('currentSiteStatus').classList.add('warning');
        document.getElementById('currentSiteStatus').classList.remove('safe');
        
        chrome.notifications.create({
            type: 'basic',
            iconUrl: 'icons/icon128.png',
            title: 'Kesiwa Scam Alert!',
            message: `Warning: ${url.hostname} has been reported as a scam site.`,
            priority: 2
        });
    } else {
        statusDiv.innerHTML = '✅ This site appears safe';
        document.getElementById('currentSiteStatus').classList.add('safe');
        document.getElementById('currentSiteStatus').classList.remove('warning');
    }
}

async function checkIdentifier() {
    const input = document.getElementById('checkInput').value;
    if (!input) return;
    
    let identifier = input;
    let type = 'phone';
    
    if (input.toLowerCase().includes('paybill')) {
        type = 'paybill';
        identifier = input.replace(/paybill/i, '').trim();
    }
    
    const response = await fetch(`${API_BASE}/check`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ identifier, identifier_type: type })
    });
    
    const result = await response.json();
    const resultDiv = document.getElementById('checkResult');
    
    if (result.is_scam) {
        resultDiv.innerHTML = `
            <div class="status-card warning" style="margin-top: 10px;">
                <strong>🚨 SCAM ALERT!</strong><br>
                This ${type} has ${result.report_count} reports.<br>
                DO NOT send money or share personal info!
            </div>
        `;
    } else {
        resultDiv.innerHTML = `
            <div class="status-card safe" style="margin-top: 10px;">
                ✅ No scam reports found for this ${type}.
                <br><small>Always stay vigilant!</small>
            </div>
        `;
    }
}

function reportScam() {
    chrome.tabs.create({ url: 'https://t.me/KesiwaBot' });
}

document.getElementById('checkBtn').addEventListener('click', checkIdentifier);
document.getElementById('reportBtn').addEventListener('click', reportScam);
document.getElementById('statsLink').addEventListener('click', () => {
    chrome.tabs.create({ url: 'http://localhost:8501' });
});
document.getElementById('shareLink').addEventListener('click', () => {
    alert('Share this extension with friends and family to protect them!');
});

checkCurrentSite();