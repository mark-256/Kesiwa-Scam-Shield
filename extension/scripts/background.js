chrome.runtime.onInstalled.addListener(() => {
    console.log('Kesiwa Scam Shield installed');
    
    chrome.storage.sync.set({
        enabled: true,
        showNotifications: true,
        autoCheck: true
    });
});

chrome.webNavigation.onCommitted.addListener(async (details) => {
    if (details.frameId === 0) {
        const url = new URL(details.url);
        
        const response = await fetch('http://localhost:8000/api/v1/check', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                identifier: url.hostname,
                identifier_type: 'url'
            })
        });
        
        const result = await response.json();
        
        if (result.is_scam) {
            chrome.tabs.update(details.tabId, {
                url: chrome.runtime.getURL('warning.html') + `?url=${encodeURIComponent(url.hostname)}&reports=${result.report_count}`
            });
        }
    }
});