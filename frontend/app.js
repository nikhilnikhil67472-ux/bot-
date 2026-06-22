document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("campaignForm");
    const startBtn = document.getElementById("startBtn");
    const terminal = document.getElementById("terminal");
    const otpModal = document.getElementById("otpModal");
    const otpForm = document.getElementById("otpForm");
    const submitOtpBtn = document.getElementById("submitOtpBtn");
    
    // Store current username for OTP
    let currentUsername = "";
    
    // Connect to WebSocket for live logs
    // IMPORTANT: Change this URL to your Render backend URL once deployed
    const BACKEND_URL = "bot-3axs.onrender.com"; // e.g., "my-api.onrender.com"
    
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
                const msg = event.data;
                logToTerminal("Info", msg);
                
                // Check if backend is asking for OTP
                if (msg.includes("[ACTION_REQUIRED] OTP")) {
                    otpModal.classList.add("active");
                }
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
        ws.onmessage = (event) => {
            const msg = event.data;
            logToTerminal("Info", msg);
            if (msg.includes("[ACTION_REQUIRED] OTP")) {
                otpModal.classList.add("active");
            }
        };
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
        
        currentUsername = username; // Store for OTP use
        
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

    // Handle OTP Submission
    otpForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const code = document.getElementById("otpCode").value;
        submitOtpBtn.disabled = true;
        submitOtpBtn.innerText = "Verifying...";
        
        try {
            const apiUrl = isLocalhost ? `http://localhost:8000/api/submit-otp` : `https://${BACKEND_URL}/api/submit-otp`;
            const response = await fetch(apiUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    username: currentUsername,
                    code: code
                })
            });
            
            if (response.ok) {
                otpModal.classList.remove("active");
                logToTerminal("Success", "OTP Submitted successfully!");
                document.getElementById("otpCode").value = "";
            } else {
                logToTerminal("Error", "Failed to submit OTP to backend.");
            }
        } catch (error) {
            logToTerminal("Error", `OTP API error: ${error.message}`);
        } finally {
            submitOtpBtn.disabled = false;
            submitOtpBtn.innerText = "Verify & Continue";
        }
    });
});
