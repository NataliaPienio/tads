async function loadChart(canvas) {
    const response = await fetch(canvas.dataset.chartUrl, { credentials: "same-origin" });
    if (!response.ok) {
        return;
    }
    const data = await response.json();
    if (data.values.every((value) => value === 0)) {
        canvas.insertAdjacentHTML(
            "afterend",
            '<p class="text-body-secondary">Brak danych do wyświetlenia.</p>'
        );
        canvas.remove();
        return;
    }
    const type = canvas.dataset.chartType || "bar";
    new Chart(canvas, {
        type: type,
        data: {
            labels: data.labels,
            datasets: [
                {
                    label: canvas.dataset.chartLabel || "",
                    data: data.values,
                    borderWidth: 2,
                    tension: 0.2,
                },
            ],
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: type === "bar",
                    title: { display: true, text: canvas.dataset.chartUnit || "" },
                },
            },
        },
    });
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("canvas[data-chart-url]").forEach(loadChart);
});