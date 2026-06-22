const API_URL = 'http://localhost:5000';

// Universal fetch handler
async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };
    if (body) options.body = JSON.stringify(body);
    
    try {
        const res = await fetch(`${API_URL}${endpoint}`, options);
        return await res.json();
    } catch (err) {
        alert("Server error: " + err);
    }
}

// Check Role access
function checkAccess(allowedRoles) {
    const user = JSON.parse(localStorage.getItem('user'));
    if (!user || !allowedRoles.includes(user.role)) {
        alert("Access Denied");
        window.location.href = 'index.html';
    }
}

function logout() {
    localStorage.removeItem('user');
    window.location.href = 'index.html';
}