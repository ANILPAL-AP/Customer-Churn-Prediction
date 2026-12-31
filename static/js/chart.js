
document.addEventListener('DOMContentLoaded', function () {

    const ctx = document.getElementById('churnRiskChart');

    if (!ctx) return;

    const riskData = JSON.parse(ctx.dataset.risk);

    const totalRisk = riskData.reduce((sum, value) => sum + value, 0);

    new Chart(ctx, {
        type: 'doughnut',

        data: {
            labels: ['High Risk', 'Medium Risk', 'Low Risk'],
            datasets: [{
                data: riskData,
                backgroundColor: ['#ef4444', '#f59e0b', '#22c55e'],
                borderWidth: 2
            }]
        },

        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                title: {
                    display: true,
                    text: 'Customer Churn Risk Distribution'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const value = context.raw;
                            const percentage = totalRisk > 0
                                ? ((value / totalRisk) * 100).toFixed(1)
                                : 0;

                            return context.label + ': ' + value +
                                ' (' + percentage + '%)';
                        }
                    }
                }
            }
        }
    });

});
