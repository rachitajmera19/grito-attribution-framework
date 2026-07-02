// app.js - Marketing Attribution Dashboard Logic
document.addEventListener("DOMContentLoaded", () => {
    // Check if data is loaded
    if (typeof ATTRIBUTION_DATA === 'undefined') {
        console.error("ATTRIBUTION_DATA is not defined. Make sure data.js is loaded first.");
        return;
    }

    const data = ATTRIBUTION_DATA;
    let activeModel = 'markov'; // Default model
    let conversionsChart = null;
    let roasChart = null;

    // DOM Elements
    const kpiUsers = document.getElementById("kpi-users");
    const kpiConversions = document.getElementById("kpi-conversions");
    const kpiRevenue = document.getElementById("kpi-revenue");
    const kpiSpend = document.getElementById("kpi-spend");
    
    const performanceTableBody = document.querySelector("#performance-table tbody");
    const activeModelDisplay = document.getElementById("active-model-display");
    
    const overviewSection = document.getElementById("overview-section");
    const insightsSection = document.getElementById("insights-section");
    const transitionSection = document.getElementById("transition-section");
    
    const btnMenuOverview = document.getElementById("btn-menu-overview");
    const btnMenuAttribution = document.getElementById("btn-menu-attribution"); // Re-routes to Overview tab with scroll
    const btnMenuTransition = document.getElementById("btn-menu-transition");
    const btnMenuInsights = document.getElementById("btn-menu-insights");
    
    const transitionMatrixTable = document.getElementById("transition-matrix-table");

    // Initialize Blended KPIs
    kpiUsers.textContent = data.summary.total_users.toLocaleString();
    kpiConversions.textContent = data.summary.total_conversions.toLocaleString() + ` (${(data.summary.conversion_rate * 100).toFixed(2)}%)`;
    kpiRevenue.textContent = `₹${data.summary.total_revenue.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
    kpiSpend.textContent = `₹${data.summary.total_spend.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;

    // --- Tab Navigation ---
    function switchTab(targetTab) {
        // Remove active class from all menu items
        document.querySelectorAll(".menu-item").forEach(item => item.classList.remove("active"));
        
        // Hide all sections
        overviewSection.classList.remove("active");
        insightsSection.classList.remove("active");
        transitionSection.classList.remove("active");
        
        if (targetTab === 'overview') {
            btnMenuOverview.classList.add("active");
            overviewSection.classList.add("active");
        } else if (targetTab === 'insights') {
            btnMenuInsights.classList.add("active");
            insightsSection.classList.add("active");
        } else if (targetTab === 'transition') {
            btnMenuTransition.classList.add("active");
            transitionSection.classList.add("active");
        }
    }

    btnMenuOverview.addEventListener("click", (e) => {
        e.preventDefault();
        switchTab('overview');
    });

    btnMenuInsights.addEventListener("click", (e) => {
        e.preventDefault();
        switchTab('insights');
    });

    btnMenuTransition.addEventListener("click", (e) => {
        e.preventDefault();
        switchTab('transition');
    });

    btnMenuAttribution.addEventListener("click", (e) => {
        e.preventDefault();
        switchTab('overview');
        // Smooth scroll to the selector card
        document.querySelector(".selector-card").scrollIntoView({ behavior: 'smooth' });
    });

    // --- Model Change Handler ---
    document.querySelectorAll(".model-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            // Remove active from other buttons
            document.querySelectorAll(".model-btn").forEach(b => b.classList.remove("active"));
            
            // Set active
            const clickedBtn = e.target.closest(".model-btn");
            clickedBtn.classList.add("active");
            
            activeModel = clickedBtn.dataset.model;
            
            // Recalculate table and charts
            updateDashboard();
        });
    });

    // --- Helper Functions to Format Metrics ---
    const formatCurrency = (val) => `₹${parseFloat(val).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
    const formatInt = (val) => parseInt(val).toLocaleString();
    const formatPercent = (val) => `${(parseFloat(val) * 100).toFixed(2)}%`;
    const formatROAS = (val) => `${parseFloat(val).toFixed(2)}x`;

    // --- Update Table & Dynamic Elements ---
    function updateDashboard() {
        const modelNames = {
            'markov': 'Markov Chain (Data-Driven)',
            'lta': 'Last-Touch Attribution',
            'fta': 'First-Touch Attribution',
            'linear': 'Linear Attribution',
            'ushaped': 'Position-Based (U-Shaped)'
        };

        activeModelDisplay.textContent = `Model: ${modelNames[activeModel]}`;
        
        // Clear table body
        performanceTableBody.innerHTML = "";
        
        // Populate table rows
        data.channels.forEach(ch => {
            const tr = document.createElement("tr");
            
            // Extract model-specific metrics
            const conv = ch[`${activeModel}_conversions`].toFixed(1);
            const rev = formatCurrency(ch[`${activeModel}_revenue`]);
            const cac = ch[`${activeModel}_cac`] > 0 ? formatCurrency(ch[`${activeModel}_cac`]) : "—";
            const roas = ch.spend > 0 ? formatROAS(ch[`${activeModel}_roas`]) : "—";
            
            tr.innerHTML = `
                <td class="channel-name">${ch.channel}</td>
                <td>${ch.spend > 0 ? formatCurrency(ch.spend) : "—"}</td>
                <td>${formatInt(ch.impressions)}</td>
                <td>${formatInt(ch.clicks)}</td>
                <td>${formatPercent(ch.ctr)}</td>
                <td><strong>${conv}</strong></td>
                <td>${rev}</td>
                <td>${cac}</td>
                <td><span class="badge ${ch[`${activeModel}_roas`] > 1 ? 'positive' : 'negative'}">${roas}</span></td>
            `;
            performanceTableBody.appendChild(tr);
        });

        // Update ROAS Chart
        updateRoasChart();
    }

    // --- Chart.js Initializations ---
    function initConversionsChart() {
        const ctx = document.getElementById("conversionsChart").getContext("2d");
        const labels = data.channels.map(ch => ch.channel);
        
        const ftaData = data.channels.map(ch => ch.fta_conversions);
        const ltaData = data.channels.map(ch => ch.lta_conversions);
        const linearData = data.channels.map(ch => ch.linear_conversions);
        const ushapedData = data.channels.map(ch => ch.ushaped_conversions);
        const markovData = data.channels.map(ch => ch.markov_conversions);

        conversionsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    { label: 'First Touch', data: ftaData, backgroundColor: 'rgba(6, 182, 212, 0.6)', borderColor: '#06b6d4', borderWidth: 1 },
                    { label: 'Last Touch', data: ltaData, backgroundColor: 'rgba(244, 63, 94, 0.6)', borderColor: '#f43f5e', borderWidth: 1 },
                    { label: 'Linear', data: linearData, backgroundColor: 'rgba(245, 158, 11, 0.6)', borderColor: '#f59e0b', borderWidth: 1 },
                    { label: 'U-Shaped', data: ushapedData, backgroundColor: 'rgba(16, 185, 129, 0.6)', borderColor: '#10b981', borderWidth: 1 },
                    { label: 'Markov Chain', data: markovData, backgroundColor: 'rgba(139, 92, 246, 0.8)', borderColor: '#8b5cf6', borderWidth: 1.5 }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#94a3b8', font: { family: 'Inter' } } }
                },
                scales: {
                    x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255, 255, 255, 0.05)' } },
                    y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255, 255, 255, 0.05)' } }
                }
            }
        });
    }

    function initRoasChart() {
        const ctx = document.getElementById("roasChart").getContext("2d");
        
        // Filter only paid channels for ROAS calculation
        const paidChannels = data.channels.filter(ch => ch.spend > 0);
        const labels = paidChannels.map(ch => ch.channel);
        const roasValues = paidChannels.map(ch => ch[`${activeModel}_roas`]);

        roasChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Return on Ad Spend (ROAS)',
                    data: roasValues,
                    backgroundColor: [
                        'rgba(99, 102, 241, 0.7)',
                        'rgba(6, 182, 212, 0.7)',
                        'rgba(139, 92, 246, 0.7)'
                    ],
                    borderColor: [
                        '#6366f1',
                        '#06b6d4',
                        '#8b5cf6'
                    ],
                    borderWidth: 1.5,
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255, 255, 255, 0.05)' } },
                    y: { 
                        ticks: { color: '#94a3b8' }, 
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        title: { display: true, text: 'ROAS (Multiplier)', color: '#94a3b8' }
                    }
                }
            }
        });
    }

    function updateRoasChart() {
        if (!roasChart) return;
        
        const paidChannels = data.channels.filter(ch => ch.spend > 0);
        const roasValues = paidChannels.map(ch => ch[`${activeModel}_roas`]);
        
        roasChart.data.datasets[0].data = roasValues;
        roasChart.update();
    }

    // --- Heatmap Table Renderer ---
    function renderTransitionMatrix() {
        const matrix = data.transition_matrix;
        if (!matrix) return;
        
        const channels = data.channels.map(ch => ch.channel);
        const statesFrom = ['Start'].concat(channels);
        const statesTo = channels.concat(['Conversion', 'Null']);
        
        // Build Header
        let html = `<thead><tr><th>From \\ To</th>`;
        statesTo.forEach(s => {
            html += `<th>${s}</th>`;
        });
        html += `</tr></thead><tbody>`;
        
        // Build Rows
        statesFrom.forEach(sFrom => {
            html += `<tr><td class="state-label">${sFrom}</td>`;
            statesTo.forEach(sTo => {
                const prob = matrix[sFrom] ? (matrix[sFrom][sTo] || 0.0) : 0.0;
                
                // Color mapping: higher probability = deeper indigo/purple
                const alpha = Math.min(prob * 1.5, 0.95);
                const bgColor = prob > 0 ? `rgba(99, 102, 241, ${alpha})` : 'transparent';
                const textColor = alpha > 0.45 ? '#ffffff' : 'var(--text-secondary)';
                const borderStyle = prob > 0 ? `1px solid rgba(99, 102, 241, 0.25)` : 'var(--border-color)';
                
                html += `<td class="heatmap-val" style="background-color: ${bgColor}; color: ${textColor}; border: ${borderStyle}; font-weight: ${prob > 0.1 ? '600' : '400'}">
                    ${prob > 0 ? (prob * 100).toFixed(2) + '%' : '0.00%'}
                </td>`;
            });
            html += `</tr>`;
        });
        html += `</tbody>`;
        
        transitionMatrixTable.innerHTML = html;
    }

    // --- Run Dashboard Setup ---
    initConversionsChart();
    initRoasChart();
    updateDashboard();
    renderTransitionMatrix();
});
