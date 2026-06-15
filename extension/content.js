// Kesiwa Browser Extension - Scam Protection for Kenya

const API_URL = 'http://localhost:8000/api/v1';

async function checkIdentifier(identifier, type) {
    try {
        const response = await fetch(`${API_URL}/check`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ identifier, identifier_type: type })
        });
        const result = await response.json();
        return result;
    } catch (error) {
        console.error('Kesiwa: Failed to check identifier', error);
        return null;
    }
}

function createWarningBanner(identifier, result) {
    const banner = document.createElement('div');
    banner.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        background: #fee2e2;
        border: 2px solid #ef4444;
        color: #991b1b;
        padding: 12px 16px;
        font-family: system-ui, sans-serif;
        font-size: 14px;
        z-index: 2147483647;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
    `;
    
    banner.innerHTML = `
        <div style="display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 18px;">🚨</span>
            <span><strong>SCAM ALERT:</strong> ${identifier} has been reported as a scam!</span>
        </div>
        <button id="kesiwa-close" style="background: #ef4444; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer;">Dismiss</button>
    `;
    
    document.body.insertBefore(banner, document.body.firstChild);
    
    document.getElementById('kesiwa-close').onclick = () => banner.remove();
}

function extractPhoneNumbers(text) {
    const phoneRegex = /(07|01|\+254)\d{8}/g;
    return text.match(phoneRegex) || [];
}

function detectAndWarn() {
    const textContent = document.body.innerText;
    const phones = extractPhoneNumbers(textContent);
    
    phones.slice(0, 3).forEach(async (phone) => {
        const result = await checkIdentifier(phone, 'phone');
        if (result?.is_scam) {
            createWarningBanner(phone, result);
        }
    });
    
    const allLinks = document.querySelectorAll('a[href]');
    allLinks.forEach(async (link) => {
        const href = link.href;
        if (href.startsWith('http')) {
            const result = await checkIdentifier(href, 'url');
            if (result?.is_scam) {
                link.style.border = '2px solid #ef4444';
                link.title = '⚠️ This link has been reported as a scam!';
            }
        }
    });
    
    const paybillInputs = document.querySelectorAll('input[name*="paybill" i], input[name*="till" i]');
    paybillInputs.forEach(input => {
        input.addEventListener('blur', async () => {
            const value = input.value;
            if (value && value.length >= 5) {
                const result = await checkIdentifier(value, 'paybill');
                if (result?.is_scam) {
                    input.style.borderColor = '#ef4444';
                    input.title = '⚠️ Warning: This Paybill has been reported as suspicious!';
                }
            }
        });
    });
}

// Run on page load
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', detectAndWarn);
} else {
    detectAndWarn();
}