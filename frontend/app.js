document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("campaignForm");
    const startBtn = document.getElementById("startBtn");
    const terminal = document.getElementById("terminal");
    
    // Connect to WebSocket for live logs
    // IMPORTANT: Change this URL to your Render backend URL once deployed
    const BACKEND_URL = "ig-cloud-backend.onrender.com"; // e.g., "my-api.onrender.com"
    
    // Check if running on localhost for testing
    const isLocalhost = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" || !window.location.hostname;
    
    const wsUrl = isLocalhost ? `ws://localhost:8000/ws/logs` : `wss://${BACKEND_URL}/ws/logs`;
    let ws;

    function connectWebSocket() {
        try {
            ws = new WebSocket(wsUrl);
            
            ws.onopen = () => {
                logToTerminal("System", "WebSocket connected. Listening for background logs...");
            };
            
            ws.onmessage = (event) => {
                logToTerminal("Info", event.data);
            };
            
            ws.onclose = () => {
                logToTerminal("Error", "WebSocket disconnected. Reconnecting in 5s...");
                setTimeout(connectWebSocket, 5000);
            };
        } catch (e) {
            logToTerminal("Error", "Failed to connect to WebSocket server.");
        }
    }
    
    // Fallback to localhost if window.location.hostname is empty (e.g. file:// protocol)
    if (!window.location.hostname || window.location.hostname === "") {
        ws = new WebSocket(`ws://localhost:8000/ws/logs`);
        ws.onopen = () => logToTerminal("System", "WebSocket connected to localhost:8000");
        ws.onmessage = (event) => logToTerminal("Info", event.data);
    } else {
        connectWebSocket();
    }

    function logToTerminal(type, message) {
        const entry = document.createElement("div");
        entry.className = `log-entry ${type.toLowerCase()}`;
        
        const timestamp = new Date().toLocaleTimeString();
        entry.innerHTML = `[${timestamp}] ${message}`;
        
        terminal.appendChild(entry);
        terminal.scrollTop = terminal.scrollHeight;
    }

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const keyword = document.getElementById("keyword").value;
        const message = document.getElementById("message").value;
        
        startBtn.disabled = true;
        startBtn.innerText = "Launching...";
        
        logToTerminal("Info", `Submitting campaign request for keyword: "${keyword}"`);
        
        try {
            // Point to backend API
            const apiUrl = isLocalhost ? `http://localhost:8000/api/campaigns` : `https://${BACKEND_URL}/api/campaigns`;
            
            const response = await fetch(apiUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    username,
                    password,
                    keyword,
                    message_template: message
                })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                logToTerminal("Success", "Campaign successfully queued in background!");
                form.reset();
            } else {
                logToTerminal("Error", `Failed to launch: ${data.detail || "Unknown error"}`);
            }
        } catch (error) {
            logToTerminal("Error", `API connection failed: ${error.message}`);
        } finally {
            startBtn.disabled = false;
            startBtn.innerText = "Launch Campaign";
        }
    });
});
