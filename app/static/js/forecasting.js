document.addEventListener("DOMContentLoaded", () => {
    const loading = document.getElementById("forecastLoading");
    const errorBox = document.getElementById("forecastError");
    const refreshButton = document.getElementById("refreshForecast");

    const money = (value) =>
        new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        }).format(Number(value || 0));

    function showError(message) {
        errorBox.textContent = message;
        errorBox.hidden = false;
    }

    function clearError() {
        errorBox.textContent = "";
        errorBox.hidden = true;
    }

    function addEmptyRow(tbody, columns, message) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = columns;
        cell.className = "forecast-empty";
        cell.textContent = message;

        row.appendChild(cell);
        tbody.appendChild(row);
    }

    function renderSales(sales, bestSellers) {
        const section = document.getElementById("salesSection");
        if (!section) return;

        section.hidden = false;

        document.getElementById("totalRevenue").textContent =
            money(sales.total_revenue);

        document.getElementById("completedOrders").textContent =
            sales.completed_orders ?? 0;

        document.getElementById("averageRevenue").textContent =
            money(sales.average_daily_revenue);

        document.getElementById("forecastRevenue").textContent =
            money(sales.forecast_total);

        renderHistory(sales.historical || []);
        renderFutureForecast(sales.forecast || []);
        renderBestSellers(bestSellers || []);
    }

    function renderHistory(history) {
        const chart = document.getElementById("historyChart");
        chart.replaceChildren();

        if (!history.length) {
            chart.textContent = "No completed sales found in the last 30 days.";
            chart.classList.add("forecast-empty");
            return;
        }

        chart.classList.remove("forecast-empty");

        const maximum = Math.max(
            ...history.map(item => Number(item.revenue || 0)),
            1
        );

        history.forEach(item => {
            const group = document.createElement("div");
            group.className = "forecast-bar-group";

            const bar = document.createElement("div");
            bar.className = "forecast-bar";

            const revenue = Number(item.revenue || 0);
            bar.style.height = `${Math.max((revenue / maximum) * 160, 2)}px`;
            bar.title = `${item.date}: ${money(revenue)}`;

            const label = document.createElement("span");
            label.className = "forecast-bar-label";
            label.textContent = item.date.slice(5);

            group.appendChild(bar);
            group.appendChild(label);
            chart.appendChild(group);
        });
    }

    function renderFutureForecast(forecast) {
        const container = document.getElementById("futureForecast");
        container.replaceChildren();

        if (!forecast.length) {
            container.textContent = "No forecast data available.";
            return;
        }

        forecast.forEach(item => {
            const card = document.createElement("div");
            card.className = "forecast-day";

            const day = document.createElement("span");
            day.textContent = `${item.day} · ${item.date}`;

            const value = document.createElement("strong");
            value.textContent = money(item.predicted_revenue);

            card.appendChild(day);
            card.appendChild(value);
            container.appendChild(card);
        });
    }

    function renderBestSellers(items) {
        const tbody = document.getElementById("bestSellers");
        tbody.replaceChildren();

        if (!items.length) {
            addEmptyRow(tbody, 2, "No completed order item data available.");
            return;
        }

        items.forEach(item => {
            const row = document.createElement("tr");
            const name = document.createElement("td");
            const quantity = document.createElement("td");

            name.textContent = item.name;
            quantity.textContent = item.units_sold;

            row.appendChild(name);
            row.appendChild(quantity);
            tbody.appendChild(row);
        });
    }

    function renderInventory(inventory) {
        const section = document.getElementById("inventorySection");
        if (!section) return;

        section.hidden = false;

        const alerts = inventory.alerts || [];

        document.getElementById("inventoryCount").textContent =
            inventory.total_items ?? 0;

        document.getElementById("inventoryAlerts").textContent =
            alerts.length;

        const tbody = document.getElementById("inventoryItems");
        tbody.replaceChildren();

        if (!alerts.length) {
            addEmptyRow(tbody, 5, "No low-stock or out-of-stock items found.");
            return;
        }

        alerts.forEach(item => {
            const row = document.createElement("tr");

            const values = [
                item.item_name,
                item.sku || "—",
                `${item.quantity} ${item.unit || ""}`,
                `${item.minimum_stock} ${item.unit || ""}`
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            const statusCell = document.createElement("td");
            const status = document.createElement("span");

            status.className = `forecast-status ${item.status}`;
            status.textContent = item.status === "out_of_stock"
                ? "Out of Stock"
                : "Low Stock";

            statusCell.appendChild(status);
            row.appendChild(statusCell);
            tbody.appendChild(row);
        });
    }

    async function loadForecast() {
        clearError();
        loading.hidden = false;

        if (refreshButton) {
            refreshButton.disabled = true;
            refreshButton.textContent = "Loading...";
        }

        try {
            const response = await fetch("/api/forecasting", {
                method: "GET",
                headers: {
                    "Accept": "application/json"
                },
                credentials: "same-origin"
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.message || `Request failed (${response.status})`
                );
            }

            if (data.status !== "success") {
                throw new Error(data.message || "Unable to load forecasting data.");
            }

            if (data.sales) {
                renderSales(data.sales, data.best_sellers);
            }

            if (data.inventory) {
                renderInventory(data.inventory);
            }

        } catch (error) {
            showError(error.message || "Something went wrong while loading data.");
        } finally {
            loading.hidden = true;

            if (refreshButton) {
                refreshButton.disabled = false;
                refreshButton.textContent = "Refresh Data";
            }
        }
    }

    if (refreshButton) {
        refreshButton.addEventListener("click", loadForecast);
    }

    loadForecast();
});