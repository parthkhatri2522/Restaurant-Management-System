
document.addEventListener("DOMContentLoaded", () => {
    const body = document.getElementById("feedbackTableBody");
    const search = document.getElementById("feedbackSearch");
    const category = document.getElementById("categoryFilter");
    const status = document.getElementById("statusFilter");
    const alertBox = document.getElementById("feedbackAlert");

    const canManage = window.FEEDBACK_CAN_MANAGE === true;

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    function showAlert(message, type) {
        alertBox.className = `feedback-alert ${type}`;
        alertBox.textContent = message;
    }

    function renderSummary(summary) {
        document.getElementById("totalFeedback").textContent =
            summary.total ?? 0;

        document.getElementById("averageRating").textContent =
            `${summary.average_rating ?? 0} / 5`;

        document.getElementById("newFeedback").textContent =
            summary.new ?? 0;

        document.getElementById("resolvedFeedback").textContent =
            summary.resolved ?? 0;
    }

    function renderFeedback(items) {
        if (!items.length) {
            body.innerHTML =
                '<tr><td colspan="7">No feedback found.</td></tr>';
            return;
        }

        body.innerHTML = items.map(item => {
            const stars = "★".repeat(item.rating) +
                "☆".repeat(5 - item.rating);

            const customer = item.customer_name || "Anonymous";
            const date = item.created_at
                ? new Date(item.created_at).toLocaleDateString()
                : "—";

            const action = canManage ? `
                <td>
                    <select class="feedback-action"
                            data-feedback-status="${item.id}">
                        <option value="new"
                            ${item.status === "new" ? "selected" : ""}>
                            New
                        </option>
                        <option value="reviewed"
                            ${item.status === "reviewed" ? "selected" : ""}>
                            Reviewed
                        </option>
                        <option value="resolved"
                            ${item.status === "resolved" ? "selected" : ""}>
                            Resolved
                        </option>
                    </select>
                </td>
            ` : "";

            return `
                <tr>
                    <td>
                        <strong>${escapeHTML(customer)}</strong>
                        <br>
                        <small>${escapeHTML(item.customer_email || "")}</small>
                    </td>
                    <td class="feedback-stars">${stars}</td>
                    <td>${escapeHTML(item.category)}</td>
                    <td>${escapeHTML(item.comments)}</td>
                    <td>${escapeHTML(date)}</td>
                    <td>
                        <span class="feedback-status ${escapeHTML(item.status)}">
                            ${escapeHTML(item.status)}
                        </span>
                    </td>
                    ${action}
                </tr>
            `;
        }).join("");
    }

    async function loadFeedback() {
        body.innerHTML =
            '<tr><td colspan="7">Loading feedback...</td></tr>';

        const params = new URLSearchParams();

        if (search.value.trim()) {
            params.set("search", search.value.trim());
        }
        if (category.value) {
            params.set("category", category.value);
        }
        if (status.value) {
            params.set("status", status.value);
        }

        try {
            const response = await fetch(
                `/api/feedback?${params.toString()}`
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || "Unable to load feedback");
            }

            renderSummary(result.summary);
            renderFeedback(result.feedback);
        } catch (error) {
            body.innerHTML =
                '<tr><td colspan="7">Unable to load feedback.</td></tr>';
            showAlert(error.message, "error");
        }
    }

    body.addEventListener("change", async event => {
        const select = event.target.closest("[data-feedback-status]");

        if (!select) return;

        const feedbackId = select.dataset.feedbackStatus;
        const newStatus = select.value;

        select.disabled = true;

        try {
            const response = await fetch(
                `/api/feedback/${feedbackId}/status`,
                {
                    method: "PATCH",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({status: newStatus})
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || "Update failed");
            }

            showAlert("Feedback status updated successfully.", "success");
            await loadFeedback();
        } catch (error) {
            showAlert(error.message, "error");
            await loadFeedback();
        } finally {
            select.disabled = false;
        }
    });

    let searchTimeout;

    search.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(loadFeedback, 300);
    });

    category.addEventListener("change", loadFeedback);
    status.addEventListener("change", loadFeedback);

    document.getElementById("clearFeedbackFilters")
        .addEventListener("click", () => {
            search.value = "";
            category.value = "";
            status.value = "";
            loadFeedback();
        });

    loadFeedback();
});