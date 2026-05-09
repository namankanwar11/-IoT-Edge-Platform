class Observatory {
    constructor() {
        this.initCharts();
    }

    initCharts() {
        // High-level chart setups would go here, referencing canvases from the DOM.
        // We assume Chart.js is loaded in the HTML.
        const defaultOptions = {
            responsive: true,
            maintainAspectRatio: false,
        };

        // Example: System Resource Timeline
        const ctxSys = document.getElementById('sys-timeline-chart');
        if (ctxSys) {
            this.sysChart = new Chart(ctxSys, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        { label: 'RAM (MB)', data: [], borderColor: 'blue', yAxisID: 'y' },
                        { label: 'CPU %', data: [], borderColor: 'orange', yAxisID: 'y1' }
                    ]
                },
                options: {
                    ...defaultOptions,
                    scales: {
                        y: { type: 'linear', position: 'left' },
                        y1: { type: 'linear', position: 'right' }
                    }
                }
            });
        }
        
        // Example: Pareto Evolution Landscape
        const ctxEvo = document.getElementById('evo-fitness-chart');
        if (ctxEvo) {
            this.evoChart = new Chart(ctxEvo, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        { label: 'Best Fitness', data: [], borderColor: 'green' },
                        { label: 'Mean', data: [], borderColor: 'gray', borderDash: [5, 5] },
                        { label: 'Worst', data: [], borderColor: 'red', borderDash: [2, 2] }
                    ]
                }
            });
        }
    }

    updateMetrics(data) {
        // Called when websocket gets a telemetry event
        if (data.event === 'telemetry.system') {
            const time = new Date().toLocaleTimeString();
            this.sysChart.data.labels.push(time);
            this.sysChart.data.datasets[0].data.push(data.payload.ram_used_mb);
            this.sysChart.data.datasets[1].data.push(data.payload.cpu_percent);
            
            // Keep last N points
            if (this.sysChart.data.labels.length > 50) {
                this.sysChart.data.labels.shift();
                this.sysChart.data.datasets.forEach(ds => ds.data.shift());
            }
            this.sysChart.update();
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.observatory = new Observatory();
});
